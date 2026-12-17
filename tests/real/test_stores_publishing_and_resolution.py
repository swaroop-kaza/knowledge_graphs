"""The publishing workflow, the graph stores, semantic search and identity resolution, for real.

Neo4j must be running (`docker compose up -d neo4j`); Ladybug runs embedded. The
embedding and cross-encoder models load from the Hugging Face cache. Nothing here is
stubbed: a missing service or model fails with the command that fixes it.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from knowledge_graphs.capabilities.construction_pipeline.api import (
    default_workflow_for_source_type,
    load_sources,
)
from knowledge_graphs.capabilities.construction_pipeline.config import DataToKGConfig
from knowledge_graphs.capabilities.entity_resolution.neural_matching import (
    CrossEncoderResolver,
    CrossEncoderResolverConfig,
    EmbeddingResolver,
    EmbeddingResolverConfig,
)
from knowledge_graphs.capabilities.evaluation_metrics.graph_bound_suite import (
    EmbeddingVectorWorkloadBackend,
    GraphNodeSelector,
    VectorSearchQuery,
    VersionedGraphEvaluationSuite,
)
from knowledge_graphs.capabilities.graph_storage.ingestion import (
    LadybugIngestionAdapter,
    LadybugIngestionConfig,
    Neo4jIngestionAdapter,
    Neo4jIngestionConfig,
)
from knowledge_graphs.capabilities.graph_storage.synthetic_graph import synthetic_property_graph
from knowledge_graphs.domain.evidence import span_evidence
from knowledge_graphs.domain.graph_objects import PropertyGraph, PropertyNode, RDFGraph, RDFTriple
from knowledge_graphs.domain.models import ConstructionBatch, EntityCandidate, SourceRecord
from knowledge_graphs.runtime.services import ServiceSettings

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def services() -> ServiceSettings:
    settings = ServiceSettings.from_environment()
    from neo4j import GraphDatabase

    try:
        with GraphDatabase.driver(
            settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
        ) as driver:
            driver.verify_connectivity()
    except Exception as exc:  # noqa: BLE001 - any connection failure has the same fix
        pytest.fail(
            f"Neo4j is not reachable at {settings.neo4j_uri} ({exc}). Fix: `docker compose up -d neo4j`."
        )
    return settings


@pytest.fixture(autouse=True)
def _from_repository_root(monkeypatch):
    # source ids hash the source name; the sample suites were sealed against repository-relative paths
    monkeypatch.chdir(ROOT)


def test_the_publishing_workflow_passes_every_gate_on_the_sample_csv(services) -> None:
    config = DataToKGConfig.from_yaml("configs/data_to_kg_complete.example.yaml")
    suite = VersionedGraphEvaluationSuite.from_path(config.evaluation_suite_path)
    workflow = default_workflow_for_source_type(
        "csv", config, graph_evaluation_suite=suite, service_runtime=services
    )

    result = workflow.run(load_sources("examples/data_to_kg/sample.csv", source_type="csv"))

    assert result.publication_gate.passed, result.publication_gate.failed_gates
    report = result.intended_use_report
    assert report.graph_backend_id.startswith("neo4j-exact-readback:")
    assert all(family.executed and family.passed for family in report.families.values())
    assert (
        result.quality_report.missing_families == []
    )  # idempotence and operational came from the replay


def test_the_same_file_gets_the_same_ids_however_its_path_is_spelled() -> None:
    config = DataToKGConfig.from_yaml("configs/data_to_kg_complete.example.yaml")
    from knowledge_graphs.capabilities.construction_pipeline.api import (
        draft_workflow_for_source_type,
    )

    graphs = [
        draft_workflow_for_source_type("csv", config)
        .run(load_sources(path, source_type="csv"))
        .property_graph
        for path in ("examples/data_to_kg/sample.csv", str(ROOT / "examples/data_to_kg/sample.csv"))
    ]
    entity_ids = [
        sorted(n.node_id for n in g.nodes if "Person" in n.labels or "Team" in n.labels)
        for g in graphs
    ]
    assert entity_ids[0] == entity_ids[1]
    assert len(entity_ids[0]) == 6


def test_neo4j_and_ladybug_store_and_read_back_the_same_graph(services, tmp_path) -> None:
    graph = synthetic_property_graph(node_count=40, edge_factor=2)

    neo4j = Neo4jIngestionAdapter(
        Neo4jIngestionConfig(
            uri=services.neo4j_uri, user=services.neo4j_user, password=services.neo4j_password
        )
    )
    neo4j_report = neo4j.write_property_graph(graph)
    with neo4j.connection.driver().session(database=services.neo4j_database) as session:
        stored = session.run(
            "MATCH (n) WHERE n.id IN $ids RETURN count(n)",
            ids=[node.node_id for node in graph.nodes],
        ).single()[0]
    neo4j.close()

    ladybug = LadybugIngestionAdapter(LadybugIngestionConfig(database_path=str(tmp_path / "graph")))
    ladybug_report = ladybug.write_property_graph(graph)
    edges = ladybug._connection_instance().execute("MATCH ()-[e]->() RETURN count(e)").get_next()[0]

    assert neo4j_report.node_count == ladybug_report.node_count == len(graph.nodes)
    assert stored == len(graph.nodes)
    assert edges == len(graph.edges)


def test_rdf_goes_into_neo4j_through_n10s_and_reads_back(services) -> None:
    prefix = "urn:kg-real-test:"
    triples = [
        RDFTriple(
            subject=f"{prefix}incident-1042",
            predicate=f"{prefix}affected",
            object=f"{prefix}recommendation-api",
            object_type="iri",
        ),
        RDFTriple(
            subject=f"{prefix}recommendation-api",
            predicate=f"{prefix}ownedBy",
            object=f"{prefix}platform-team",
            object_type="iri",
        ),
        RDFTriple(
            subject=f"{prefix}incident-1042",
            predicate=f"{prefix}title",
            object="Recommendations down",
        ),
    ]
    adapter = Neo4jIngestionAdapter(
        Neo4jIngestionConfig(
            uri=services.neo4j_uri,
            user=services.neo4j_user,
            password=services.neo4j_password,
            enable_neosemantics=True,
        )
    )
    try:
        report = adapter.write_rdf_graph(RDFGraph(triples=triples))
        with adapter.connection.driver().session(database=services.neo4j_database) as session:
            edges = session.run(
                "MATCH (s:Resource)-[r]->(o:Resource) WHERE s.uri STARTS WITH $prefix "
                "RETURN s.uri AS s, type(r) AS p, o.uri AS o",
                prefix=prefix,
            ).data()
            title = session.run(
                "MATCH (r:Resource {uri: $uri}) RETURN r[$predicate] AS title",
                uri=f"{prefix}incident-1042",
                predicate=f"{prefix}title",
            ).single()["title"]
            session.run(
                "MATCH (r:Resource) WHERE r.uri STARTS WITH $prefix DETACH DELETE r", prefix=prefix
            ).consume()
    finally:
        adapter.close()

    assert report.triple_count == report.metadata["triples_parsed"] == 3
    assert {(row["s"], row["p"], row["o"]) for row in edges} == {
        (triple.subject, triple.predicate, triple.object)
        for triple in triples
        if triple.object_type == "iri"
    }
    assert title == "Recommendations down"


def test_vector_search_ranks_by_meaning_not_shared_words() -> None:
    graph = PropertyGraph(
        nodes=[
            PropertyNode(
                node_id="n1", labels=["Doc"], properties={"name": "payment service outage"}
            ),
            PropertyNode(node_id="n2", labels=["Doc"], properties={"name": "team lunch menu"}),
            PropertyNode(
                node_id="n3", labels=["Doc"], properties={"name": "database failover runbook"}
            ),
        ]
    )
    backend = EmbeddingVectorWorkloadBackend()
    backend.prepare(graph)
    everything = GraphNodeSelector(labels=("Doc",))

    # no word in this query appears in the right answer
    hits = backend.query(
        graph,
        VectorSearchQuery(
            query_text="checkout is broken", candidates=everything, allowed=everything, k=1
        ),
    )

    assert hits.ranking == ["n1"]
    assert backend.backend_id.startswith(
        "in-process-exact-vector:sentence-transformers/all-MiniLM-L6-v2@"
    )


def _batch(*names: str) -> ConstructionBatch:
    text = " | ".join(names)
    source = SourceRecord.from_text(text, source_name="memory://real-resolution")
    entities = []
    for name in names:
        start = text.index(name)
        entities.append(
            EntityCandidate.build(
                entity_type="System",
                name=name,
                evidence=[span_evidence(source, start=start, end=start + len(name), text=name)],
                extractor_name="real-test",
                technique="fixture",
            )
        )
    return ConstructionBatch(source_records=[source], entities=entities)


@pytest.mark.parametrize(
    "resolver",
    [
        EmbeddingResolver(EmbeddingResolverConfig()),
        CrossEncoderResolver(CrossEncoderResolverConfig()),
    ],
    ids=["embedding", "cross_encoder"],
)
def test_neural_resolvers_merge_paraphrases_and_keep_different_things_apart(resolver) -> None:
    resolved = resolver.resolve(_batch("Recommendation API", "Recommender API", "Feature Store"))
    ids = {
        entity.name: entity.properties.get("canonical_entity_id") for entity in resolved.entities
    }

    assert ids["Recommendation API"] == ids["Recommender API"]
    assert ids["Feature Store"] != ids["Recommendation API"]


def test_kg_llm_asks_the_real_model(ollama_model, capsys) -> None:
    from knowledge_graphs.llm.__main__ import main

    code = main(
        [
            "ask",
            "--model",
            ollama_model,
            "entity_type",
            "text=Ada Lovelace wrote the first program.",
            "mention=Ada Lovelace",
            "entity_types=Person,Place",
        ]
    )

    assert code == 0
    assert json.loads(capsys.readouterr().out)["value"] == "Person"
