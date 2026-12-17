"""GLiNER zero-shot entity extraction.

:class:`GlinerBackend` is the one GLiNER inference path, and :func:`load_gliner`
the one GLiNER loader. The registered ``gliner_entity_extractor`` and the
model-backed runtime's mention detector (``mentions.py``) are two roles over the
backend; GLiNER RelEx (``relation_extraction/model_relations.py``) loads its
model through ``load_gliner``.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, Field

from knowledge_graphs.capabilities.ontology_learning.label_proposal import (
    normalize_label_name,
)
from knowledge_graphs.common.numbers import as_float
from knowledge_graphs.core.errors import AdapterNotConfigured
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.evidence import span_evidence
from knowledge_graphs.domain.models import ConstructionBatch, EntityCandidate, SourceRecord
from knowledge_graphs.runtime.logs import step
from knowledge_graphs.runtime.model_contracts import (
    LocalModel,
    enforce_offline_model_environment,
    require_local_directory,
)

log = logging.getLogger(__name__)


class GlinerModelProtocol(Protocol):
    """Minimal GLiNER model interface used by the extractor."""

    def predict_entities(
        self,
        text: str,
        labels: list[str],
        *,
        threshold: float = 0.5,
        flat_ner: bool = True,
    ) -> list[dict[str, Any]]:
        """Return GLiNER entity dictionaries."""


DEFAULT_MAX_CHUNK_CHARS = 1500
"""GLiNER truncates past ~384 words, so longer text is split on line or sentence ends."""


class GlinerBackend:
    """GLiNER inference over a whole text: chunked to fit the model, offsets mapped back to the text.

    ``model_source`` is a cached :class:`LocalModel` or a Hub id resolved from the
    local cache on first use; ``model`` injects an already loaded model.
    """

    def __init__(
        self,
        model_source: LocalModel | str,
        *,
        model: GlinerModelProtocol | None = None,
        max_chunk_chars: int = DEFAULT_MAX_CHUNK_CHARS,
    ) -> None:
        self.model_source = model_source
        self.max_chunk_chars = max_chunk_chars
        self._model = model

    def predict(
        self,
        text: str,
        labels: Sequence[str],
        *,
        threshold: float,
        flat_ner: bool,
    ) -> list[dict[str, Any]]:
        """GLiNER's entity dictionaries for ``text``, with ``start`` and ``end`` relative to the whole text."""

        model = self.load()
        predictions: list[dict[str, Any]] = []
        for offset, chunk in _chunks(text, self.max_chunk_chars):
            for raw in model.predict_entities(chunk, list(labels), threshold=threshold, flat_ner=flat_ner):
                shifted = dict(raw)
                for key in ("start", "end"):
                    if key in raw:
                        shifted[key] = int(raw[key]) + offset
                predictions.append(shifted)
        return predictions

    def load(self) -> GlinerModelProtocol:
        if self._model is None:
            source = self.model_source
            artifact = source if isinstance(source, LocalModel) else LocalModel.resolve(source, backend="gliner")
            self._model = load_gliner(artifact)
        return self._model


class GlinerConfig(BaseModel):
    """Configuration for GLiNER inference."""

    model_config = ConfigDict(extra="forbid")

    model_name: str = "gliner-community/gliner_small-v2.5"
    threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    flat_ner: bool = True
    labels: list[str] = Field(default_factory=list)
    max_chunk_chars: int = Field(default=DEFAULT_MAX_CHUNK_CHARS, gt=0)
    """GLiNER truncates past ~384 words, so longer text is split on line or sentence ends."""
    schema_version: str = "v1"


@variant(
    "entity_extraction",
    "zero_shot_ner",
    name="gliner_entity_extractor",
    role="extractor",
    kind="ml",
    inputs=('text',),
    requires=('hf:gliner-community/gliner_small-v2.5',),
    sources=[
        "s7c1b3675f17",  # arshad234567/Hybrid-Healthcare-Retrieval-System-with-Qdrant-QQL-Neo4j-and-GLiNER2
        "s243d86b73d7",  # LLM-free knowledge graph extraction with GLiNER, and the two fixes it needed
        "se4552bc1b6e",  # GliNER2: Extracting Structured Information from Text
    ],
)
class GlinerEntityExtractor:
    """Extract entity spans with GLiNER using dynamic zero-shot labels."""

    name = "gliner_entity_extractor"
    technique = "zero_shot_gliner"

    def __init__(
        self,
        config: GlinerConfig | None = None,
        *,
        model: GlinerModelProtocol | None = None,
    ) -> None:
        self.config = config or GlinerConfig()
        self.backend = GlinerBackend(self.config.model_name, model=model, max_chunk_chars=self.config.max_chunk_chars)

    def extract(self, source: SourceRecord, *, labels: list[str] | None = None) -> ConstructionBatch:
        """Run GLiNER over a source record and return evidence-backed entities."""

        text = source.content or "\n".join(repr(row) for row in source.records)
        effective_labels = [normalize_label_name(label) for label in (labels or self.config.labels)]
        effective_labels = [label for label in dict.fromkeys(effective_labels) if label]
        if not effective_labels:
            raise AdapterNotConfigured("GLiNER extraction requires at least one entity label.")

        raw_entities = self.backend.predict(
            text, effective_labels, threshold=self.config.threshold, flat_ner=self.config.flat_ner
        )

        entities: list[EntityCandidate] = []
        seen: set[tuple[str, int, int]] = set()
        for raw_entity in raw_entities:
            label = normalize_label_name(str(raw_entity.get("label", raw_entity.get("entity", ""))))
            entity_text = str(raw_entity.get("text", raw_entity.get("word", "")))
            start = int(raw_entity.get("start", -1))
            end = int(raw_entity.get("end", -1))
            if not label or not entity_text or start < 0 or end <= start:
                continue
            key = (label, start, end)
            if key in seen:
                continue
            seen.add(key)
            evidence = [span_evidence(source, start=start, end=end, text=entity_text)]
            score = raw_entity.get("score", raw_entity.get("confidence", 0.7))
            entities.append(
                EntityCandidate.build(
                    entity_type=label,
                    name=entity_text,
                    properties={
                        "start": start,
                        "end": end,
                        "gliner_label": label,
                        "gliner_model": self.config.model_name,
                    },
                    evidence=evidence,
                    confidence=as_float(score, 0.7),
                    extractor_name=self.name,
                    technique=self.technique,
                    schema_version=self.config.schema_version,
                    provenance_metadata={
                        "model_name": self.config.model_name,
                        "threshold": self.config.threshold,
                    },
                )
            )

        return ConstructionBatch(
            source_records=[source],
            entities=entities,
            metadata={
                "extractor": self.name,
                "model_name": self.config.model_name,
                "threshold": self.config.threshold,
                "labels": effective_labels,
            },
        )


def _chunks(text: str, limit: int) -> list[tuple[int, str]]:
    """``(offset, piece)`` pieces of at most ``limit`` characters, cut after a newline or ". " when possible."""

    pieces: list[tuple[int, str]] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + limit)
        if end < len(text):
            cut = max(text.rfind("\n", start, end), text.rfind(". ", start, end))
            if cut > start:
                end = cut + 1
        pieces.append((start, text[start:end]))
        start = end
    return pieces


def load_gliner(model: LocalModel) -> Any:
    """Load a GLiNER model from its local cache snapshot onto its device; never downloads.

    The one GLiNER loader: :class:`GlinerBackend` and GLiNER RelEx both use it.
    """

    try:
        from gliner import GLiNER
    except ImportError as exc:  # pragma: no cover - gliner is a dependency
        raise AdapterNotConfigured("GLiNER is not installed. Fix: `pip install -e .`") from exc
    require_local_directory(model.local_path, model_name=model.model_version)
    with step(log, "load GLiNER", model=model.model_version, device=model.device):
        enforce_offline_model_environment()
        loaded = GLiNER.from_pretrained(str(model.local_path), local_files_only=True)
        return loaded.to(model.device) if hasattr(loaded, "to") else loaded


__all__ = ["GlinerBackend", "GlinerConfig", "GlinerEntityExtractor", "GlinerModelProtocol", "load_gliner"]
