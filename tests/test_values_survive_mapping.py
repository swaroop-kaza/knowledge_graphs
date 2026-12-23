"""What a file says is what its graph shows: no value changed on the way, and nothing of the pipeline's own beside it."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from knowledge_graphs.benchmarks.tasks.base import construct
from knowledge_graphs.capabilities.graph_data_model.knowledge_view import knowledge_view
from knowledge_graphs.capabilities.structured_mapping.direct_table_mapper import infer_column_type
from knowledge_graphs.capabilities.structured_mapping.standards import (
    RMLMapper,
    RMLMappingConfig,
)
from knowledge_graphs.core import discover


def shown(path: Path, loader: str, mapper: Any) -> list[dict[str, Any]]:
    """The properties a question sees on each node made from ``path``."""

    (source,) = discover().get(loader).factory().load(path)
    graph = discover().get("property_graph_builder").factory().build(mapper.map_source(source))
    return [node.properties for node in knowledge_view(graph).nodes]


@pytest.mark.parametrize(("values", "kind"), [
    (["07030", "10001"], "string"), (["01", "12"], "string"), (["007"], "string"), (["-05", "3"], "string"),
    (["0", "10"], "integer"), (["0.5", "0"], "number"), (["10", "", None], "integer"), ([7, 30], "integer"), ([None], "unknown"),
])
def test_a_column_with_leading_zeros_holds_codes_not_numbers(values: list[object], kind: str) -> None:
    assert infer_column_type(values) == kind


def test_a_code_keeps_its_zeros_through_the_semantic_mapper(tmp_path: Path) -> None:
    table = tmp_path / "offices.csv"
    table.write_text("office,postcode,staff\nHoboken,07030,12\nNew York,10001,40\n")
    found = shown(table, "csv_loader", discover().get("semantic_table_mapper").factory())
    assert {str(value) for node in found for value in node.values()} >= {"07030", "10001", "12", "40"}
    assert not any(value == 7030 for node in found for value in node.values())


COLUMNS = {"part", "standard", "weight"}
CSVW = {"tables": [{"url": "parts.csv", "tableSchema": {
    "primaryKey": "part", "columns": [{"name": name, "titles": name} for name in sorted(COLUMNS)]}}]}


@pytest.mark.parametrize(("mapper", "settings"), [("direct_table_mapper", {}), ("semantic_table_mapper", {}), ("csvw_mapper", {"metadata": CSVW})])
def test_a_table_is_shown_without_the_pipelines_own_fields(tmp_path: Path, mapper: str, settings: dict[str, Any]) -> None:
    table = tmp_path / "parts.csv"
    table.write_text("part,standard,weight\nbolt,ISO 4017,12\nnut,ISO 4032,5\n")
    rows = [node for node in shown(table, "csv_loader", construct(discover().get(mapper).factory, settings)) if node.keys() & COLUMNS]
    assert rows
    for node in rows:
        assert node.keys() <= COLUMNS | {"name", "iri"}, "a column called standard is the user's"


def test_json_paths_are_not_shown(tmp_path: Path) -> None:
    file = tmp_path / "parts.json"
    file.write_text('[{"part": "bolt", "weight": 12}, {"part": "nut", "weight": 5}]')
    for node in shown(file, "json_loader", discover().get("jsonpath_mapper").factory()):
        assert not any(key.startswith("_") for key in node)


def test_an_rml_mapping_leaves_a_column_called_standard_alone(tmp_path: Path) -> None:
    table = tmp_path / "parts.csv"
    table.write_text("part,standard\nbolt,ISO 4017\n")
    config = RMLMappingConfig.model_validate({"triples_maps": [{
        "mapping_id": "parts", "subject_map": {"template": "urn:part:{part}"},
        "predicate_object_maps": [{"predicate_map": {"constant": "urn:v:standard"}, "object_map": {"reference": "standard"}}],
    }]})
    assert any(node.get("standard") == "ISO 4017" for node in shown(table, "csv_loader", RMLMapper(config)))
