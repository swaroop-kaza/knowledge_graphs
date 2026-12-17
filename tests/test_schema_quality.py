"""Schema and instance quality metrics and benchmark gate wiring."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from knowledge_graphs.capabilities.construction_pipeline.workflow import (
    DraftConstructionWorkflow,
)
from knowledge_graphs.capabilities.evaluation_metrics.schema_quality import (
    SchemaQualityEvaluator,
    SchemaQualityGate,
    SchemaQualityGateSettings,
    SchemaQualityReport,
)
from knowledge_graphs.capabilities.ontology_schema.structured_ontology import (
    propose_structured_ontology,
)
from knowledge_graphs.capabilities.structured_mapping.plan_resolution import (
    resolve_modeling_plan,
)
from knowledge_graphs.capabilities.structured_mapping.semantic_profiler import (
    SemanticColumnProfiler,
)
from knowledge_graphs.capabilities.structured_mapping.semantic_table_mapper import (
    SemanticTableMapper,
)
from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode
from knowledge_graphs.domain.modeling import (
    Cardinality,
    OntologyClass,
    OntologyPredicate,
    OntologySchema,
)
from knowledge_graphs.domain.models import SourceRecord

_FIXTURE = Path(__file__).parent / "fixtures" / "gold_standards" / "column_roles.json"


def _employees() -> list[dict]:
    tables = json.loads(_FIXTURE.read_text(encoding="utf-8"))["tables"]
    return next(t for t in tables if t["table_name"] == "employees")["records"]


def _semantic_graph_policy_ontology():
    records = _employees()
    source = SourceRecord.from_rows(records, source_type="csv", source_name="employees.csv")
    modeling_plan = SemanticColumnProfiler().profile(records, table_name="employees", record_type="Employee")
    policy = modeling_plan.to_modeling_policy()
    resolved = resolve_modeling_plan(modeling_plan, source_name="employees.csv")
    ontology = propose_structured_ontology(policy).ontology
    graph = DraftConstructionWorkflow(mappers=[SemanticTableMapper(resolved)]).run(
        [source]
    ).property_graph
    return graph, policy, records, ontology


class SchemaQualityAcceptanceTests(unittest.TestCase):
    def test_stage2_semantic_graph_is_conciseness_perfect_and_passes(self) -> None:
        graph, policy, records, ontology = _semantic_graph_policy_ontology()
        report = SchemaQualityEvaluator().evaluate(
            graph,
            policy=policy,
            source_records=records,
            ontology=ontology,
            shacl_executed=True,
            shacl_violation_count=0,
        )
        self.assertEqual(report.categorical_duplication_rate, 0.0)
        self.assertEqual(report.literal_that_should_be_node_rate, 0.0)
        self.assertEqual(report.duplicate_node_rate, 0.0)
        self.assertEqual(report.orphan_rate, 0.0)
        self.assertEqual(report.consistency_violation_count, 0)
        self.assertTrue(report.passed)
        self.assertTrue(all(gate.passed for gate in report.gates))

    def test_literal_categorical_graph_fails_the_categorical_gate(self) -> None:
        _, policy, records, _ = _semantic_graph_policy_ontology()
        # department stored as a repeated literal (direct-mapper anti-pattern), no edges.
        nodes = [
            PropertyNode(
                node_id=f"emp{i}",
                labels=["Entity", "Employee"],
                properties={"name": str(row["emp_id"]), "department": row["department"]},
            )
            for i, row in enumerate(records)
        ]
        bad = PropertyGraph(nodes=nodes, edges=[])
        report = SchemaQualityEvaluator().evaluate(bad, policy=policy, source_records=records)
        self.assertGreater(report.categorical_duplication_rate or 0.0, 0.0)
        self.assertFalse(report.passed)
        categorical_gate = next(g for g in report.gates if g.gate == "categorical_conciseness")
        self.assertFalse(categorical_gate.passed)


class OntoQAStructuralTests(unittest.TestCase):
    def test_structural_metrics(self) -> None:
        graph, _, _, ontology = _semantic_graph_policy_ontology()
        report = SchemaQualityEvaluator().evaluate(graph, ontology=ontology)
        self.assertEqual(report.class_population.get("Employee"), 8)
        self.assertEqual(report.class_population.get("Department"), 3)
        self.assertEqual(report.connected_component_count, 1)  # all employees reachable
        self.assertGreater(report.average_degree, 0.0)
        self.assertGreater(report.attribute_richness, 0.0)
        self.assertGreaterEqual(report.class_richness or 0.0, 0.0)


class ConsistencyTests(unittest.TestCase):
    def test_domain_range_violation_is_counted(self) -> None:
        ontology = OntologySchema(
            classes=[OntologyClass(name="Employee", role="record"), OntologyClass(name="Organization", role="reference")],
            predicates=[
                OntologyPredicate(name="works_at", domain="Employee", range="Organization", kind="object", cardinality=Cardinality.zero_or_many()),
            ],
        )
        # An edge that violates the range (target is an Employee, not an Organization).
        nodes = [
            PropertyNode(node_id="a", labels=["Entity", "Employee"], properties={"name": "A"}),
            PropertyNode(node_id="b", labels=["Entity", "Employee"], properties={"name": "B"}),
        ]
        edges = [PropertyEdge(edge_id="e", source_id="a", target_id="b", type="works_at")]
        graph = PropertyGraph(nodes=nodes, edges=edges)
        report = SchemaQualityEvaluator().evaluate(graph, ontology=ontology)
        self.assertGreater(report.consistency_violation_count, 0)
        consistency_gate = next(g for g in report.gates if g.gate == "consistency")
        self.assertFalse(consistency_gate.passed)

    def test_shacl_violation_count_flows_into_consistency(self) -> None:
        graph, _, _, ontology = _semantic_graph_policy_ontology()
        report = SchemaQualityEvaluator().evaluate(graph, ontology=ontology, shacl_violation_count=2)
        self.assertEqual(report.shacl_violation_count, 2)
        self.assertGreaterEqual(report.consistency_violation_count, 2)


class ReportPayloadTests(unittest.TestCase):
    def test_gate_and_report_pass_states_cannot_be_forged(self) -> None:
        with self.assertRaisesRegex(ValueError, "gate pass state"):
            SchemaQualityGate(
                gate="connectivity",
                metric="orphan_rate",
                operator="<=",
                threshold=0.05,
                actual=0.0,
                passed=False,
            )

        passing_gate = SchemaQualityGate(
            gate="connectivity",
            metric="orphan_rate",
            operator="<=",
            threshold=0.05,
            actual=0.0,
            passed=True,
        )
        with self.assertRaisesRegex(ValueError, "conjunction"):
            SchemaQualityReport(gates=[passing_gate], passed=False)
        with self.assertRaisesRegex(ValueError, "without evaluated gates"):
            SchemaQualityReport(passed=True)

    def test_custom_gate_settings(self) -> None:
        graph, policy, records, _ = _semantic_graph_policy_ontology()
        settings = SchemaQualityGateSettings(maximum_orphan_rate=0.0)
        report = SchemaQualityEvaluator().evaluate(
            graph,
            policy=policy,
            source_records=records,
            shacl_executed=True,
            shacl_violation_count=0,
            gate_settings=settings,
        )
        self.assertTrue(report.passed)  # orphan_rate is 0.0


if __name__ == "__main__":
    unittest.main()
