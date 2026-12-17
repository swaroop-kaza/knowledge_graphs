"""Contracts for the fail-closed, three-pillar product configuration."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from knowledge_graphs.capabilities.construction_pipeline.api import (
    draft_workflow_for_source_type,
    load_sources,
)
from knowledge_graphs.capabilities.construction_pipeline.config import DataToKGConfig

_COMPLETE_CONFIG = Path("configs/data_to_kg_complete.example.yaml")


def test_complete_profile_has_non_disableable_product_gates() -> None:
    config = DataToKGConfig.from_yaml(_COMPLETE_CONFIG)

    assert config.pipeline.graph_model == "hybrid"
    assert config.pipeline.structured_mapping == "semantic"
    assert config.pipeline.evidence_required is True
    assert config.pipeline.validation_required is True
    assert config.pipeline.validation_policy == "reject"
    with pytest.raises(ValidationError):
        DataToKGConfig.model_validate(
            {"pipeline": {"evidence_required": False}}
        )
    with pytest.raises(ValidationError):
        DataToKGConfig.model_validate(
            {"pipeline": {"structured_mapping": "direct"}}
        )


def test_complete_profile_declares_identity_relationship_and_vocabulary() -> None:
    config = DataToKGConfig.from_yaml(_COMPLETE_CONFIG)

    assert config.structured.require_declarations is True
    assert len(config.structured.tables) == 1
    table = config.structured.tables[0]
    assert table.table_name == "examples/data_to_kg/sample.csv"
    assert table.primary_key == ["id"]
    assert table.foreign_keys[0].columns == ["manager_id"]
    assert table.foreign_keys[0].target_key == ["id"]
    assert table.foreign_keys[0].relationship_name == "reports_to"
    assert table.controlled_vocabularies[0].name == "Team"
    assert table.controlled_vocabularies[0].closed is True


def test_complete_profile_constructs_declared_edges_and_deduplicated_concepts() -> None:
    config = DataToKGConfig.from_yaml(_COMPLETE_CONFIG)
    sources = load_sources(
        "examples/data_to_kg/sample.csv",
        source_type="csv",
    )
    result = draft_workflow_for_source_type("csv", config).run(sources)

    assert len(
        [node for node in result.property_graph.nodes if "Team" in node.labels]
    ) == 3
    assert len(
        [edge for edge in result.property_graph.edges if edge.type == "reports_to"]
    ) == 2
    assert result.validation_report.valid


def test_complete_profile_runs_the_model_backed_runtime_on_cached_models() -> None:
    config = DataToKGConfig.from_yaml(_COMPLETE_CONFIG)

    assert config.extraction.runtime_profile == "model_backed"
    assert set(config.extraction.entity_labels) <= {
        "Person",
        "Organization",
        "Location",
        "Event",
        "Product",
        "Date",
        "Concept",
        "System",
        "Service",
        "Incident",
    }
    assert config.unstructured.gliner == "gliner-community/gliner_small-v2.5"
    assert config.unstructured.external_linking is False
    assert (config.llm.provider, config.llm.model) == ("ollama", "qwen3:1.7b-q4_K_M")


def test_technique_toggles_are_not_a_config_section() -> None:
    """Techniques are chosen by source type and the registry, never by YAML on/off switches."""

    with pytest.raises(ValidationError):
        DataToKGConfig.model_validate({"extractors": {"gliner": {"enabled": True}}})


@pytest.mark.parametrize(
    "payload",
    [
        {"unstructured": {"require_all_platform_providers": False}},
        {"unstructured": {"governed_schema_path": " "}},
        {"unstructured": {"unknown_model": "x"}},
        {
            "structured": {
                "require_declarations": True,
                "tables": [],
            }
        },
    ],
)
def test_config_rejects_invalid_profiles(payload: object) -> None:
    with pytest.raises(ValidationError):
        DataToKGConfig.model_validate(payload)
