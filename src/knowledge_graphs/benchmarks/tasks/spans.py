"""``entity_spans``: find typed character spans in a text (C2, the entity layer)."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Any

from knowledge_graphs.benchmarks.spec import BenchmarkSpec, TechniqueEntry
from knowledge_graphs.benchmarks.tasks.base import (
    Answer,
    CardTask,
    Group,
    construct,
    one_by_one,
    ready,
    variant_for,
)
from knowledge_graphs.capabilities.benchmark_datasets import SpanItem
from knowledge_graphs.capabilities.evaluation_metrics.accuracy_metrics import (
    SPAN_MEASURE,
    TypedSpan,
    span_match_counts,
)
from knowledge_graphs.core.registry import VariantSpec
from knowledge_graphs.domain.claim import DocumentRef
from knowledge_graphs.domain.models import SourceRecord
from knowledge_graphs.runtime.model_contracts import LocalModel, requirement_repo

SpanPredictor = Callable[[str], list[TypedSpan]]
SOURCE = ("entity_extraction", ("mention_detector", "extractor"))
WARM_UP_TEXT = "Ada Lovelace worked in London ."


class EntitySpans(CardTask):
    techniques = SOURCE
    name = "entity_spans"
    measure = SPAN_MEASURE
    shown = ("span_precision", "span_recall", "partial_span_f1")
    cost_label = "s per 1k tokens"

    def __init__(self, predictor: Callable[[str, Mapping[str, Any]], SpanPredictor] | None = None) -> None:
        self._predictor = predictor or build_span_predictor

    def problems(self, spec: BenchmarkSpec, root: Path) -> list[str]:
        unmapped = [f"{entry.name}: no label map, so none of its output would be scored"
                    for entry in spec.techniques if not entry.labels]
        return super().problems(spec, root) + unmapped

    def open(self, entry: TechniqueEntry, spec: BenchmarkSpec) -> AbstractContextManager[Answer]:
        gold_type = {key.casefold(): value for key, value in entry.labels.items()}
        predict = self._predictor(entry.registered, entry.config)
        predict(WARM_UP_TEXT)  # loads the model, so the first item's time is not the load time

        def counted(item: SpanItem, predicted: Sequence[TypedSpan]) -> tuple[Sequence[float], dict[str, Any]]:
            return span_match_counts(predicted, item.gold), {"predicted": predicted}

        def answer(item: SpanItem) -> tuple[Sequence[float], dict[str, Any]]:
            return counted(item, sorted({(start, end, gold_type[kind.casefold()])
                                         for start, end, kind in predict(item.text) if kind.casefold() in gold_type}))

        return ready(one_by_one(answer, lambda item: counted(item, [])))

    def cost(self, group: Group, seconds: float) -> float:
        return 1000 * seconds / max(1, sum(len(item.text.split()) for item in group.items))

    def item_record(self, item: SpanItem) -> dict[str, Any]:
        return {"item_id": item.item_id, "gold": [list(span) for span in item.gold]}


def build_span_predictor(name: str, config: Mapping[str, Any]) -> SpanPredictor:
    """``text -> [(start, end, type)]`` for the registered entity technique ``name``."""

    variant = variant_for(name, *SOURCE)
    if variant.role == "mention_detector":
        detector = variant.factory(_model_for(variant), **config)

        def detect(text: str) -> list[TypedSpan]:
            document = DocumentRef.from_source(SourceRecord.from_text(text))
            mentions = detector.detect(document, text, ())
            return [(m.evidence.span.start, m.evidence.span.end, m.entity_type) for m in mentions]

        return detect

    extractor = construct(variant.factory, config)

    def extract(text: str) -> list[TypedSpan]:
        batch = extractor.extract(SourceRecord.from_text(text))
        return [
            (int(evidence.location["start"]), int(evidence.location["end"]), entity.entity_type)
            for entity in batch.entities
            for evidence in entity.evidence
            if evidence.location.get("kind") == "span"
        ]

    return extract


def _model_for(variant: VariantSpec) -> LocalModel:
    repos = [repo for repo in map(requirement_repo, variant.requires) if repo]
    backend = getattr(variant.factory, "artifact_backend", None)
    if len(repos) != 1 or backend is None:
        raise ValueError(f"{variant.name} must require exactly one model and declare its artifact_backend")
    return LocalModel.resolve(repos[0], backend=backend)


__all__ = ["EntitySpans", "SpanPredictor", "build_span_predictor"]
