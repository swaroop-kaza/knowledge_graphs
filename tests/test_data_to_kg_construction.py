from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from knowledge_graphs.capabilities.construction_pipeline.config import DataToKGConfig
from knowledge_graphs.capabilities.document_ingestion.csv_loader import CsvLoader
from knowledge_graphs.capabilities.document_ingestion.text_loader import TextLoader
from knowledge_graphs.capabilities.entity_extraction.regex import RegexEntityExtractor
from knowledge_graphs.capabilities.entity_resolution.exact import ExactKeyEntityResolver
from knowledge_graphs.capabilities.entity_resolution.matchers import (
    AliasTableResolver,
    NormalizedStringResolver,
    RapidFuzzResolver,
    RapidFuzzResolverConfig,
)
from knowledge_graphs.capabilities.evaluation_metrics.validation_metrics import (
    ValidationMetrics,
)
from knowledge_graphs.capabilities.graph_data_model.property_graph import (
    PropertyGraphBuilder,
)
from knowledge_graphs.capabilities.graph_data_model.rdf_graph import RDFGraphBuilder
from knowledge_graphs.capabilities.graph_storage.exporters import Neo4jExporter, RDFExporter
from knowledge_graphs.capabilities.llm_kg_construction.graph_extraction import (
    LLMGraphExtractor,
)
from knowledge_graphs.capabilities.ontology_learning.schema_proposal import (
    SchemaProposalWorkflow,
)
from knowledge_graphs.capabilities.provenance_versioning.evidence_graph import (
    EvidenceGraphBuilder,
)
from knowledge_graphs.capabilities.relation_extraction.hybrid_gliner import (
    HybridGlinerPipelineConfig,
    extract_entities_with_llm_labels_and_gliner,
)
from knowledge_graphs.capabilities.structured_mapping.direct_table_mapper import (
    DirectTableMapper,
    DirectTableMappingConfig,
    ForeignKeyMappingConfig,
)
from knowledge_graphs.capabilities.structured_mapping.semi_structured import (
    JsonArrayEdgeMapping,
    JsonPathMapper,
    JsonPathMappingConfig,
    JsonPropertyMapping,
)
from knowledge_graphs.capabilities.structured_mapping.standards import (
    CSVWMapper,
    PredicateObjectMapConfig,
    R2RMLMapper,
    RMLMapper,
    RMLMappingConfig,
    TermMapConfig,
    TriplesMapConfig,
)
from knowledge_graphs.capabilities.validation_constraints.shacl import ShaclValidator
from knowledge_graphs.capabilities.validation_constraints.validation import (
    EvidenceRequiredValidator,
    SchemaRegistryValidator,
)
from knowledge_graphs.cli.construct import main as construct_main
from knowledge_graphs.domain.models import (
    ConstructionBatch,
    EntityCandidate,
    EvidenceRef,
    SourceRecord,
    stable_id,
)
from knowledge_graphs.domain.schema import SchemaRegistry
from knowledge_graphs.domain.validation import ValidationReport
from knowledge_graphs.llm.testing import (
    field_value,
    question,
    scripted_llm,
    sequence_reply,
    task_of,
)


class FakeGlinerModel:
    def predict_entities(
        self,
        text: str,
        labels: list[str],
        *,
        threshold: float = 0.5,
        flat_ner: bool = True,
    ) -> list[dict[str, object]]:
        _ = threshold, flat_ner
        entities: list[dict[str, object]] = []
        spans = {
            "Incident": "INCIDENT-1042",
            "System": "Recommendation API",
            "Organization": "Platform Team",
            "Date": "2026-07-09",
        }
        for label, value in spans.items():
            if label not in labels:
                continue
            start = text.find(value)
            if start >= 0:
                entities.append(
                    {
                        "text": value,
                        "label": label,
                        "start": start,
                        "end": start + len(value),
                        "score": 0.91,
                    }
                )
        return entities


class DataToKGConstructionTests(unittest.TestCase):
    def test_source_and_evidence_ids_are_deterministic(self) -> None:
        left = SourceRecord.from_text("Ada works at Acme.", source_name="memory://demo")
        right = SourceRecord.from_text("Ada works at Acme.", source_name="memory://demo")

        self.assertEqual(left.source_id, right.source_id)
        self.assertEqual(
            EvidenceRef.build(left, location={"kind": "span", "start": 0}, text="Ada").evidence_id,
            EvidenceRef.build(right, location={"kind": "span", "start": 0}, text="Ada").evidence_id,
        )
        self.assertEqual(stable_id("x", "A", 1), stable_id("x", "A", 1))

    def test_csv_direct_mapping_builds_entities_relations_and_evidence(self) -> None:
        source = CsvLoader().load("examples/data_to_kg/sample.csv")[0]
        mapper = DirectTableMapper(
            DirectTableMappingConfig(
                table_name="people",
                node_type="Person",
                id_columns=["id"],
                name_column="name",
                foreign_keys=[
                    ForeignKeyMappingConfig(
                        source_column="manager_id",
                        target_column="id",
                        relationship_type="REPORTS_TO",
                    )
                ],
            )
        )
        batch = mapper.map_source(source)

        self.assertEqual(len(batch.entities), 3)
        self.assertEqual(len(batch.relations), 2)
        self.assertTrue(all(entity.evidence for entity in batch.entities))
        self.assertIn("profile", batch.metadata)

    def test_schema_proposal_workflow_generates_schema_shapes_and_registry_validation(self) -> None:
        source = CsvLoader().load("examples/data_to_kg/sample.csv")[0]
        workflow = SchemaProposalWorkflow()
        proposal = workflow.propose([source], schema_id="sample_people")
        schema = proposal.graph_schema

        person = next(node for node in schema.node_types if node.name == "Person")
        reports_to = next(
            relationship
            for relationship in schema.relationship_types
            if relationship.name == "REPORTS_TO"
        )

        self.assertEqual(schema.status, "proposed")
        self.assertEqual(person.primary_keys, ["id"])
        self.assertEqual(person.source_table, "sample")
        self.assertEqual(reports_to.source_types, ["Person"])
        self.assertEqual(reports_to.target_types, ["Person"])
        self.assertIn("kg:PersonShape a sh:NodeShape", proposal.shacl_turtle)
        self.assertIn("kg:REPORTS_TO a owl:ObjectProperty", proposal.owl_turtle or "")

        approved = workflow.approve(schema)
        promoted = workflow.promote(approved)
        rejected = workflow.reject(schema)

        self.assertEqual(approved.status, "approved")
        self.assertEqual(promoted.status, "promoted")
        self.assertEqual(rejected.status, "rejected")

        batch = DirectTableMapper(
            DirectTableMappingConfig(
                table_name="people",
                node_type="Person",
                id_columns=["id"],
                name_column="name",
                foreign_keys=[
                    ForeignKeyMappingConfig(
                        source_column="manager_id",
                        target_column="id",
                        relationship_type="REPORTS_TO",
                    )
                ],
            )
        ).map_source(source)
        validation = SchemaRegistryValidator(SchemaRegistry(promoted)).validate(batch)

        self.assertTrue(validation.valid)
        self.assertEqual(validation.findings, [])

    def test_schema_proposal_workflow_reports_schema_diffs_across_runs(self) -> None:
        workflow = SchemaProposalWorkflow()
        first_source = CsvLoader().load("examples/data_to_kg/sample.csv")[0]
        first = workflow.propose([first_source], schema_id="sample_people").graph_schema
        second_source = SourceRecord.from_rows(
            [
                {
                    "id": "1",
                    "name": "Ada Lovelace",
                    "email": "ada@example.com",
                    "manager_id": "",
                    "team": "Research",
                    "location": "London",
                }
            ],
            source_type="csv",
            source_name="people.csv",
        )
        second = workflow.propose(
            [second_source],
            schema_id="sample_people",
            previous_schema=first,
        )

        self.assertIsNotNone(second.diff_report)
        self.assertTrue(second.diff_report and second.diff_report.has_changes)
        self.assertIn("Person", second.diff_report.changed_node_types if second.diff_report else [])

    def test_jsonpath_mapping_preserves_source_paths_and_array_edges(self) -> None:
        source = SourceRecord.from_json(
            {
                "service": {
                    "id": "svc-rec-api",
                    "name": "Recommendation API",
                },
                "errors": [
                    {"code": "E1042", "message": "Timeout"},
                    {"code": "E1043", "message": "Retry limit exceeded"},
                ],
            },
            source_name="memory://jsonpath",
        )
        mapper = JsonPathMapper(
            JsonPathMappingConfig(
                node_type="ServicePayload",
                name_path="$.service.name",
                property_paths=[
                    JsonPropertyMapping(property_name="service_name", path="$.service.name"),
                    JsonPropertyMapping(property_name="first_error_code", path="$.errors[0].code"),
                    JsonPropertyMapping(property_name="missing_required", path="$.service.owner", required=True),
                ],
                array_edges=[
                    JsonArrayEdgeMapping(
                        path="$.errors[*]",
                        relationship_type="HAS_ERROR",
                        target_node_type="Error",
                        target_name_path="$.code",
                    )
                ],
            )
        )
        batch = mapper.map_source(source)

        root = next(entity for entity in batch.entities if entity.entity_type == "ServicePayload")
        errors = [entity for entity in batch.entities if entity.entity_type == "Error"]

        self.assertEqual(root.name, "Recommendation API")
        self.assertEqual(root.properties["service_name"], "Recommendation API")
        self.assertEqual(root.properties["first_error_code"], "E1042")
        self.assertEqual(root.properties["_json_property_paths"]["service_name"], "$.service.name")
        self.assertEqual(root.properties["_json_property_paths"]["first_error_code"], "$.errors[0].code")
        self.assertNotIn("missing_required", root.properties)
        self.assertEqual(batch.metadata["missing_paths"], ["$.service.owner"])
        self.assertEqual(len(errors), 2)
        self.assertEqual(
            {entity.properties["_json_path"] for entity in errors},
            {"$.errors[0]", "$.errors[1]"},
        )
        self.assertEqual(
            {relation.properties["source_path"] for relation in batch.relations},
            {"$.errors[0]", "$.errors[1]"},
        )

        report = EvidenceRequiredValidator().validate(batch)
        property_graph = PropertyGraphBuilder().build(batch, validation_report=report)
        root_node = next(
            node
            for node in property_graph.nodes
            if node.properties.get("candidate_id") == root.candidate_id
        )
        first_error_edge = next(
            edge
            for edge in property_graph.edges
            if edge.properties.get("source_path") == "$.errors[0]"
        )

        self.assertIn("$.service.name", root_node.properties["source_paths"])
        self.assertIn("$.errors[0].code", root_node.properties["source_paths"])
        self.assertIn("$.errors[0]", first_error_edge.properties["source_paths"])

    def test_jsonpath_mapping_keeps_repeated_array_objects_distinct(self) -> None:
        source = SourceRecord.from_json(
            {
                "service": {"name": "Recommendation API"},
                "errors": [
                    {"code": "E1042"},
                    {"code": "E1042"},
                ],
            },
            source_name="memory://jsonpath-repeated",
        )
        batch = JsonPathMapper().map_source(source)
        error_entities = [entity for entity in batch.entities if entity.entity_type == "Error"]

        self.assertEqual(len(error_entities), 2)
        self.assertEqual(len({entity.candidate_id for entity in error_entities}), 2)
        self.assertEqual(
            {entity.properties["_json_path"] for entity in error_entities},
            {"$.errors[0]", "$.errors[1]"},
        )

    def test_r2rml_mapping_turtle_generates_evidence_backed_rdf_facts(self) -> None:
        source = SourceRecord.from_rows(
            [
                {"id": "1", "name": "Ada Lovelace", "manager_id": ""},
                {"id": "2", "name": "Grace Hopper", "manager_id": "1"},
            ],
            source_type="sql",
            source_name="sqlite://memory#people",
            metadata={"table": "people"},
        )
        mapping = """
            @prefix rr: <http://www.w3.org/ns/r2rml#> .
            @prefix ex: <http://example.com/> .

            <#PersonMap>
                rr:logicalTable [ rr:tableName "people" ];
                rr:subjectMap [
                    rr:template "http://example.com/person/{id}";
                    rr:class ex:Person
                ];
                rr:predicateObjectMap [
                    rr:predicate ex:name;
                    rr:objectMap [ rr:column "name" ]
                ];
                rr:predicateObjectMap [
                    rr:predicate ex:manager;
                    rr:objectMap [
                        rr:template "http://example.com/person/{manager_id}";
                        rr:termType rr:IRI
                    ]
                ] .
        """

        batch = R2RMLMapper.from_turtle(mapping).map_source(source)
        report = EvidenceRequiredValidator().validate(batch)
        rdf_graph = RDFGraphBuilder().build(batch, validation_report=report)
        triples = {(item.subject, item.predicate, item.object, item.object_type) for item in rdf_graph.triples}

        self.assertEqual(len(batch.entities), 2)
        self.assertTrue(all(fact.evidence for fact in batch.facts))
        self.assertIn(
            (
                "http://example.com/person/1",
                "http://www.w3.org/1999/02/22-rdf-syntax-ns#type",
                "http://example.com/Person",
                "iri",
            ),
            triples,
        )
        self.assertIn(
            ("http://example.com/person/2", "http://example.com/manager", "http://example.com/person/1", "iri"),
            triples,
        )
        self.assertIn(
            ("http://example.com/person/1", "http://example.com/name", "Ada Lovelace", "literal"),
            triples,
        )

    def test_rml_mapping_supports_csv_json_and_xml_logical_sources(self) -> None:
        csv_source = SourceRecord.from_rows(
            [{"id": "1", "name": "Ada Lovelace"}],
            source_type="csv",
            source_name="people.csv",
        )
        csv_mapping = """
            @prefix rr: <http://www.w3.org/ns/r2rml#> .
            @prefix rml: <http://semweb.mmlab.be/ns/rml#> .
            @prefix ql: <http://semweb.mmlab.be/ns/ql#> .
            @prefix ex: <http://example.com/> .

            <#PeopleCsv>
                rml:logicalSource [
                    rml:source "people.csv";
                    rml:referenceFormulation ql:CSV
                ];
                rr:subjectMap [
                    rr:template "http://example.com/person/{id}";
                    rr:class ex:Person
                ];
                rr:predicateObjectMap [
                    rr:predicate ex:name;
                    rr:objectMap [ rml:reference "name" ]
                ] .
        """
        csv_batch = RMLMapper.from_turtle(csv_mapping).map_source(csv_source)

        json_source = SourceRecord.from_json(
            {"services": [{"id": "svc-rec", "name": "Recommendation API"}]},
            source_name="services.json",
        )
        json_mapping = """
            @prefix rr: <http://www.w3.org/ns/r2rml#> .
            @prefix rml: <http://semweb.mmlab.be/ns/rml#> .
            @prefix ql: <http://semweb.mmlab.be/ns/ql#> .
            @prefix ex: <http://example.com/> .

            <#ServicesJson>
                rml:logicalSource [
                    rml:source "services.json";
                    rml:iterator "$.services[*]";
                    rml:referenceFormulation ql:JSONPath
                ];
                rr:subjectMap [
                    rr:template "http://example.com/service/{id}";
                    rr:class ex:Service
                ];
                rr:predicateObjectMap [
                    rr:predicate ex:name;
                    rr:objectMap [ rml:reference "name" ]
                ] .
        """
        json_batch = RMLMapper.from_turtle(json_mapping).map_source(json_source)

        xml_source = SourceRecord.from_rows(
            [{"id": "svc-rec", "name": "Recommendation API"}],
            source_type="xml",
            source_name="services.xml",
            metadata={"row_paths": ["/services/service[1]"]},
        )
        xml_mapper = RMLMapper(
            RMLMappingConfig(
                triples_maps=[
                    TriplesMapConfig(
                        mapping_id="ServicesXml",
                        logical_source="services.xml",
                        iterator="/services/service",
                        reference_formulation="xpath",
                        subject_map=TermMapConfig(template="http://example.com/service/{id}"),
                        class_iris=["http://example.com/Service"],
                        predicate_object_maps=[
                            PredicateObjectMapConfig(
                                predicate_map=TermMapConfig(constant="http://example.com/name", term_type="iri"),
                                object_map=TermMapConfig(reference="name", term_type="literal"),
                            )
                        ],
                    )
                ]
            )
        )
        xml_batch = xml_mapper.map_source(xml_source)

        self.assertEqual(csv_batch.facts[1].properties["rdf_object"], "Ada Lovelace")
        self.assertEqual(json_batch.entities[0].properties["rdf_subject_iri"], "http://example.com/service/svc-rec")
        self.assertEqual(xml_batch.facts[1].evidence[0].location["kind"], "cell")

    def test_csvw_mapping_uses_primary_keys_columns_and_foreign_keys(self) -> None:
        source = SourceRecord.from_rows(
            [
                {"id": "1", "name": "Ada Lovelace", "manager_id": ""},
                {"id": "2", "name": "Grace Hopper", "manager_id": "1"},
            ],
            source_type="csv",
            source_name="people.csv",
        )
        metadata = {
            "tables": [
                {
                    "url": "people.csv",
                    "aboutUrl": "http://example.com/person/{id}",
                    "tableSchema": {
                        "columns": [
                            {"name": "id", "datatype": "integer", "suppressOutput": True},
                            {"name": "name", "datatype": "string", "propertyUrl": "http://schema.org/name"},
                            {"name": "manager_id", "suppressOutput": True},
                        ],
                        "primaryKey": "id",
                        "foreignKeys": [
                            {
                                "columnReference": "manager_id",
                                "reference": {
                                    "resource": "people.csv",
                                    "columnReference": "id",
                                },
                            }
                        ],
                    },
                }
            ]
        }

        batch = CSVWMapper(metadata, base_iri="http://example.com/csvw/").map_source(source)
        report = EvidenceRequiredValidator().validate(batch)
        rdf_graph = RDFGraphBuilder().build(batch, validation_report=report)
        triples = {(item.subject, item.predicate, item.object, item.object_type) for item in rdf_graph.triples}

        self.assertEqual(len(batch.entities), 2)
        self.assertEqual(len(batch.relations), 1)
        self.assertIn(
            ("http://example.com/person/1", "http://schema.org/name", "Ada Lovelace", "literal"),
            triples,
        )
        self.assertIn(
            (
                "http://example.com/person/2",
                "http://example.com/csvw/foreignKey/manager_id",
                "http://example.com/person/1",
                "iri",
            ),
            triples,
        )
        self.assertEqual(batch.metadata["primary_keys"], ["id"])

    def test_text_regex_extractor_preserves_span_evidence(self) -> None:
        source = TextLoader().load("examples/data_to_kg/sample.txt")[0]
        batch = RegexEntityExtractor().extract(source)
        labels = {entity.entity_type for entity in batch.entities}

        self.assertIn("EmailAddress", labels)
        self.assertIn("URL", labels)
        self.assertIn("Date", labels)
        self.assertTrue(all(entity.evidence[0].location["kind"] == "span" for entity in batch.entities))

    def test_validation_rejects_candidates_without_evidence(self) -> None:
        entity = EntityCandidate(
            candidate_id="entity_without_evidence",
            entity_type="Person",
            name="Ada",
            extractor_name="unit_test",
            technique="manual",
        )
        report = EvidenceRequiredValidator().validate(ConstructionBatch(entities=[entity]))

        self.assertFalse(report.valid)
        self.assertIn("entity_without_evidence", report.invalid_ids)

    def test_validation_metrics_reports_unsupported_extraction_rate(self) -> None:
        source = SourceRecord.from_text("INCIDENT-1042 affected Recommendation API.")
        supported = EntityCandidate.build(
            entity_type="Identifier",
            name="INCIDENT-1042",
            evidence=[
                EvidenceRef.build(
                    source,
                    location={"kind": "span", "start": 0, "end": 13},
                    text="INCIDENT-1042",
                )
            ],
            extractor_name="regex",
            technique="regex",
        )
        unsupported = EntityCandidate.build(
            entity_type="System",
            name="Recommendation API",
            evidence=[],
            extractor_name="llm",
            technique="ollama",
        )
        batch = ConstructionBatch(entities=[supported, unsupported])

        metrics = ValidationMetrics().evaluate(batch, ValidationReport())

        self.assertEqual(metrics["unsupported_extraction_rate"], 0.5)
        self.assertEqual(metrics["hallucination_risk_proxy"], 0.5)

    def test_entity_resolution_handles_normalized_alias_and_noisy_duplicates_with_audit(self) -> None:
        text = "Recommendation API recommendation api Rec API Recomendation API Feature Store"
        source = SourceRecord.from_text(text, source_name="memory://entity-resolution")

        def entity(name: str) -> EntityCandidate:
            start = text.find(name)
            return EntityCandidate.build(
                entity_type="System",
                name=name,
                evidence=[
                    EvidenceRef.build(
                        source,
                        location={"kind": "span", "start": start, "end": start + len(name)},
                        text=name,
                    )
                ],
                extractor_name="unit_test",
                technique="manual",
            )

        batch = ConstructionBatch(
            source_records=[source],
            entities=[
                entity("Recommendation API"),
                entity("recommendation api"),
                entity("Rec API"),
                entity("Recomendation API"),
                entity("Feature Store"),
            ],
        )
        resolved = NormalizedStringResolver().resolve(batch)
        resolved = RapidFuzzResolver(RapidFuzzResolverConfig(threshold=88, review_threshold=99)).resolve(resolved)
        resolved = AliasTableResolver(
            aliases={"Recommendation API": ["Rec API", "RecommendationAPI"]}
        ).resolve(resolved)

        by_name = {item.name: item for item in resolved.entities}
        recommendation_ids = {
            by_name[name].properties["canonical_entity_id"]
            for name in [
                "Recommendation API",
                "recommendation api",
                "Rec API",
                "Recomendation API",
            ]
        }

        self.assertEqual(len(recommendation_ids), 1)
        self.assertNotEqual(
            by_name["Feature Store"].properties["canonical_entity_id"],
            next(iter(recommendation_ids)),
        )
        noisy = by_name["Recomendation API"]
        self.assertEqual(noisy.properties["canonical_name"], "Recommendation API")
        self.assertTrue(noisy.properties["review_required"])
        self.assertGreater(noisy.properties["resolution_confidence"], 0.9)
        self.assertIn("merged_from", noisy.properties)

        audit = resolved.metadata["entity_resolution_audit"]
        recommendation_audits = [
            row
            for row in audit
            if row["canonical_entity_id"] == next(iter(recommendation_ids))
        ]
        self.assertTrue(recommendation_audits)
        self.assertTrue(any(row["review_required"] for row in recommendation_audits))
        self.assertTrue(
            any(
                {"Recommendation API", "recommendation api", "Rec API", "Recomendation API"}
                <= set(row["merged_names"])
                for row in recommendation_audits
            )
        )

    def test_property_rdf_and_evidence_graphs_include_provenance(self) -> None:
        source = CsvLoader().load("examples/data_to_kg/sample.csv")[0]
        batch = DirectTableMapper(
            DirectTableMappingConfig(node_type="Person", id_columns=["id"], name_column="name")
        ).map_source(source)
        batch = ExactKeyEntityResolver().resolve(batch)
        report = EvidenceRequiredValidator().validate(batch)
        property_graph = PropertyGraphBuilder().build(batch, validation_report=report)
        rdf_graph = RDFGraphBuilder().build(batch, validation_report=report)
        evidence_graph = EvidenceGraphBuilder().build(batch)

        self.assertTrue(property_graph.nodes)
        self.assertTrue(rdf_graph.triples)
        self.assertTrue(evidence_graph.edges)
        first_entity_node = next(node for node in property_graph.nodes if "Entity" in node.labels)
        self.assertIn("evidence_ids", first_entity_node.properties)
        self.assertTrue(RDFExporter().export_rdf_graph(rdf_graph)["turtle"])
        self.assertTrue(Neo4jExporter().export_property_graph(property_graph)[0].startswith("MERGE"))

    def test_rdf_output_validates_against_generated_shacl_shapes(self) -> None:
        source = CsvLoader().load("examples/data_to_kg/sample.csv")[0]
        schema_proposal = SchemaProposalWorkflow().propose([source], schema_id="sample_people")
        batch = DirectTableMapper(
            DirectTableMappingConfig(
                table_name="people",
                node_type="Person",
                id_columns=["id"],
                name_column="name",
                foreign_keys=[
                    ForeignKeyMappingConfig(
                        source_column="manager_id",
                        target_column="id",
                        relationship_type="REPORTS_TO",
                    )
                ],
            )
        ).map_source(source)
        batch = ExactKeyEntityResolver().resolve(batch)
        validation_report = EvidenceRequiredValidator().validate(batch)
        property_graph = PropertyGraphBuilder().build(batch, validation_report=validation_report)
        rdf_graph = RDFGraphBuilder().build(batch, validation_report=validation_report)
        shacl_result = ShaclValidator().validate_rdf_graph(
            rdf_graph,
            graph_schema=schema_proposal.graph_schema,
        )
        rdf_payload = RDFExporter().export_rdf_graph(rdf_graph)

        self.assertTrue(shacl_result.conforms, shacl_result.results_text)
        self.assertIn("kg:PersonShape", shacl_result.shacl_turtle)
        self.assertIn("urn:kg:graph:evidence", rdf_payload["nquads"])
        self.assertIn("urn:kg:graph:data", rdf_payload["nquads"])
        self.assertGreaterEqual(
            len(
                {
                    triple.subject
                    for triple in rdf_graph.triples
                    if triple.predicate.endswith("rdf-syntax-ns#type")
                    and triple.object.endswith("Person")
                }
            ),
            len([node for node in property_graph.nodes if "Person" in node.labels]),
        )

    def test_llm_graph_extractor_builds_graph_from_single_answers(self) -> None:
        entity_types = {"Ada": "Person", "Acme": "Organization"}

        def reply(messages: object) -> str:
            task = task_of(messages)  # type: ignore[arg-type]
            asked = question(messages)  # type: ignore[arg-type]
            if task == "next_entity":
                return next((name for name in entity_types if f"- {name}" not in asked), "NONE")
            if task == "entity_type":
                return entity_types[field_value(messages, "Mention")]  # type: ignore[arg-type]
            return "Ada WORKS_AT Acme" if "- Ada WORKS_AT Acme" in asked else "NONE"

        source = SourceRecord.from_text("Ada works at Acme.", source_name="memory://llm-graph")
        batch = LLMGraphExtractor(
            scripted_llm(reply),
            allowed_node_types=["Person", "Organization"],
            allowed_relationship_types=["WORKS_AT"],
        ).extract(source)

        self.assertEqual({(e.name, e.entity_type) for e in batch.entities}, {("Ada", "Person"), ("Acme", "Organization")})
        self.assertEqual(
            [(r.properties["source_name"], r.relation_type, r.properties["target_name"]) for r in batch.relations],
            [("Ada", "WORKS_AT", "Acme")],
        )
        self.assertEqual(batch.relations[0].evidence[0].text, "Ada works at Acme")
        self.assertEqual(batch.metadata["discovery_stop"], "none")

    def test_llm_graph_extractor_can_take_mentions_from_any_entity_extractor(self) -> None:
        def reply(messages: object) -> str:
            task = task_of(messages)  # type: ignore[arg-type]
            self.assertNotEqual(task, "next_entity", "mentions come from the extractor")
            if task == "entity_type":
                return "Incident" if field_value(messages, "Mention").startswith("INCIDENT") else "NONE"  # type: ignore[arg-type]
            return "NONE"

        source = SourceRecord.from_text("INCIDENT-1042 affected Recommendation API.", source_name="memory://llm-graph")
        batch = LLMGraphExtractor(
            scripted_llm(reply),
            allowed_node_types=["Incident", "System"],
            mention_extractor=RegexEntityExtractor(),
        ).extract(source)
        self.assertEqual([(e.name, e.entity_type) for e in batch.entities], [("INCIDENT-1042", "Incident")])
        self.assertEqual(batch.metadata["discovery_stop"], "mention_extractor")

    def test_llm_answer_outside_the_allowed_labels_is_retried_then_used(self) -> None:
        llm = scripted_llm(sequence_reply(["The answer is a person, I think", "Person"]))
        answer = llm.ask("entity_type", text="Ada works at Acme.", mention="Ada", entity_types=["Person", "Organization"])
        self.assertEqual((answer.value, answer.attempts), ("Person", 2))

    def test_llm_label_proposal_plus_gliner_extracts_evidence_spans(self) -> None:
        text = (
            "INCIDENT-1042 affected Recommendation API on 2026-07-09. "
            "Platform Team escalated the issue."
        )
        graph_entities = {"INCIDENT-1042": "Incident", "Recommendation API": "System"}

        def reply(messages: object) -> str:
            task = task_of(messages)  # type: ignore[arg-type]
            asked = question(messages)  # type: ignore[arg-type]
            if task == "entity_label":
                for label in ["Incident", "System", "Organization", "Date", "Thing"]:
                    if f"- {label}" not in asked:
                        return label
                return "NONE"
            if task == "next_entity":
                return next((name for name in graph_entities if f"- {name}" not in asked), "NONE")
            if task == "entity_type":
                return graph_entities.get(field_value(messages, "Mention"), "NONE")  # type: ignore[arg-type]
            return "NONE"

        llm = scripted_llm(reply)
        config = HybridGlinerPipelineConfig.from_yaml("configs/llm_gliner_label_proposal.example.yaml").model_copy(
            update={"compare_llm_graph": True}
        )
        result = extract_entities_with_llm_labels_and_gliner(
            text,
            config=config,
            llm=llm,
            gliner_model=FakeGlinerModel(),
        )

        self.assertEqual(
            result.reviewed_labels,
            ["Incident", "System", "Organization", "Date"],
        )
        self.assertNotIn("Thing", result.reviewed_labels)
        self.assertEqual(len(result.gliner_batch.entities), 4)
        self.assertTrue(all(entity.evidence for entity in result.gliner_batch.entities))
        self.assertEqual(
            {
                entity.name: (
                    entity.evidence[0].location["start"],
                    entity.evidence[0].location["end"],
                )
                for entity in result.gliner_batch.entities
            },
            {
                "INCIDENT-1042": (0, 13),
                "Recommendation API": (23, 41),
                "2026-07-09": (45, 55),
                "Platform Team": (57, 70),
            },
        )
        comparison_names = {row.technique for row in result.comparisons}
        self.assertLessEqual(
            {
                "llm_labels_plus_gliner",
                "regex_entity_extractor",
                "gazetteer_entity_extractor",
                "llm_graph_extractor",
            },
            comparison_names,
        )

    def test_config_loads_complete_example(self) -> None:
        config = DataToKGConfig.from_yaml("configs/data_to_kg_complete.example.yaml")

        self.assertEqual(config.llm.provider, "ollama")
        self.assertEqual(config.extraction.runtime_profile, "model_backed")

    def test_cli_constructs_without_a_suite_and_always_writes_a_graph(self) -> None:
        # A missing evaluation suite no longer ends the conversion: the CLI
        # always writes the graph and its metrics.
        with tempfile.TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "graph.json"
            exit_code = construct_main(
                [
                    "--input",
                    "examples/data_to_kg/sample.txt",
                    "--source-type",
                    "text",
                    "--output",
                    str(output),
                ]
            )
            self.assertEqual(exit_code, 0)
            self.assertTrue(output.exists())


if __name__ == "__main__":
    unittest.main()
