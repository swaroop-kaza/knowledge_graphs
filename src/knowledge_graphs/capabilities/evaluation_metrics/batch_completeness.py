"""How complete a construction batch is: its objects against expected counts, its sources, its attributes.

Not to be confused with ``extraction_coverage.py``, which measures recall against
gold annotations (how much of a source the graph captured).

- **entity_completeness** / **relation_completeness**: distinct entities (by type
  and name) and distinct relations against an expected count (1.0 when no
  estimate is given and the batch has any);
- **source_coverage**: share of input sources that contributed evidence;
- **attribute_coverage**: share of entity attributes that are filled.
"""

from __future__ import annotations

from typing import Any

from knowledge_graphs.domain.models import ConstructionBatch


class BatchCompleteness:
    """Completeness of one construction batch."""

    name = "batch_completeness"

    def evaluate(self, batch: ConstructionBatch, *, estimated_entities: int = 0, estimated_relations: int = 0) -> dict[str, float]:
        unique_entities = {
            (entity.entity_type.casefold(), entity.name.casefold().strip())
            for entity in batch.entities
        }
        unique_relations = {
            (relation.source, relation.relation_type, relation.target)
            for relation in batch.relations
        }
        source_ids = {source.source_id for source in batch.source_records}
        objects: list[Any] = [*batch.entities, *batch.relations, *batch.facts]
        contributing_sources = {
            evidence.source_id
            for item in objects
            for evidence in item.evidence
        }
        expected_entity_count = max(estimated_entities, len(unique_entities), 1)
        expected_relation_count = max(estimated_relations, len(unique_relations), 1)
        return {
            "entity_completeness": min(1.0, len(unique_entities) / expected_entity_count),
            "relation_completeness": min(1.0, len(unique_relations) / expected_relation_count),
            "source_coverage": 1.0 if not source_ids else len(contributing_sources) / len(source_ids),
            "attribute_coverage": self._attribute_coverage(batch),
        }

    @staticmethod
    def _attribute_coverage(batch: ConstructionBatch) -> float:
        if not batch.entities:
            return 1.0
        filled = sum(
            1
            for entity in batch.entities
            for value in entity.properties.values()
            if value not in (None, "")
        )
        possible = sum(max(1, len(entity.properties)) for entity in batch.entities)
        return filled / possible if possible else 1.0


__all__ = ["BatchCompleteness"]
