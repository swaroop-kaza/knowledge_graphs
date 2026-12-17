"""Claim extraction for the evidence-first pipeline: one LLM extractor and the claim ensemble.

:class:`LLMClaimExtractor` asks the ``relation_statement`` prompt once per pair of
mentions that share a segment, the same single-answer question
:class:`~knowledge_graphs.capabilities.llm_kg_construction.graph_extraction.LLMGraphExtractor`
asks. Any provider the LLM layer supports runs it (Ollama, MLX, Transformers,
hosted APIs), so there is one claim extractor rather than one per runtime. The
model only picks a statement; mentions and evidence come from the text, so the
model cannot add anything the text does not contain.

:class:`ClaimEnsemble` runs several claim extractors (rules, GLiNER RelEx, the
LLM), unions identical claims and records which providers agreed on each.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence

from knowledge_graphs.capabilities.construction_pipeline.unstructured_pipeline import ClaimExtractor
from knowledge_graphs.capabilities.relation_extraction.llm_pairwise import (
    PairwiseStats,
    ask_statement,
    statements,
)
from knowledge_graphs.domain.claim import (
    Claim,
    ClaimKind,
    DocumentRef,
    Evidence,
    Mention,
    Provenance,
)
from knowledge_graphs.domain.models import canonical_json, stable_id
from knowledge_graphs.llm import LLM
from knowledge_graphs.runtime.logs import step
from knowledge_graphs.runtime.model_contracts import (
    MandatoryProviderError,
    ProviderAgreement,
    ProviderOutputError,
    provider_id,
)

log = logging.getLogger(__name__)

_NON_ARGUMENT_TYPES = frozenset({"Date", "EmailAddress", "Version"})


class LLMClaimExtractor:
    """Relation claims from an LLM, one ``relation_statement`` question per mention pair.

    ``predicates`` maps the phrase the model sees ("works at") to the claim
    predicate it records ("works_at"); build it from the governed ontology with
    :meth:`for_schema` so every answer is an approved predicate.
    """

    extractor = "llm_claim_extractor"

    def __init__(
        self,
        llm: LLM,
        predicates: Mapping[str, str],
        *,
        max_pairs: int = 200,
        confidence: float = 0.7,
    ) -> None:
        if not predicates:
            raise ValueError("LLMClaimExtractor needs at least one predicate")
        self.llm = llm
        self.predicates = dict(predicates)
        self.max_pairs = max_pairs
        self.confidence = confidence
        self.provider_id = f"llm_{llm.provider}"
        self.last_stats = PairwiseStats()

    @classmethod
    def for_schema(cls, llm: LLM, schema: object, **kwargs: object) -> LLMClaimExtractor:
        """Offer every governed relation predicate, phrased with spaces."""

        relation_predicates = {
            predicate.name.replace("_", " "): predicate.name
            for predicate in getattr(schema, "predicates", ())
            if ClaimKind.RELATION in predicate.claim_kinds
        }
        return cls(llm, relation_predicates, **kwargs)  # type: ignore[arg-type]

    def extract(
        self,
        document: DocumentRef,
        text: str,
        segments: tuple[Evidence, ...],
        mentions: tuple[Mention, ...],
    ) -> tuple[Claim, ...]:
        stats = PairwiseStats()
        claims: list[Claim] = []
        phrases = list(self.predicates)
        for segment in segments:
            inside = sorted(
                (
                    m
                    for m in mentions
                    if segment.span.start <= m.span.start
                    and m.span.end <= segment.span.end
                    and m.entity_type not in _NON_ARGUMENT_TYPES
                ),
                key=lambda m: (m.span.start, m.span.end),
            )
            for index, first in enumerate(inside):
                for second in inside[index + 1 :]:
                    if first.surface == second.surface or _overlaps(first, second):
                        continue
                    stats.pairs += 1
                    if stats.asked >= self.max_pairs:
                        continue
                    asked = ask_statement(
                        self.llm, segment.span.text, statements(first.surface, second.surface, phrases), stats
                    )
                    if asked is None:
                        continue
                    (source, phrase, _target), answer = asked
                    subject, obj = (first, second) if source == first.surface else (second, first)
                    claims.append(self._claim(document, subject, obj, self.predicates[phrase], segment, answer.prompt))
        self.last_stats = stats
        return tuple(claims)

    def _claim(
        self,
        document: DocumentRef,
        subject: Mention,
        obj: Mention,
        predicate: str,
        evidence: Evidence,
        prompt: str,
    ) -> Claim:
        return Claim.between(
            subject,
            obj,
            document=document,
            kind=ClaimKind.RELATION,
            predicate=predicate,
            evidence=evidence,
            provenance=Provenance(
                extractor=self.extractor,
                provider=self.provider_id,
                model_version=f"{self.llm.provider}:{self.llm.model}",
                configuration_id=prompt or "relation_statement",
                confidence=self.confidence,
            ),
        )


def _overlaps(first: Mention, second: Mention) -> bool:
    return first.span.start < second.span.end and second.span.start < first.span.end


class ClaimEnsemble(ClaimExtractor):
    """Run every claim extractor, union identical claims and record provider agreement.

    Every configured provider must run: one that fails stops extraction with
    each failure named, because silently dropping a provider would change what
    the graph and its metrics mean.
    """

    def __init__(self, providers: Sequence[ClaimExtractor]) -> None:
        if not providers:
            raise ValueError("a claim ensemble needs at least one provider")
        self.providers = tuple(providers)
        self.provider_ids = tuple(provider_id(item) for item in self.providers)
        if len(self.provider_ids) != len(set(self.provider_ids)):
            raise ValueError(f"claim provider ids must be unique: {self.provider_ids}")
        self.last_agreements: tuple[ProviderAgreement, ...] = ()
        self.last_provider_diagnostics: tuple[dict[str, object], ...] = ()

    def extract(
        self,
        document: DocumentRef,
        text: str,
        segments: tuple[Evidence, ...],
        mentions: tuple[Mention, ...],
    ) -> tuple[Claim, ...]:
        failures: dict[str, BaseException] = {}
        results: list[tuple[str, tuple[Claim, ...]]] = []
        diagnostics: list[dict[str, object]] = []
        for provider, pid in zip(self.providers, self.provider_ids, strict=True):
            try:
                with step(log, f"claims from {pid}") as counts:
                    output = tuple(provider.extract(document, text, segments, mentions))
                    for claim in output:
                        _validate_provider_claim(claim, document=document, text=text)
                    counts["claims"] = len(output)
                    stats = getattr(provider, "last_stats", None)
                    if isinstance(stats, PairwiseStats):
                        counts.update(
                            pairs=stats.pairs, asked=stats.asked, none=stats.none,
                            unparseable=stats.unparseable, errors=len(stats.errors),
                        )
            except Exception as exc:  # noqa: BLE001 - run all providers, then report every failure
                failures[pid] = exc
                diagnostics.append(_diagnostic(pid, emitted=0, error=exc))
            else:
                results.append((pid, output))
                diagnostics.append(_diagnostic(pid, emitted=len(output)))
        self.last_provider_diagnostics = tuple(diagnostics)
        if failures:
            self.last_agreements = ()
            raise MandatoryProviderError("claim extraction", failures)

        grouped: dict[tuple[object, ...], dict[str, Claim]] = {}
        for pid, claims in results:
            for claim in claims:
                slot = grouped.setdefault(_claim_key(claim), {})
                previous = slot.get(pid)
                if previous is None or claim.provenance.confidence > previous.provenance.confidence:
                    slot[pid] = claim

        agreements: list[ProviderAgreement] = []
        merged: list[Claim] = []
        total = len(self.providers)
        ordered = sorted(
            grouped.items(),
            key=lambda row: (min(e.span.start for e in next(iter(row[1].values())).evidence), str(row[0])),
        )
        for key, by_provider in ordered:
            agreeing = tuple(sorted(by_provider))
            exemplar = min(by_provider.values(), key=lambda c: (-c.provenance.confidence, c.provenance.provider))
            item_key = stable_id("claim-agreement", canonical_json(key))
            agreements.append(
                ProviderAgreement(
                    item_key=item_key,
                    agreeing_providers=agreeing,
                    total_mandatory_providers=total,
                    ratio=len(agreeing) / total,
                )
            )
            versions = tuple(sorted({c.provenance.model_version for c in by_provider.values()}))
            merged.append(
                exemplar.model_copy(
                    update={
                        "provenance": Provenance(
                            extractor="claim_ensemble",
                            provider="+".join(agreeing),
                            model_version="+".join(versions),
                            configuration_id=f"union-v1;agreement={len(agreeing)}/{total};item={item_key}",
                            # Agreement is reported as a ratio, not folded into confidence,
                            # so a claim only one specialist found is kept, not penalised.
                            confidence=sum(c.provenance.confidence for c in by_provider.values()) / len(by_provider),
                        )
                    }
                )
            )
        self.last_agreements = tuple(agreements)
        return tuple(merged)


def _claim_key(claim: Claim) -> tuple[object, ...]:
    return (
        claim.document.version,
        claim.kind.value,
        claim.subject,
        claim.predicate,
        claim.object,
        tuple((r.role, r.value, r.mention_id, r.canonical_entity_id) for r in claim.event_roles),
        tuple((e.span.start, e.span.end, e.span.text) for e in claim.evidence),
        claim.negated,
        claim.modality.value,
        claim.attribution,
        claim.temporal,
        claim.quantity,
    )


def _diagnostic(pid: str, *, emitted: int, error: BaseException | None = None) -> dict[str, object]:
    row: dict[str, object] = {"provider_id": pid, "executed": True, "emitted_claim_count": emitted, "failed": error is not None}
    if error is not None:
        row["error_type"] = type(error).__name__
        row["error"] = str(error)[:1000]
    return row


def _validate_provider_claim(claim: Claim, *, document: DocumentRef, text: str) -> None:
    if claim.document != document:
        raise ProviderOutputError("claim references a different document snapshot")
    if not claim.has_complete_provenance(text):
        raise ProviderOutputError("claim evidence or provider provenance is incomplete")


__all__ = ["ClaimEnsemble", "LLMClaimExtractor"]
