"""``entity_matching``: find the records of two sources that are the same thing (E1).

A resolver sees every record of a split at once, as it would in a pipeline: a name, and
the other fields as a description. Each true entity is one item.

A technique with ``answered_questions: n`` in its settings is resolved twice: the first run
lists the pairs it left open, the labels answer the first ``n``, and the second run follows
them. It shows what somebody who knows the records adds by answering that many questions.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Any, cast

from knowledge_graphs.benchmarks.spec import BenchmarkSpec, TechniqueEntry
from knowledge_graphs.benchmarks.tasks.base import (
    Answer,
    CardTask,
    Group,
    Scored,
    TechniqueCheck,
    construct,
    ready,
    variant_for,
)
from knowledge_graphs.capabilities.benchmark_datasets import MatchedEntity
from knowledge_graphs.capabilities.evaluation_metrics.entity_resolution_metrics import (
    MATCH_MEASURE,
    entity_match_rows,
)
from knowledge_graphs.domain.models import (
    ConstructionBatch,
    EntityCandidate,
    EvidenceRef,
    SourceRecord,
)

SOURCE = ("entity_resolution", ("resolver",))
LEFT_ALONE = "records_left_alone"
"""The technique that joins nothing. Joining nothing is never wrong, so a resolver has to be shown to beat it."""
QUESTIONS = "answered_questions"
"""The setting that says how many of a resolver's open questions the labels answer."""


def as_batch(items: list[MatchedEntity]) -> ConstructionBatch:
    """The records as entity candidates, in an order that does not give away which belong together."""

    sources = {name: SourceRecord.from_text(name, source_name=name)
               for name in sorted({record.source for item in items for record in item.records})}
    entities = []
    for record in sorted((record for item in items for record in item.records), key=lambda record: record.record_id):
        source = sources[record.source]
        entities.append(EntityCandidate(
            candidate_id=record.record_id,
            name=record.name,
            entity_type="Record",
            properties={**record.fields, "description": " ".join(record.fields.values())},
            evidence=[EvidenceRef.build(source, location={"kind": "row", "row_index": record.record_id}, text=record.name)],
            extractor_name="benchmark",
            technique="given",
        ))
    return ConstructionBatch(source_records=list(sources.values()), entities=entities)


Resolve = Callable[[ConstructionBatch], ConstructionBatch]


def _unchanged(batch: ConstructionBatch) -> ConstructionBatch:
    return batch


class EntityMatching(CardTask):
    techniques = SOURCE
    name = "entity_matching"
    measure = MATCH_MEASURE
    shown = ("b3_precision", "b3_recall", "pairwise_f1", "pairwise_precision", "pairwise_recall", "over_merge_rate")
    cost_label = "s in all"

    def check(self, entry: TechniqueEntry) -> TechniqueCheck:
        return TechniqueCheck(entry.name) if entry.registered == LEFT_ALONE else super().check(entry)

    def open(self, entry: TechniqueEntry, spec: BenchmarkSpec) -> AbstractContextManager[Answer]:
        config = dict(entry.config)
        questions = int(config.pop(QUESTIONS, 0))

        def resolver(answers: list[dict[str, Any]]) -> Resolve:
            if entry.registered == LEFT_ALONE:
                return _unchanged
            settings = {**config, "answers": answers} if questions else config
            return cast(Resolve, construct(variant_for(entry.registered, *SOURCE).factory, settings).resolve)

        resolve = resolver([])
        resolve(as_batch([]))  # nothing to resolve, but a wrong setting shows here

        def run(group: Group) -> list[Scored]:
            gold = {record.record_id: item.item_id for item in group.items for record in item.records}
            error = None
            try:
                resolved = resolve(as_batch(list(group.items)))
                if questions:
                    answers = [{"left": asked["left"], "right": asked["right"], "same": gold[asked["left"]] == gold[asked["right"]]}
                               for asked in resolved.metadata["open_questions"][:questions]]
                    resolved = resolver(answers)(as_batch(list(group.items)))
                clusters = {entity.candidate_id: str(entity.properties.get("canonical_entity_id", entity.candidate_id))
                            for entity in resolved.entities}
            except Exception as exc:  # noqa: BLE001 - nothing was resolved, so every record stands alone
                error, clusters = f"{type(exc).__name__}: {exc}", {record: record for record in gold}
            rows = entity_match_rows(clusters, gold)
            return [Scored(rows[item.item_id], {}, error) for item in group.items]

        return ready(run)

    def cost(self, group: Group, seconds: float) -> float:
        return seconds

    def item_record(self, item: MatchedEntity) -> dict[str, Any]:
        return {"item_id": item.item_id, "records": len(item.records)}


__all__ = ["LEFT_ALONE", "EntityMatching", "as_batch"]
