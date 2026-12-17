"""GLiNER, Transformers and spaCy mention detectors."""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping, Sequence
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from knowledge_graphs.capabilities.construction_pipeline.unstructured_pipeline import (
    MentionDetector,
)
from knowledge_graphs.capabilities.entity_extraction.gliner import GlinerBackend
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.claim import (
    DocumentRef,
    Evidence,
    EvidenceKind,
    Mention,
    Provenance,
    TextSpan,
)
from knowledge_graphs.domain.models import stable_id
from knowledge_graphs.runtime.logs import step
from knowledge_graphs.runtime.model_contracts import (
    LocalModel,
    MandatoryProviderError,
    MentionInference,
    MentionInferenceBackend,
    ModelProviderConfig,
    ProviderAgreement,
    ProviderOutputError,
    enforce_offline_model_environment,
    provider_id,
    require_local_directory,
)

log = logging.getLogger(__name__)

_TRANSFORMERS_TYPES = {
    "PER": "Person",
    "PERSON": "Person",
    "ORG": "Organization",
    "ORGANIZATION": "Organization",
    "LOC": "Location",
    "LOCATION": "Location",
    "GPE": "Location",
    "MISC": "Entity",
}
_SPACY_TYPES = {
    **_TRANSFORMERS_TYPES,
    "NORP": "Organization",
    "FAC": "Place",
    "PRODUCT": "Product",
    "EVENT": "Event",
    "WORK_OF_ART": "Artifact",
    "LAW": "Concept",
    "LANGUAGE": "Concept",
    "DATE": "Date",
    "TIME": "Concept",
    "PERCENT": "Concept",
    "MONEY": "Concept",
    "QUANTITY": "Concept",
    "ORDINAL": "Concept",
    "CARDINAL": "Concept",
}
_GENERIC_ENTITY_TYPES = frozenset(
    {
        "entity",
        "generic",
        "misc",
        "miscellaneous",
        "other",
        "unknown",
    }
)
_MENTION_TYPE_SELECTION_POLICY = (
    "provider_vote>specific_over_generic>source_lexical_form>source_suffix>"
    "reject_unresolved_tie"
)
_LEXICAL_FORM_TYPE_HINTS = (
    ("date", re.compile(r"\d{4}-\d{2}-\d{2}")),
    ("emailaddress", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("version", re.compile(r"v\d+(?:\.\d+)+")),
    ("identifier", re.compile(r"[A-Z]{2,}-\d+")),
)
_LEXICAL_SUFFIX_TYPE_HINTS = {
    "api": "artifact",
    "bombe": "artifact",
    "company": "organization",
    "corp": "organization",
    "corporation": "organization",
    "engine": "artifact",
    "labs": "organization",
    "machine": "artifact",
    "park": "place",
}


class NestedMentionSuppression(BaseModel):
    """Audit record for one exact mention hidden by a unique maximal span."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    fragment_item_key: str = Field(min_length=1)
    containing_item_key: str = Field(min_length=1)
    fragment_start: int = Field(ge=0)
    fragment_end: int = Field(gt=0)
    fragment_surface: str = Field(min_length=1)
    containing_start: int = Field(ge=0)
    containing_end: int = Field(gt=0)
    containing_surface: str = Field(min_length=1)
    reason: str = "strict_fragment_under_unique_maximal_mention"


class LocalGlinerBackend:
    """The mention role over the one GLiNER inference path (:class:`GlinerBackend`)."""

    def __init__(
        self,
        artifact: LocalModel,
        *,
        labels: Sequence[str],
        threshold: float,
        flat_ner: bool = True,
    ) -> None:
        if not labels:
            raise ValueError("GLiNER requires at least one entity label")
        self.artifact = artifact
        self.labels = tuple(dict.fromkeys(label.strip() for label in labels if label.strip()))
        if not self.labels:
            raise ValueError("GLiNER requires at least one non-empty entity label")
        self.threshold = threshold
        self.flat_ner = flat_ner
        self.gliner = GlinerBackend(artifact)

    def infer(self, text: str) -> tuple[MentionInference, ...]:
        raw_items = self.gliner.predict(
            text,
            self.labels,
            threshold=self.threshold,
            flat_ner=self.flat_ner,
        )
        return tuple(
            _mapping_to_inference(
                raw,
                text=text,
                label_keys=("label", "entity"),
                text_keys=("text", "word"),
                type_map=_TRANSFORMERS_TYPES,
            )
            for raw in raw_items
        )


class LocalTransformersNerBackend:
    """Hugging Face token-classification pipeline in strict local-files mode."""

    def __init__(self, artifact: LocalModel) -> None:
        self.artifact = artifact
        self._pipeline: Any | None = None

    def infer(self, text: str) -> tuple[MentionInference, ...]:
        pipeline = self._load()
        raw_items = pipeline(text)
        if not isinstance(raw_items, list):
            raise ProviderOutputError("Transformers NER returned a non-list result")
        return tuple(
            _mapping_to_inference(
                raw,
                text=text,
                label_keys=("entity_group", "entity"),
                text_keys=("word",),
                type_map=_TRANSFORMERS_TYPES,
                trust_provider_text=False,
            )
            for raw in raw_items
        )

    def _load(self) -> Any:
        if self._pipeline is not None:
            return self._pipeline
        require_local_directory(self.artifact.local_path, model_name=self.artifact.model_version)
        enforce_offline_model_environment()
        try:
            from transformers import (
                AutoModelForTokenClassification,
                AutoTokenizer,
                pipeline,
            )
        except ImportError as exc:  # pragma: no cover - exercised by hard-pass environment
            raise ProviderOutputError("the mandatory transformers package is unavailable") from exc
        path = str(self.artifact.local_path)
        tokenizer = AutoTokenizer.from_pretrained(
            path,
            local_files_only=True,
            trust_remote_code=False,
        )
        model = AutoModelForTokenClassification.from_pretrained(
            path,
            local_files_only=True,
            trust_remote_code=False,
        )
        self._pipeline = pipeline(
            task="token-classification",
            model=model,
            tokenizer=tokenizer,
            aggregation_strategy="average",  # word level: subword pieces never split a word
            device=self.artifact.device,
        )
        return self._pipeline


class LocalSpacyBackend:
    """spaCy NER client loading a pipeline from its locally cached directory."""

    def __init__(self, artifact: LocalModel) -> None:
        self.artifact = artifact
        self._pipeline: Any | None = None

    def infer(self, text: str) -> tuple[MentionInference, ...]:
        document = self._load()(text)
        return tuple(
            MentionInference(
                start=int(entity.start_char),
                end=int(entity.end_char),
                text=str(entity.text),
                entity_type=_canonical_entity_type(str(entity.label_), type_map=_SPACY_TYPES),
                # spaCy's standard EntityRecognizer does not expose calibrated
                # per-span probabilities.
                confidence=1.0,
            )
            for entity in document.ents
        )

    def _load(self) -> Any:
        if self._pipeline is not None:
            return self._pipeline
        require_local_directory(self.artifact.local_path, model_name=self.artifact.model_version)
        try:
            import spacy
        except ImportError as exc:  # pragma: no cover - exercised by hard-pass environment
            raise ProviderOutputError("the mandatory spacy package is unavailable") from exc
        self._pipeline = spacy.load(self.artifact.local_path)
        return self._pipeline


class ModelMentionDetector:
    """Convert backend spans into exact evidence-backed domain mentions."""

    def __init__(
        self,
        config: ModelProviderConfig,
        backend: MentionInferenceBackend,
    ) -> None:
        self.config = config
        self.backend = backend
        self.provider_id = config.provider

    def detect(
        self,
        document: DocumentRef,
        text: str,
        segments: tuple[Evidence, ...],
    ) -> tuple[Mention, ...]:
        del segments
        if not document.matches_text(text):
            raise ProviderOutputError("mention input does not match its document snapshot")

        best: dict[tuple[int, int, str], MentionInference] = {}
        for raw in self.backend.infer(text):
            if not raw.text or not _span_is_exact(raw.start, raw.end, raw.text, text):
                raise ProviderOutputError(
                    f"{self.provider_id} returned an inexact mention span "
                    f"[{raw.start}, {raw.end}): {raw.text!r}"
                )
            if raw.confidence < self.config.minimum_confidence:
                continue
            key = (raw.start, raw.end, raw.entity_type.casefold())
            current = best.get(key)
            if current is None or raw.confidence > current.confidence:
                best[key] = raw

        mentions: list[Mention] = []
        for raw in sorted(best.values(), key=lambda item: (item.start, item.end, item.entity_type)):
            span = TextSpan(start=raw.start, end=raw.end, text=raw.text)
            mentions.append(
                Mention(
                    document_version=document.version,
                    evidence=Evidence.build(
                        document,
                        span=span,
                        kind=EvidenceKind.MENTION,
                    ),
                    surface=raw.text,
                    entity_type=raw.entity_type,
                    provenance=Provenance(
                        extractor=self.config.extractor,
                        provider=self.config.provider,
                        model_version=self.config.model_version,
                        configuration_id=self.config.configuration_id,
                        confidence=raw.confidence,
                    ),
                )
            )
        return tuple(mentions)


class GlinerMentionDetector(ModelMentionDetector):
    """Actual GLiNER zero-shot mention detector."""

    def __init__(
        self,
        artifact: LocalModel,
        *,
        labels: Sequence[str],
        threshold: float = 0.5,
        flat_ner: bool = True,
        backend: MentionInferenceBackend | None = None,
    ) -> None:
        label_tuple = tuple(dict.fromkeys(label.strip() for label in labels if label.strip()))
        configuration_id = stable_id("gliner-mention-config", threshold, flat_ner, *label_tuple)
        super().__init__(
            ModelProviderConfig(
                extractor="gliner_mention_detector",
                provider="gliner",
                model_version=artifact.model_version,
                configuration_id=configuration_id,
                minimum_confidence=threshold,
            ),
            backend
            or LocalGlinerBackend(
                artifact,
                labels=label_tuple,
                threshold=threshold,
                flat_ner=flat_ner,
            ),
        )


@variant(
    "entity_extraction",
    "ner_sequence_labelling",
    name="transformer_ner_extractor",
    role="mention_detector",
    kind="ml",
    inputs=('text',),
    requires=('hf:dslim/bert-base-NER',),
    sources=[
        "sb0bff5c1530",  # Deep Learning-Based Named Entity Recognition and Knowledge Graph Construction for Geological Ha (2019)
        "s04c482f0e86",  # Knowledge graph enrichment from clinical narratives using NLP, NER, and biomedical ontologies f (2023)
        "sb6fe5e154e0",  # DOZEN: Cross-Domain Zero Shot Named Entity Recognition with Knowledge Graph (2021)
    ],
)
class TransformersMentionDetector(ModelMentionDetector):
    """Actual Transformers token-classification mention detector."""

    artifact_backend = "transformers"
    """The ``LocalModel.backend`` of the model this detector is built from."""

    def __init__(
        self,
        artifact: LocalModel,
        *,
        minimum_confidence: float = 0.5,
        backend: MentionInferenceBackend | None = None,
    ) -> None:
        super().__init__(
            ModelProviderConfig(
                extractor="transformers_mention_detector",
                provider="transformers",
                model_version=artifact.model_version,
                configuration_id=stable_id(
                    "transformers-mention-config",
                    "aggregation=simple",
                    minimum_confidence,
                ),
                minimum_confidence=minimum_confidence,
            ),
            backend or LocalTransformersNerBackend(artifact),
        )


@variant(
    "entity_extraction",
    "ner_sequence_labelling",
    name="spacy_ner_extractor",
    role="mention_detector",
    kind="nlp",
    inputs=('text',),
    requires=('spacy:en_core_web_sm',),
    sources=[
        "s7edc1682275",  # AlfonsoEstebanLasso/text-mining-ner-spacy
    ],
)
class SpacyMentionDetector(ModelMentionDetector):
    """Actual spaCy statistical NER mention detector."""

    artifact_backend = "spacy"
    """The ``LocalModel.backend`` of the model this detector is built from."""

    def __init__(
        self,
        artifact: LocalModel,
        *,
        backend: MentionInferenceBackend | None = None,
    ) -> None:
        super().__init__(
            ModelProviderConfig(
                extractor="spacy_mention_detector",
                provider="spacy",
                model_version=artifact.model_version,
                configuration_id=stable_id(
                    "spacy-mention-config", artifact.repo_id, artifact.revision
                ),
                minimum_confidence=0.0,
            ),
            backend or LocalSpacyBackend(artifact),
        )


class MentionEnsemble(MentionDetector):
    """Run every detector, union exact outputs, and retain provider agreement."""

    def __init__(self, providers: Sequence[MentionDetector]) -> None:
        if not providers:
            raise ValueError("mandatory mention ensemble requires at least one provider")
        self.providers = tuple(providers)
        self.provider_ids = tuple(provider_id(item) for item in self.providers)
        if len(self.provider_ids) != len(set(self.provider_ids)):
            raise ValueError("mandatory mention provider IDs must be unique")
        self.last_agreements: tuple[ProviderAgreement, ...] = ()
        self.last_suppressions: tuple[NestedMentionSuppression, ...] = ()
        #: ``(start, end, surface)`` of spans dropped because a span inside them had more detectors
        self.last_outvoted_spans: tuple[tuple[int, int, str], ...] = ()

    def detect(
        self,
        document: DocumentRef,
        text: str,
        segments: tuple[Evidence, ...],
    ) -> tuple[Mention, ...]:
        self.last_agreements = ()
        self.last_suppressions = ()
        self.last_outvoted_spans = ()
        failures: dict[str, BaseException] = {}
        results: list[tuple[str, tuple[Mention, ...]]] = []
        for provider, pid in zip(self.providers, self.provider_ids, strict=True):
            try:
                with step(log, f"mentions from {pid}") as counts:
                    output = tuple(provider.detect(document, text, segments))
                    for mention in output:
                        _validate_provider_mention(mention, document=document, text=text)
                    counts["mentions"] = len(output)
                results.append((pid, output))
            except Exception as exc:  # noqa: BLE001 - run all providers, aggregate exact failures
                failures[pid] = exc
        if failures:
            raise MandatoryProviderError("mention detection", failures)

        grouped: dict[
            tuple[str, int, int, str],
            dict[str, list[Mention]],
        ] = {}
        for pid, mentions in results:
            for mention in mentions:
                key = (
                    mention.document_version,
                    mention.span.start,
                    mention.span.end,
                    mention.surface,
                )
                grouped.setdefault(key, {}).setdefault(pid, []).append(
                    mention
                )

        containing_by_fragment = _unique_maximal_containers(tuple(grouped))
        # A long span seen by fewer detectors than a span inside it is a span error
        # (spaCy tags "INCIDENT-1042 affected Recommendation API" as one ORG): keep
        # the better-supported fragments and drop the container.
        outvoted = {
            container
            for fragment, container in containing_by_fragment.items()
            if len(grouped[container]) < len(grouped[fragment])
        }
        containing_by_fragment = {
            fragment: container
            for fragment, container in containing_by_fragment.items()
            if container not in outvoted and fragment not in outvoted
        }
        self.last_outvoted_spans = tuple(sorted((key[1], key[2], key[3]) for key in outvoted))
        agreements: list[ProviderAgreement] = []
        merged_by_key: dict[tuple[str, int, int, str], Mention] = {}
        item_keys: dict[tuple[str, int, int, str], str] = {}
        provider_count = len(self.providers)
        for key, by_provider in sorted(
            grouped.items(),
            key=lambda row: (
                int(row[0][1]),
                int(row[0][2]),
                str(row[0][3]),
            ),
        ):
            provider_votes = {
                provider_id: _provider_type_vote(items)
                for provider_id, items in by_provider.items()
            }
            selected_type_key = _selected_type_key(
                provider_votes,
                surface=str(key[3]),
            )
            selected_votes = {
                provider_id: mention
                for provider_id, mention in provider_votes.items()
                if mention.entity_type.casefold() == selected_type_key
            }
            agreeing = tuple(sorted(selected_votes))
            participants = tuple(sorted(provider_votes))
            exemplar = min(
                selected_votes.values(),
                key=lambda item: (
                    -item.provenance.confidence,
                    item.provenance.provider,
                    item.entity_type,
                ),
            )
            selected_type = exemplar.entity_type
            item_key = stable_id(
                "mention-agreement",
                *key,
                selected_type_key,
                _MENTION_TYPE_SELECTION_POLICY,
            )
            item_keys[key] = item_key
            agreement = ProviderAgreement(
                item_key=item_key,
                agreeing_providers=agreeing,
                total_mandatory_providers=provider_count,
                ratio=len(agreeing) / provider_count,
                participating_providers=participants,
                selected_type=selected_type,
                provider_types={
                    provider_id: provider_votes[provider_id].entity_type
                    for provider_id in participants
                },
                provider_confidences={
                    provider_id: provider_votes[
                        provider_id
                    ].provenance.confidence
                    for provider_id in participants
                },
            )
            agreements.append(agreement)
            # This is a completeness-preserving occurrence union. Confidence
            # averages only selected-type voters; all losing type votes remain
            # in ProviderAgreement and cannot create a duplicate downstream.
            confidence = sum(
                item.provenance.confidence for item in selected_votes.values()
            ) / len(selected_votes)
            versions = tuple(
                sorted(
                    {
                        item.provenance.model_version
                        for item in selected_votes.values()
                    }
                )
            )
            merged_by_key[key] = exemplar.model_copy(
                update={
                    "provenance": Provenance(
                        extractor="mandatory_mention_ensemble",
                        provider="+".join(agreeing),
                        model_version="+".join(versions),
                        configuration_id=(
                            "mandatory-occurrence-type-union-v3;"
                            f"agreement={len(agreeing)}/{provider_count};"
                            f"participation={len(participants)}/{provider_count};"
                            f"type={selected_type};"
                            f"type_policy={_MENTION_TYPE_SELECTION_POLICY};"
                            f"item={item_key}"
                        ),
                        confidence=confidence,
                    )
                }
            )
        self.last_agreements = tuple(agreements)
        self.last_suppressions = tuple(
            NestedMentionSuppression(
                fragment_item_key=item_keys[fragment],
                containing_item_key=item_keys[container],
                fragment_start=fragment[1],
                fragment_end=fragment[2],
                fragment_surface=fragment[3],
                containing_start=container[1],
                containing_end=container[2],
                containing_surface=container[3],
            )
            for fragment, container in sorted(
                containing_by_fragment.items(),
                key=lambda row: (
                    row[0][1],
                    row[0][2],
                    row[0][3],
                ),
            )
        )
        return tuple(
            mention
            for key, mention in merged_by_key.items()
            if key not in containing_by_fragment and key not in outvoted
        )


def _provider_type_vote(mentions: list[Mention]) -> Mention:
    """Return one provider's deterministic type vote for an occurrence."""

    if not mentions:
        raise ValueError("provider type voting requires at least one mention")
    return min(
        mentions,
        key=lambda mention: (
            _is_generic_type(mention.entity_type),
            -mention.provenance.confidence,
            mention.entity_type.casefold(),
            mention.entity_type,
            mention.mention_id,
        ),
    )


def _selected_type_key(
    provider_votes: Mapping[str, Mention],
    *,
    surface: str,
) -> str:
    """Choose one type without using confidence or provider priority."""

    by_type: dict[str, list[Mention]] = {}
    for mention in provider_votes.values():
        by_type.setdefault(mention.entity_type.casefold(), []).append(mention)
    if not by_type:
        raise ValueError("mention type selection requires provider votes")

    maximum_votes = max(len(mentions) for mentions in by_type.values())
    tied = {
        entity_type
        for entity_type, mentions in by_type.items()
        if len(mentions) == maximum_votes
    }
    if len(tied) == 1:
        return next(iter(tied))

    specific = {
        entity_type
        for entity_type in tied
        if not _is_generic_type(entity_type)
    }
    if len(specific) == 1:
        return next(iter(specific))
    if specific:
        tied = specific

    lexical_form_hint = _lexical_form_type_hint(surface)
    if lexical_form_hint is not None and lexical_form_hint in tied:
        return lexical_form_hint

    suffix_hint = _lexical_suffix_type_hint(surface)
    if suffix_hint is not None and suffix_hint in tied:
        return suffix_hint
    raise ProviderOutputError(
        "unresolved exact-span type vote tie has no conservative source "
        f"lexical hint: surface={surface!r}, types={sorted(tied)}"
    )


def _lexical_form_type_hint(surface: str) -> str | None:
    """Return a type only for a reviewed whole-surface lexical form."""

    matches = tuple(
        entity_type
        for entity_type, pattern in _LEXICAL_FORM_TYPE_HINTS
        if pattern.fullmatch(surface) is not None
    )
    return matches[0] if len(matches) == 1 else None


def _lexical_suffix_type_hint(surface: str) -> str | None:
    """Return one reviewed whole-token suffix hint, never a guessed type."""

    normalized = surface.casefold().strip(
        " \t\n\r.,;:!?()[]{}'\""
    )
    if not normalized:
        return None
    suffix = normalized.rsplit(maxsplit=1)[-1]
    return _LEXICAL_SUFFIX_TYPE_HINTS.get(suffix)


def _unique_maximal_containers(
    occurrences: tuple[tuple[str, int, int, str], ...],
) -> dict[
    tuple[str, int, int, str],
    tuple[str, int, int, str],
]:
    """Map strict fragments only when one maximal containing span exists."""

    result: dict[
        tuple[str, int, int, str],
        tuple[str, int, int, str],
    ] = {}
    for fragment in occurrences:
        containers = [
            candidate
            for candidate in occurrences
            if _strictly_contains(candidate, fragment)
        ]
        maximal = [
            candidate
            for candidate in containers
            if not any(
                _strictly_contains(other, candidate)
                for other in containers
                if other != candidate
            )
        ]
        if len(maximal) == 1:
            result[fragment] = maximal[0]
    return result


def _strictly_contains(
    outer: tuple[str, int, int, str],
    inner: tuple[str, int, int, str],
) -> bool:
    """Return whether ``outer`` strictly contains ``inner`` in one document."""

    return (
        outer[0] == inner[0]
        and outer[1] <= inner[1]
        and inner[2] <= outer[2]
        and (outer[1] < inner[1] or inner[2] < outer[2])
    )


def _is_generic_type(entity_type: str) -> bool:
    return entity_type.casefold().strip() in _GENERIC_ENTITY_TYPES


def _mapping_to_inference(
    raw: object,
    *,
    text: str,
    label_keys: Sequence[str],
    text_keys: Sequence[str],
    type_map: Mapping[str, str],
    trust_provider_text: bool = True,
) -> MentionInference:
    if not isinstance(raw, Mapping):
        raise ProviderOutputError(f"NER item must be a mapping, got {type(raw).__name__}")
    try:
        start = int(raw["start"])
        end = int(raw["end"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ProviderOutputError(f"NER item has invalid offsets: {raw!r}") from exc
    if start < 0 or end <= start or end > len(text):
        raise ProviderOutputError(f"NER offsets are outside the source text: {raw!r}")

    label = next((str(raw[key]) for key in label_keys if raw.get(key)), "")
    if not label:
        raise ProviderOutputError(f"NER item has no entity label: {raw!r}")
    provided_text = next((str(raw[key]) for key in text_keys if raw.get(key)), "")
    exact_text = text[start:end]
    if trust_provider_text and provided_text and provided_text != exact_text:
        raise ProviderOutputError(
            f"NER text {provided_text!r} does not match source span {exact_text!r}"
        )
    try:
        confidence = float(raw.get("score", raw.get("confidence", 1.0)))
    except (TypeError, ValueError) as exc:
        raise ProviderOutputError(f"NER confidence is invalid: {raw!r}") from exc
    return MentionInference(
        start=start,
        end=end,
        text=exact_text,
        entity_type=_canonical_entity_type(label, type_map=type_map),
        confidence=confidence,
    )


def _canonical_entity_type(label: str, *, type_map: Mapping[str, str]) -> str:
    normalized = label.strip().upper()
    if normalized.startswith(("B-", "I-")):
        normalized = normalized[2:]
    mapped = type_map.get(normalized)
    if mapped:
        return mapped
    words = normalized.replace("-", " ").replace("_", " ").split()
    return "".join(word.title() for word in words) or "Entity"


def _span_is_exact(start: int, end: int, surface: str, text: str) -> bool:
    return (
        0 <= start < end <= len(text) and end - start == len(surface) and text[start:end] == surface
    )


def _validate_provider_mention(
    mention: Mention,
    *,
    document: DocumentRef,
    text: str,
) -> None:
    if mention.document_version != document.version:
        raise ProviderOutputError("mention references a different document version")
    if not mention.evidence.is_exact_for(document, text):
        raise ProviderOutputError("mention evidence is not exact for the document")
    if not mention.provenance.complete:
        raise ProviderOutputError("mention provider provenance is incomplete")


__all__ = [
    "GlinerMentionDetector",
    "LocalGlinerBackend",
    "LocalSpacyBackend",
    "LocalTransformersNerBackend",
    "MentionEnsemble",
    "ModelMentionDetector",
    "SpacyMentionDetector",
    "TransformersMentionDetector",
]
