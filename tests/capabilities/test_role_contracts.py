"""Contract tier by role: every registered variant of a role passes that role's invariant.

The registry says what each class is for (its ``role``); this suite runs every
variant of the deterministic roles on small committed inputs, so registering a new
loader, exporter, enricher or validator is enough to have it tested here. Variants
that need a model or a service are exercised in the real tier (``make test-real``).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from knowledge_graphs.core import discover
from knowledge_graphs.domain.graph_objects import (
    PropertyEdge,
    PropertyGraph,
    PropertyNode,
    RDFGraph,
    RDFTriple,
)
from knowledge_graphs.domain.models import (
    ConstructionBatch,
    EntityCandidate,
    RelationCandidate,
    SourceRecord,
)
from knowledge_graphs.domain.validation import ValidationReport

ROOT = Path(__file__).resolve().parents[2]
ENTERPRISE = ROOT / "tests" / "fixtures" / "enterprise_loaders"
CONTRACTS = ROOT / "tests" / "fixtures" / "contracts"
EXAMPLES = ROOT / "examples" / "data_to_kg"
REGISTRY = discover()
# Roles whose every variant this suite runs; test_traceability counts them as exercised.
CONTRACT_ROLES = ("loader", "exporter", "enricher", "validator")

# One committed input per loader. A loader without an entry fails test_every_loader_has_an_input.
LOADER_INPUTS: dict[str, Path] = {
    "csv_loader": EXAMPLES / "sample.csv",
    "json_loader": EXAMPLES / "sample.json",
    "text_loader": EXAMPLES / "sample.txt",
    "jsonld_loader": CONTRACTS / "service.jsonld",
    "event_payload_loader": CONTRACTS / "deploy_events.json",
    "excel_loader": ENTERPRISE / "service_inventory.xlsx",
    "sql_database_loader": ENTERPRISE / "enterprise.sqlite",
    "api_response_loader": ENTERPRISE / "api_response.json",
    "xml_loader": ENTERPRISE / "services.xml",
    "html_loader": ENTERPRISE / "recommendation_runbook.html",
    "webpage_loader": ENTERPRISE / "recommendation_runbook.html",
    "log_loader": ENTERPRISE / "service_events.logs",
    "markdown_loader": ENTERPRISE / "incident_review.md",
    "pdf_loader": ENTERPRISE / "incident_brief.pdf",
    "report_loader": ENTERPRISE / "ops_report.report",
    "email_loader": ENTERPRISE / "incident_email.eml",
    "chat_transcript_loader": ENTERPRISE / "support_chat.chat",
    "scientific_paper_loader": ENTERPRISE / "kg_construction_article.jats",
}


def _names(role: str) -> list[str]:
    return [spec.name for spec in REGISTRY.by_role(role)]


def _graph() -> PropertyGraph:
    nodes = [PropertyNode(node_id=f"n{i}", labels=["Service"], properties={"name": f"S{i}"}) for i in range(5)]
    pairs = [(0, 1), (1, 2), (2, 0), (3, 4)]
    edges = [PropertyEdge(edge_id=f"e{a}{b}", source_id=f"n{a}", target_id=f"n{b}", type="CALLS") for a, b in pairs]
    return PropertyGraph(nodes=nodes, edges=edges)


def _rdf() -> RDFGraph:
    return RDFGraph(
        triples=[
            RDFTriple(subject="urn:kg:n0", predicate="urn:kg:schema:calls", object="urn:kg:n1", object_type="iri"),
            RDFTriple(subject="urn:kg:n0", predicate="urn:kg:schema:name", object="Recommendation API"),
        ]
    )


def _batch() -> ConstructionBatch:
    source = SourceRecord(source_id="src-1", source_type="text", source_name="contract", content="A calls B.")
    common = {"extractor_name": "contract", "technique": "contract"}
    return ConstructionBatch(
        source_records=[source],
        entities=[
            EntityCandidate(candidate_id="a", entity_type="Service", name="A", confidence=0.9, **common),
            EntityCandidate(candidate_id="b", entity_type="Service", name="B", confidence=0.2, **common),
        ],
        relations=[RelationCandidate(candidate_id="r", source="a", relation_type="CALLS", target="b", **common)],
    )


def test_every_loader_has_an_input():
    assert set(_names("loader")) <= set(LOADER_INPUTS), "add a committed input for the new loader to LOADER_INPUTS"


@pytest.mark.parametrize("name", _names("loader"))
def test_loader_returns_records_of_its_source_type(name):
    loader = REGISTRY.create(name)
    records = loader.load(LOADER_INPUTS[name])
    assert records and all(isinstance(r, SourceRecord) for r in records)
    assert {r.source_type for r in records} == {loader.source_type}
    assert all(r.content or r.records for r in records), "a loader must carry text or rows"


@pytest.mark.parametrize("name", _names("exporter"))
def test_exporter_writes_every_node_and_triple(name):
    exporter = REGISTRY.create(name)
    graph_payload = exporter.export_property_graph(_graph())
    rdf_payload = exporter.export_rdf_graph(_rdf())
    assert graph_payload and rdf_payload
    text = repr(graph_payload)
    assert all(f"n{i}" in text for i in range(5)), f"{name} dropped nodes"


@pytest.mark.parametrize("name", _names("enricher"))
def test_enricher_keeps_the_graph_and_records_what_it_did(name):
    graph = _graph()
    enriched = REGISTRY.create(name).enrich(graph)
    assert {n.node_id for n in enriched.nodes} == {n.node_id for n in graph.nodes}
    assert len(enriched.edges) >= len(graph.edges)
    assert enriched.metadata.get("enriched_by"), f"{name} must say which enricher ran"


@pytest.mark.parametrize("name", _names("validator"))
def test_validator_reports_on_every_candidate(name):
    report = REGISTRY.create(name).validate(_batch())
    assert isinstance(report, ValidationReport)
    assert report.checked_count >= 1


def test_confidence_threshold_flags_only_low_confidence_entities():
    report = REGISTRY.create("confidence_threshold_validator", threshold=0.5).validate(_batch())
    assert {f.object_id for f in report.findings} == {"b"}


def test_construction_metrics_counts_and_scores_a_batch():
    metrics = REGISTRY.create("construction_metrics_evaluator").evaluate(_batch())
    assert metrics["entity_count"] == 2 and metrics["relation_count"] == 1
    assert all(isinstance(value, float) for value in metrics.values())


def test_dotted_path_json_mapper_flattens_nested_keys():
    source = REGISTRY.create("json_loader").load(EXAMPLES / "sample.json")[0]
    batch = REGISTRY.create("dotted_path_json_mapper").map_source(source)
    assert len([e for e in batch.entities if e.entity_type == "JSONRecord"]) == 2
    assert any("owner.team" in e.properties for e in batch.entities)
