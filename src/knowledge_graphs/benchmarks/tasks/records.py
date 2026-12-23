"""``record_to_graph``: turn records into a graph without losing or adding a value (C1).

A whole file is converted at once, as a user would, and the graph's nodes are traced
back to their record by the evidence they carry. What is scored is the finished graph
as a question sees it: :func:`knowledge_view` of what ``property_graph_builder`` made.
"""

from __future__ import annotations

import re
import tempfile
from collections import defaultdict
from collections.abc import Iterator, Mapping, Sequence
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Any

from knowledge_graphs.benchmarks.spec import BenchmarkSpec, TechniqueEntry
from knowledge_graphs.benchmarks.tasks.base import (
    Answer,
    CardTask,
    Group,
    Scored,
    construct,
    ready,
    variant_for,
)
from knowledge_graphs.capabilities.benchmark_datasets import RecordItem
from knowledge_graphs.capabilities.evaluation_metrics.record_fidelity import (
    FIDELITY_MEASURE,
    fidelity_row,
)
from knowledge_graphs.capabilities.graph_data_model.knowledge_view import knowledge_view
from knowledge_graphs.core import discover
from knowledge_graphs.domain.models import SourceRecord

SOURCE = ("structured_mapping", ("mapper",))
_INDEX = re.compile(r"\[(\d+)\]")


def one_file(items: Sequence[RecordItem]) -> tuple[str, str]:
    """The records as one file of their format, and the loader that reads it."""

    texts = [item.source for item in items]
    kind = items[0].source_type
    if kind == "csv":  # each item is a header and one row
        return texts[0].split("\n", 1)[0] + "\n" + "".join(text.split("\n", 1)[1] for text in texts), kind
    if kind == "json":
        return "[" + ",\n".join(texts) + "]", kind
    if kind == "xml":
        return "<Records>" + "\n".join(texts) + "</Records>", kind
    return "\n".join(texts), kind


class RecordToGraph(CardTask):
    techniques = SOURCE
    name = "record_to_graph"
    measure = FIDELITY_MEASURE
    shown = ("source_values_kept", "graph_values_from_source")
    cost_label = "ms per record"

    def open(self, entry: TechniqueEntry, spec: BenchmarkSpec) -> AbstractContextManager[Answer]:
        variant = variant_for(entry.registered, *SOURCE)

        def run(group: Group) -> list[Scored]:
            try:
                mapper = construct(variant.factory, entry.config.get(group.name, {}))
                stated = _values_by_record(mapper, group.items)
            except Exception as exc:  # noqa: BLE001 - the whole file failed, so every record in it did
                error = f"{type(exc).__name__}: {exc}"
                return [Scored(fidelity_row(item.values.values(), ()), {}, error) for item in group.items]
            return [Scored(fidelity_row(item.values.values(), stated[index]), {})
                    for index, item in enumerate(group.items)]

        return ready(run)

    def cost(self, group: Group, seconds: float) -> float:
        return 1000 * seconds / max(1, len(group.items))

    def item_record(self, item: RecordItem) -> dict[str, Any]:
        return {"item_id": item.item_id}


def _values_by_record(mapper: Any, items: Sequence[RecordItem]) -> Mapping[int, list[Any]]:
    text, kind = one_file(items)
    with tempfile.TemporaryDirectory(prefix="kg_benchmark_") as folder:
        path = Path(folder) / f"records.{kind}"
        path.write_text(text, encoding="utf-8")
        sources: list[SourceRecord] = discover().get(f"{kind}_loader").factory().load(path)
        builder = discover().get("property_graph_builder").factory()
        graphs = [builder.build(mapper.map_source(source)) for source in sources]
    found: dict[int, list[Any]] = defaultdict(list)
    for graph in graphs:
        records = {node.node_id: set(_records(node.properties.get("evidence_locations"))) for node in graph.nodes}
        for node in knowledge_view(graph).nodes:
            for record in records[node.node_id]:
                found[record] += node.properties.values()
    return found


def _records(locations: Any) -> Iterator[int]:
    """The positions in the file that a node's evidence points to, whichever way its mapper writes them."""

    for location in locations or ():
        if "row_index" in location:
            yield int(location["row_index"])
        elif "line_number" in location:
            yield int(location["line_number"]) - 1
        elif match := _INDEX.search(str(location.get("path", ""))):
            yield int(match[1])


__all__ = ["RecordToGraph", "one_file"]
