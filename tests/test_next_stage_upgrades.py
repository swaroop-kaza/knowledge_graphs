from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from knowledge_graphs.capabilities.document_ingestion.enterprise import LogLoader
from knowledge_graphs.capabilities.document_ingestion.payload_loaders import (
    EventPayloadLoader,
)
from knowledge_graphs.capabilities.graph_storage.ingestion import (
    LadybugIngestionAdapter,
    LadybugIngestionConfig,
    Neo4jIngestionAdapter,
    Neo4jIngestionConfig,
)
from knowledge_graphs.capabilities.graph_storage.synthetic_graph import synthetic_property_graph
from knowledge_graphs.capabilities.link_prediction.split import GraphTrainValidationSplitter
from knowledge_graphs.capabilities.structured_mapping.jsonld_mapper import JSONLDMapper
from knowledge_graphs.capabilities.structured_mapping.semi_structured import (
    EventGraphMapper,
    LogEventMapper,
)
from knowledge_graphs.capabilities.structured_mapping.standards import (
    CSVWColumnConfig,
    CSVWDialectConfig,
    CSVWDialectParser,
    CSVWMapper,
    CSVWMappingConfig,
    CSVWTableConfig,
    CSVWTableSchemaConfig,
    JoinConditionConfig,
    PredicateObjectMapConfig,
    R2RMLMapper,
    R2RMLMappingConfig,
    TermMapConfig,
    TriplesMapConfig,
)
from knowledge_graphs.capabilities.virtual_kg.obda import (
    OBDAPredicateMapping,
    OBDAVirtualGraphMapper,
)
from knowledge_graphs.core.errors import AdapterNotConfigured
from knowledge_graphs.domain.graph_objects import RDFGraph, RDFTriple
from knowledge_graphs.domain.models import (
    SourceRecord,
)


class FakeResult:
    """Answers like Neo4j with n10s installed: no graph config yet, and an import that succeeds."""

    def __init__(self, query: str) -> None:
        self.query = query

    def consume(self) -> None:
        return None

    def __iter__(self):
        return iter(())

    def single(self) -> dict[str, object] | None:
        if "n10s.rdf.import.inline" in self.query:
            return {
                "terminationStatus": "OK",
                "triplesLoaded": 1,
                "triplesParsed": 1,
                "extraInfo": "",
            }
        return None


class FakeTx:
    def __init__(self) -> None:
        self.runs: list[tuple[str, dict[str, object]]] = []

    def run(self, query: str, **params: object) -> FakeResult:
        self.runs.append((query, params))
        return FakeResult(query)


class FakeSession:
    def __init__(self, driver: FakeNeo4jDriver) -> None:
        self.driver = driver

    def __enter__(self) -> FakeSession:
        return self

    def __exit__(self, _exc_type: object, exc: object, _tb: object) -> None:
        return None

    def execute_write(self, callback: object, *args: object) -> object:
        tx = FakeTx()
        result = callback(tx, *args)  # type: ignore[misc]
        self.driver.runs.extend(tx.runs)
        return result


class FakeNeo4jDriver:
    def __init__(self) -> None:
        self.runs: list[tuple[str, dict[str, object]]] = []

    def session(self, **kwargs: object) -> FakeSession:
        _ = kwargs
        return FakeSession(self)


class NextStageUpgradeTests(unittest.TestCase):
    def test_jsonld_mapper_generates_rdf_facts_and_expansion_metadata(self) -> None:
        source = SourceRecord.from_json(
            {
                "@context": {"name": "http://schema.org/name"},
                "@id": "urn:svc:recommendation",
                "name": "Recommendation API",
            },
            source_name="memory://jsonld",
        ).model_copy(update={"source_type": "jsonld"})

        batch = JSONLDMapper().map_source(source)

        self.assertTrue(batch.facts)
        self.assertEqual(batch.metadata["standard"], "JSON-LD")
        self.assertIn("expanded", batch.metadata)

    def test_jsonld_mapper_fails_closed_without_mandatory_pyld(self) -> None:
        payload = {
            "@context": {"name": "http://schema.org/name"},
            "@id": "urn:svc:recommendation",
            "name": "Recommendation API",
        }

        with (
            patch.dict("sys.modules", {"pyld": None}),
            self.assertRaisesRegex(AdapterNotConfigured, "mandatory pyld"),
        ):
            JSONLDMapper().expand(payload)

    def test_r2rml_referencing_object_map_cross_source_join(self) -> None:
        people = SourceRecord.from_rows(
            [{"id": "1", "name": "Ada"}, {"id": "2", "name": "Grace", "manager_id": "1"}],
            source_type="sql",
            source_name="memory://db#people",
            metadata={"table": "people"},
        )
        managers = SourceRecord.from_rows(
            [{"id": "1", "name": "Ada"}],
            source_type="sql",
            source_name="memory://db#managers",
            metadata={"table": "managers"},
        )
        config = R2RMLMappingConfig(
            triples_maps=[
                TriplesMapConfig(
                    mapping_id="people_map",
                    logical_table="people",
                    subject_map=TermMapConfig(template="urn:person:{id}"),
                    predicate_object_maps=[
                        PredicateObjectMapConfig(
                            predicate_map=TermMapConfig(constant="urn:kg:reportsTo"),
                            parent_triples_map="manager_map",
                            join_conditions=[JoinConditionConfig(child="manager_id", parent="id")],
                        )
                    ],
                ),
                TriplesMapConfig(
                    mapping_id="manager_map",
                    logical_table="managers",
                    subject_map=TermMapConfig(template="urn:person:{id}"),
                ),
            ]
        )
        batch = R2RMLMapper(config).map_sources([people, managers])

        self.assertTrue(any(fact.properties.get("referencing_object_map") for fact in batch.facts))
        self.assertTrue(any(fact.object == "urn:person:1" for fact in batch.facts))

    def test_csvw_dialect_parser_and_validation(self) -> None:
        rows = CSVWDialectParser(
            CSVWDialectConfig(delimiter=";", commentPrefix="#", trim=True)
        ).parse_text("# comment\nid;name\n1; Ada \n2;Grace")
        table = CSVWTableConfig(
            url="people.csv",
            tableSchema=CSVWTableSchemaConfig(
                primaryKey="id",
                columns=[
                    CSVWColumnConfig(name="id", required=True),
                    CSVWColumnConfig(name="name", required=True),
                ],
            ),
        )
        source = SourceRecord.from_rows(rows, source_type="csv", source_name="people.csv")
        batch = CSVWMapper(CSVWMappingConfig(tables=[table])).map_source(source)

        self.assertEqual(rows[0]["name"], "Ada")
        self.assertTrue(batch.metadata["csvw_validation"]["valid"])

    def test_obda_rewrites_basic_triple_pattern(self) -> None:
        mapper = OBDAVirtualGraphMapper(
            [
                OBDAPredicateMapping(
                    predicate_iri="urn:kg:name",
                    table="people",
                    subject_template="urn:person:{id}",
                    object_column="name",
                )
            ]
        )
        plans = mapper.rewrite_select("SELECT ?s ?o WHERE { ?s <urn:kg:name> ?o . }")

        self.assertEqual(len(plans), 1)
        self.assertIn("FROM people", plans[0].sql)

    def test_obda_quotes_a_query_literal_so_it_cannot_change_the_sql(self) -> None:
        mapper = OBDAVirtualGraphMapper(
            [OBDAPredicateMapping(predicate_iri="urn:kg:name", table="people", subject_template="urn:person:{id}",
                                  object_column="name")]
        )
        connection = sqlite3.connect(":memory:")
        connection.execute("CREATE TABLE people (id TEXT, name TEXT)")
        connection.executemany("INSERT INTO people VALUES (?, ?)", [("1", "Ada"), ("2", "O'Brien")])

        def subjects(literal: str) -> list[str]:
            (plan,) = mapper.rewrite_select(f'SELECT ?s WHERE {{ ?s <urn:kg:name> "{literal}" . }}')
            return sorted(row[0] for row in connection.execute(plan.sql))

        self.assertEqual(subjects("x' OR '1'='1"), [])  # without quoting, this matched every row
        self.assertEqual(subjects("O'Brien"), ["urn:person:2"])

    def test_event_payload_loader_mapper_trace_span_and_log_templates(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            event_path = Path(tmpdir) / "events.json"
            event_path.write_text(
                json.dumps(
                    {
                        "events": [
                            {"event_id": "e1", "event_type": "request", "service": "Recommendation API", "trace_id": "t1", "span_id": "s1"},
                            {"event_id": "e2", "event_type": "db", "service": "Recommendation API", "trace_id": "t1", "span_id": "s2", "parent_span_id": "s1", "caused_by": "e1"},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            log_path = Path(tmpdir) / "events.log"
            log_path.write_text(
                "2026-07-09 10:00:00 ERROR app INCIDENT-1042 failed with status 503\n"
                "2026-07-09 10:01:00 ERROR app INCIDENT-1043 failed with status 500\n",
                encoding="utf-8",
            )
            event_source = EventPayloadLoader().load(event_path)[0]
            event_batch = EventGraphMapper().map_source(event_source)
            log_source = LogLoader().load(log_path)[0]
            log_batch = LogEventMapper().map_source(log_source)

        self.assertTrue(any(rel.relation_type == "PARENT_OF_SPAN" for rel in event_batch.relations))
        self.assertTrue(any(rel.relation_type == "CAUSED" for rel in event_batch.relations))
        self.assertEqual(log_source.records[0]["template"], log_source.records[1]["template"])
        self.assertTrue(any(entity.entity_type == "LogTemplate" for entity in log_batch.entities))

    def test_edge_split_holds_out_edges_and_samples_non_edges(self) -> None:
        graph = synthetic_property_graph(node_count=12, edge_factor=2)
        split = GraphTrainValidationSplitter().split(graph)

        existing = {(edge.source_id, edge.target_id) for edge in graph.edges}
        self.assertTrue(split.validation_edges)
        self.assertEqual(len(split.train_edges) + len(split.validation_edges), len(graph.edges))
        self.assertTrue(all(pair not in existing for pair in split.negative_validation_edges))

    def test_neosemantics_query_and_real_ladybug_bulk_import(self) -> None:
        rdf_graph = RDFGraph(
            triples=[RDFTriple(subject="urn:s", predicate="urn:p", object="value")]
        )
        driver = FakeNeo4jDriver()
        neo4j = Neo4jIngestionAdapter(
            Neo4jIngestionConfig(enable_neosemantics=True),
            driver=driver,
        )
        report = neo4j.write_rdf_graph(rdf_graph)
        graph = synthetic_property_graph(node_count=30, edge_factor=2)
        with tempfile.TemporaryDirectory() as tmpdir:
            # Ladybug is embedded, so this runs the real COPY path.
            ladybug = LadybugIngestionAdapter(
                LadybugIngestionConfig(database_path=str(Path(tmpdir) / "db"))
            )
            bulk_report = ladybug.bulk_import_property_graph(graph, Path(tmpdir) / "csv")
            connection = ladybug._connection_instance()
            nodes = connection.execute("MATCH (n:KGNode) RETURN count(n)").get_next()[0]
            edges = connection.execute("MATCH ()-[e:KGEdge]->() RETURN count(e)").get_next()[0]

        self.assertEqual(report.graph_model, "rdf_graph")
        self.assertEqual(report.triple_count, 1)
        self.assertTrue(report.metadata["graph_config_created"])
        procedures = [query.split("(")[0] for query, _ in driver.runs]
        self.assertEqual(
            procedures,
            [
                "CREATE CONSTRAINT n10s_unique_uri IF NOT EXISTS FOR ",
                "CALL n10s.graphconfig.show",
                "CALL n10s.graphconfig.init",
                "CALL n10s.rdf.import.inline",
            ],
        )
        self.assertTrue(bulk_report.metadata["bulk_import"])
        self.assertEqual((nodes, edges), (len(graph.nodes), len(graph.edges)))


if __name__ == "__main__":
    unittest.main()
