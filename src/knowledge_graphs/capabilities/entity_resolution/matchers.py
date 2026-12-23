"""Entity resolution implementations beyond exact matching."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from knowledge_graphs.capabilities.entity_resolution.common import (
    MergeDecision,
    apply_merge_decisions,
    compact_resolution_key,
    current_canonical_name,
    decisions_from_groups,
    resolution_key,
)
from knowledge_graphs.capabilities.entity_resolution.pairs import (
    JoiningRules,
    Pair,
    decisions_from_pair_scores,
)
from knowledge_graphs.core.errors import AdapterNotConfigured
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.models import ConstructionBatch, EntityCandidate


class NormalizedStringResolverConfig(BaseModel):
    """Config for deterministic normalized-string ER."""

    model_config = ConfigDict(extra="forbid")

    confidence: float = Field(default=0.98, ge=0.0, le=1.0)
    strip_suffix_tokens: list[str] = Field(default_factory=lambda: ["inc", "llc", "ltd", "corp", "corporation"])


@variant(
    "entity_resolution",
    "rule_based_matching",
    name="normalized_string_resolver",
    role="resolver",
    kind="rules",
    sources=[
        "sb57357aa5df",  # Graph-Based Entity Resolution for Real-Time Financial Sanctions Screening: Leveraging Knowledge (2026)
        "s3c72991c316",  # dedupeio/dedupe
        "s3744d015c00",  # Graphlet-AI/eridu
    ],
)
class NormalizedStringResolver:
    """Resolve entities by punctuation, whitespace, case, and suffix normalization."""

    name = "normalized_string_resolver"
    technique = "normalized_string_matching"

    def __init__(self, config: NormalizedStringResolverConfig | None = None) -> None:
        self.config = config or NormalizedStringResolverConfig()

    def resolve(self, batch: ConstructionBatch) -> ConstructionBatch:
        decisions = decisions_from_groups(
            batch.entities,
            key_fn=lambda entity: self._key(current_canonical_name(entity)),
            resolver_name=self.name,
            confidence=self.config.confidence,
            reason="normalized_string_key",
        )
        return apply_merge_decisions(
            batch,
            decisions,
            resolver_name=self.name,
            resolver_technique=self.technique,
        )

    def _key(self, value: str) -> str:
        tokens = [
            token
            for token in resolution_key(value).split()
            if token not in {item.casefold() for item in self.config.strip_suffix_tokens}
        ]
        return " ".join(tokens)


class AliasTableResolverConfig(BaseModel):
    """Config for controlled alias-table entity resolution."""

    model_config = ConfigDict(extra="forbid")

    aliases: dict[str, list[str]] = Field(default_factory=dict)
    confidence: float = Field(default=0.99, ge=0.0, le=1.0)
    review_required: bool = False


@variant(
    "entity_resolution",
    "rule_based_matching",
    name="alias_table_resolver",
    role="resolver",
    kind="rules",
    sources=[
        "s9d6ff0dac1d",  # Cross-Lingual Entity Resolution in a Trade Knowledge Graph: Adding 39,534 Aliases to 6,883 Node (2026)
        "sbb42f5cc02b",  # TaeHo Kim's Post: Fixing Entity Resolution Across Language Boundaries with Alias Registry / Tae
    ],
)
class AliasTableResolver:
    """Resolve entities through a configured canonical-name to aliases table."""

    name = "alias_table_resolver"
    technique = "alias_table_matching"

    def __init__(
        self,
        aliases: dict[str, list[str]] | None = None,
        *,
        config: AliasTableResolverConfig | None = None,
    ) -> None:
        self.config = config or AliasTableResolverConfig(aliases=aliases or {})
        self.alias_to_canonical = self._alias_index(self.config.aliases)

    def resolve(self, batch: ConstructionBatch) -> ConstructionBatch:
        decisions: dict[str, MergeDecision] = {}
        for entity in batch.entities:
            prior_name = current_canonical_name(entity)
            raw_alias_key = compact_resolution_key(entity.name)
            prior_alias_key = compact_resolution_key(prior_name)
            canonical_name = self.alias_to_canonical.get(raw_alias_key)
            alias_matched = canonical_name is not None
            if not alias_matched:
                canonical_name = self.alias_to_canonical.get(prior_alias_key, prior_name)
            canonical_name = str(canonical_name)
            canonical_key = resolution_key(canonical_name)
            prior_confidence = float(entity.properties.get("resolution_confidence", self.config.confidence))
            prior_review_required = bool(entity.properties.get("review_required", self.config.review_required))
            decisions[entity.candidate_id] = MergeDecision(
                candidate_id=entity.candidate_id,
                canonical_key=canonical_key,
                canonical_name=canonical_name,
                confidence=self.config.confidence if alias_matched else prior_confidence,
                review_required=self.config.review_required if alias_matched else prior_review_required,
                reason="alias_table" if alias_matched else "alias_table_passthrough",
            )
        return apply_merge_decisions(
            batch,
            decisions,
            resolver_name=self.name,
            resolver_technique=self.technique,
        )

    @staticmethod
    def _alias_index(aliases: dict[str, list[str]]) -> dict[str, str]:
        index: dict[str, str] = {}
        for canonical_name, alias_values in aliases.items():
            index[compact_resolution_key(canonical_name)] = canonical_name
            for alias in alias_values:
                index[compact_resolution_key(alias)] = canonical_name
        return index


class RapidFuzzResolverConfig(JoiningRules):
    """Config for RapidFuzz fuzzy entity resolution."""

    threshold: float = Field(default=90.0, ge=0.0, le=100.0)
    review_threshold: float = Field(default=96.0, ge=0.0, le=100.0)
    scorer: str = "WRatio"


@variant(
    "entity_resolution",
    "rule_based_matching",
    name="rapidfuzz_resolver",
    role="resolver",
    kind="rules",
    sources=[
        "sb57357aa5df",  # Graph-Based Entity Resolution for Real-Time Financial Sanctions Screening: Leveraging Knowledge (2026)
    ],
)
class RapidFuzzResolver:
    """Resolve near-duplicate entity names with RapidFuzz string similarity."""

    name = "rapidfuzz_resolver"
    technique = "rapidfuzz_fuzzy_matching"

    def __init__(self, config: RapidFuzzResolverConfig | None = None) -> None:
        self.config = config or RapidFuzzResolverConfig()

    def resolve(self, batch: ConstructionBatch) -> ConstructionBatch:
        decisions: dict[str, MergeDecision] = {}
        entities_by_type: dict[str, list[EntityCandidate]] = {}
        for entity in batch.entities:
            entities_by_type.setdefault(entity.entity_type, []).append(entity)

        for entities in entities_by_type.values():
            decisions.update(
                decisions_from_pair_scores(
                    entities,
                    self._pair_scores(entities, lowest=self.config.threshold - 100 * self.config.margin),
                    threshold=self.config.threshold / 100.0,
                    review_threshold=self.config.review_threshold / 100.0,
                    reason="rapidfuzz_similarity",
                    rules=self.config,
                    include_singletons=True,
                )
            )

        return apply_merge_decisions(
            batch,
            decisions,
            resolver_name=self.name,
            resolver_technique=self.technique,
        )

    def _pair_scores(self, entities: list[EntityCandidate], *, lowest: float, at_once: int = 1024) -> dict[Pair, float]:
        """Every pair at or above ``lowest``, in percent, scored in RapidFuzz's own code on all processors."""

        process, scorer = self._rapidfuzz()
        names = [resolution_key(current_canonical_name(entity)) for entity in entities]
        found: dict[Pair, float] = {}
        for start in range(0, len(names), at_once):
            scores = process.cdist(names[start:start + at_once], names[start:], scorer=scorer, workers=-1,
                                   score_cutoff=max(lowest, 0.0))
            rows, columns = (scores >= max(lowest, 1e-6)).nonzero()
            for row, column in zip(rows.tolist(), columns.tolist(), strict=True):
                if column > row:  # RapidFuzz scores run 0-100; the shared grouping works in [0, 1].
                    pair = entities[start + row].candidate_id, entities[start + column].candidate_id
                    found[pair] = float(scores[row, column]) / 100.0
        return found

    def _rapidfuzz(self):
        try:
            from rapidfuzz import fuzz, process
        except ImportError as exc:
            raise AdapterNotConfigured(
                "RapidFuzz is not installed. Install the dedup extra or rapidfuzz>=3.9."
            ) from exc
        scorers = {
            "WRatio": fuzz.WRatio,
            "QRatio": fuzz.QRatio,
            "ratio": fuzz.ratio,
            "token_set_ratio": fuzz.token_set_ratio,
            "token_sort_ratio": fuzz.token_sort_ratio,
        }
        return process, scorers.get(self.config.scorer, fuzz.WRatio)


__all__ = [
    "AliasTableResolver",
    "AliasTableResolverConfig",
    "NormalizedStringResolver",
    "NormalizedStringResolverConfig",
    "RapidFuzzResolver",
    "RapidFuzzResolverConfig",
]
