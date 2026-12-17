"""Entity resolution by an embedding model or a cross-encoder.

These two registered resolvers own their models and their pair scoring. The
publishing runtime's identity ensemble (``identity.py``) calls them rather than
loading a model of its own, so each model is loaded and scored in one place.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from itertools import combinations
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field

from knowledge_graphs.capabilities.entity_resolution.common import (
    apply_merge_decisions,
    current_canonical_name,
    decisions_from_pair_scores,
)
from knowledge_graphs.common.vectors import cosine
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.models import ConstructionBatch, EntityCandidate
from knowledge_graphs.runtime.model_contracts import (
    LocalModel,
    load_cross_encoder,
    load_sentence_transformer,
)


class EmbeddingModelProtocol(Protocol):
    """Minimal embedding model protocol."""

    def encode(self, texts: list[str]) -> list[list[float]]:
        """Return one vector per input text."""


class CrossEncoderModelProtocol(Protocol):
    """Minimal cross-encoder pair scoring protocol."""

    def predict(self, pairs: list[tuple[str, str]]) -> list[float]:
        """Return one score per text pair."""


class EmbeddingResolverConfig(BaseModel):
    """Configuration for embedding similarity entity resolution."""

    model_config = ConfigDict(extra="forbid")

    model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    device: str | None = None
    threshold: float = Field(default=0.86, ge=0.0, le=1.0)
    review_threshold: float = Field(default=0.94, ge=0.0, le=1.0)
    block_by_type: bool = True
    schema_version: str = "v1"


class CrossEncoderResolverConfig(BaseModel):
    """Configuration for cross-encoder pairwise entity resolution."""

    model_config = ConfigDict(extra="forbid")

    model_name: str = "cross-encoder/stsb-roberta-base"
    device: str | None = None
    threshold: float = Field(default=0.82, ge=0.0, le=1.0)
    review_threshold: float = Field(default=0.93, ge=0.0, le=1.0)
    block_by_type: bool = True
    max_pairs: int = Field(default=5000, ge=1)
    schema_version: str = "v1"


@variant(
    "entity_resolution",
    "ml_llm_matching",
    name="embedding_resolver",
    role="resolver",
    kind="embedding",
    requires=('hf:sentence-transformers/all-MiniLM-L6-v2',),
    sources=[
        "sf1369cc7444",  # 2015 Ieee International Conference on Big Data (big Data) Holistic Entity Matching across Knowl
        "se97a75f0ff7",  # Entity Matching in Digital Humanities Knowledge Graphs (2021)
        "s9dcc95f1bbe",  # Leveraging Multi-Modal Information for Cross-Lingual Entity Matching across Knowledge Graphs (2022)
    ],
)
class EmbeddingResolver:
    """Resolve entities using vector embedding cosine similarity."""

    name = "embedding_resolver"
    technique = "embedding_similarity_matching"

    def __init__(
        self,
        config: EmbeddingResolverConfig | None = None,
        *,
        model: EmbeddingModelProtocol | None = None,
    ) -> None:
        self.config = config or EmbeddingResolverConfig()
        self.model = model

    @classmethod
    def from_local_model(
        cls, artifact: LocalModel, *, model: EmbeddingModelProtocol | None = None
    ) -> EmbeddingResolver:
        """The resolver over a model already in the local cache, on that model's device."""

        return cls(EmbeddingResolverConfig(model_name=str(artifact.local_path), device=artifact.device), model=model)

    def encode(self, texts: list[str]) -> list[list[float]]:
        """One vector per text, from this resolver's model (loaded once, on first use)."""

        return self._model().encode(texts)

    def resolve(self, batch: ConstructionBatch) -> ConstructionBatch:
        texts = [_entity_resolution_text(entity) for entity in batch.entities]
        vectors = self.encode(texts)
        pair_scores = _embedding_pair_scores(batch.entities, vectors, block_by_type=self.config.block_by_type)
        decisions = decisions_from_pair_scores(
            batch.entities,
            pair_scores,
            threshold=self.config.threshold,
            review_threshold=self.config.review_threshold,
            reason="embedding_cosine_similarity",
        )
        return apply_merge_decisions(
            batch,
            decisions,
            resolver_name=self.name,
            resolver_technique=self.technique,
        )

    def _model(self) -> EmbeddingModelProtocol:
        if self.model is not None:
            return self.model
        self.model = load_sentence_transformer(self.config.model_name, self.config.device)
        return self.model


@variant(
    "entity_resolution",
    "ml_llm_matching",
    name="cross_encoder_resolver",
    role="resolver",
    kind="ml",
    requires=('hf:cross-encoder/stsb-roberta-base',),
    sources=[
        "sf1369cc7444",  # 2015 Ieee International Conference on Big Data (big Data) Holistic Entity Matching across Knowl
        "se97a75f0ff7",  # Entity Matching in Digital Humanities Knowledge Graphs (2021)
        "s9dcc95f1bbe",  # Leveraging Multi-Modal Information for Cross-Lingual Entity Matching across Knowledge Graphs (2022)
    ],
)
class CrossEncoderResolver:
    """Resolve entities using pairwise cross-encoder scores."""

    name = "cross_encoder_resolver"
    technique = "cross_encoder_pair_scoring"

    def __init__(
        self,
        config: CrossEncoderResolverConfig | None = None,
        *,
        model: CrossEncoderModelProtocol | None = None,
    ) -> None:
        self.config = config or CrossEncoderResolverConfig()
        self.model = model

    @classmethod
    def from_local_model(
        cls, artifact: LocalModel, *, model: CrossEncoderModelProtocol | None = None
    ) -> CrossEncoderResolver:
        """The resolver over a model already in the local cache, on that model's device."""

        return cls(
            CrossEncoderResolverConfig(model_name=str(artifact.local_path), device=artifact.device), model=model
        )

    def score(self, pairs: list[tuple[str, str]]) -> list[float]:
        """One score in [0, 1] per text pair, from this resolver's model (loaded once, on first use)."""

        return [cross_encoder_probability(value) for value in self._model().predict(pairs)]

    def resolve(self, batch: ConstructionBatch) -> ConstructionBatch:
        pairs: list[tuple[EntityCandidate, EntityCandidate]] = []
        text_pairs: list[tuple[str, str]] = []
        for left, right in _candidate_pairs(batch.entities, block_by_type=self.config.block_by_type):
            pairs.append((left, right))
            text_pairs.append((_entity_resolution_text(left), _entity_resolution_text(right)))
            if len(pairs) >= self.config.max_pairs:
                break
        scores = self.score(text_pairs)
        pair_scores = {
            (left.candidate_id, right.candidate_id): score
            for (left, right), score in zip(pairs, scores, strict=False)
        }
        decisions = decisions_from_pair_scores(
            batch.entities,
            pair_scores,
            threshold=self.config.threshold,
            review_threshold=self.config.review_threshold,
            reason="cross_encoder_pair_score",
        )
        return apply_merge_decisions(
            batch,
            decisions,
            resolver_name=self.name,
            resolver_technique=self.technique,
        )

    def _model(self) -> CrossEncoderModelProtocol:
        if self.model is not None:
            return self.model
        self.model = load_cross_encoder(self.config.model_name, self.config.device)
        return self.model


def _entity_resolution_text(entity: EntityCandidate) -> str:
    description = entity.properties.get("description") or entity.properties.get("label") or ""
    return f"{entity.entity_type}: {current_canonical_name(entity)} {description}".strip()


def _candidate_pairs(
    entities: list[EntityCandidate],
    *,
    block_by_type: bool,
) -> list[tuple[EntityCandidate, EntityCandidate]]:
    if not block_by_type:
        return list(combinations(entities, 2))
    pairs: list[tuple[EntityCandidate, EntityCandidate]] = []
    entities_by_type: dict[str, list[EntityCandidate]] = {}
    for entity in entities:
        entities_by_type.setdefault(entity.entity_type, []).append(entity)
    for typed_entities in entities_by_type.values():
        pairs.extend(combinations(typed_entities, 2))
    return pairs


def _embedding_pair_scores(
    entities: list[EntityCandidate],
    vectors: Sequence[Sequence[float]],
    *,
    block_by_type: bool,
) -> dict[tuple[str, str], float]:
    vector_by_id = {
        entity.candidate_id: vector
        for entity, vector in zip(entities, vectors, strict=False)
    }
    scores: dict[tuple[str, str], float] = {}
    for left, right in _candidate_pairs(entities, block_by_type=block_by_type):
        scores[(left.candidate_id, right.candidate_id)] = unit_cosine(
            vector_by_id.get(left.candidate_id, []),
            vector_by_id.get(right.candidate_id, []),
        )
    return scores


def unit_cosine(left: Sequence[float], right: Sequence[float], *, strict: bool = False) -> float:
    """Cosine similarity clipped to [0, 1].

    Unusable vectors (empty, or of different lengths) never support a merge: they
    score 0, or raise ``ValueError`` when ``strict`` (an identity vote must not
    pass silently on a broken model).
    """

    if len(left) == 0 or len(left) != len(right):
        if strict:
            raise ValueError("identity vectors must have the same non-zero dimension")
        return 0.0
    return max(0.0, min(1.0, cosine(left, right)))


def cross_encoder_probability(value: float) -> float:
    """A cross-encoder output as a score in [0, 1]: probabilities pass through, logits go through a sigmoid."""

    score = float(value)
    if 0.0 <= score <= 1.0:
        return score
    return 1.0 / (1.0 + math.exp(-score))


__all__ = [
    "CrossEncoderModelProtocol",
    "CrossEncoderResolver",
    "CrossEncoderResolverConfig",
    "EmbeddingModelProtocol",
    "EmbeddingResolver",
    "EmbeddingResolverConfig",
    "cross_encoder_probability",
    "unit_cosine",
]
