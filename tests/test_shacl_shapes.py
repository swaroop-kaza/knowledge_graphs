"""The one SHACL shape builder (``domain/shapes.py``) reproduces every shape set the library built before it.

``fixtures/shacl/baseline_shapes.jsonl`` holds each distinct SHACL build the test
suite performed before the three shape builders were merged into one (Phase 0,
D7 in docs/improvement-plan.md): the structured ontology's shapes, a proposed
graph schema's shapes, and the governed claim and resource gates' shapes, each
with its input and the Turtle the old builder wrote. Every one must come out of
today's builder as the same RDF graph.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from rdflib import Graph, Literal, URIRef
from rdflib.compare import isomorphic
from rdflib.namespace import RDF, SH, XSD

from knowledge_graphs.capabilities.ontology_schema.structured_ontology import generate_shacl_shapes
from knowledge_graphs.capabilities.ontology_schema.unstructured_governance import (
    GovernedClaimShaclGate,
    GovernedResourceShaclGate,
    GovernedUnstructuredSchema,
)
from knowledge_graphs.domain.modeling import OntologySchema
from knowledge_graphs.domain.schema import GraphSchema
from knowledge_graphs.domain.shapes import NodeShape, PropertyShape, shapes_graph, shapes_turtle

_BASELINE = Path(__file__).parent / "fixtures" / "shacl" / "baseline_shapes.jsonl"
CASES = [json.loads(line) for line in _BASELINE.read_text(encoding="utf-8").splitlines()]


def _parse(turtle: str) -> Graph:
    return Graph().parse(data=turtle, format="turtle")


def _build(case: dict[str, Any]) -> Graph:
    kind = case["kind"]
    if kind == "ontology":
        ontology = OntologySchema.model_validate(case["input"])
        return _parse(generate_shacl_shapes(ontology, namespace=case["namespace"]))
    if kind == "graph_schema":
        return _parse(GraphSchema.model_validate(case["input"]).to_shacl_turtle())
    schema = GovernedUnstructuredSchema.model_validate(case["input"])
    gate = GovernedClaimShaclGate(schema) if kind == "claim_gate" else GovernedResourceShaclGate(schema)
    return gate.shapes


def test_the_baseline_covers_every_shape_builder() -> None:
    assert {case["kind"] for case in CASES} == {"ontology", "graph_schema", "claim_gate", "resource_gate"}


@pytest.mark.parametrize("case", CASES, ids=[f"{case['kind']}-{index}" for index, case in enumerate(CASES)])
def test_the_builder_reproduces_the_shapes_written_before_it(case: dict[str, Any]) -> None:
    assert isomorphic(_build(case), _parse(case["turtle"]))


def test_literals_keep_their_datatype_so_sh_in_matches_the_data() -> None:
    # A plain literal and an xsd:string literal are different RDF terms to pySHACL's sh:in.
    kg = "urn:example:"
    shape = NodeShape(
        URIRef(f"{kg}ThingShape"),
        target_class=URIRef(f"{kg}Thing"),
        properties=(
            PropertyShape(URIRef(f"{kg}plain"), in_values=(Literal("a"),)),
            PropertyShape(URIRef(f"{kg}typed"), in_values=(Literal("a", datatype=XSD.string),)),
            PropertyShape(URIRef(f"{kg}flag"), has_value=Literal(True)),
        ),
    )
    graph = shapes_graph([shape], prefixes={"kg": kg})
    values = {
        str(graph.value(prop, SH.path)): graph.value(prop, SH["in"]) or graph.value(prop, SH.hasValue)
        for prop in graph.objects(URIRef(f"{kg}ThingShape"), SH.property)
    }
    assert graph.value(values[f"{kg}plain"], RDF.first) == Literal("a")
    assert graph.value(values[f"{kg}typed"], RDF.first) == Literal("a", datatype=XSD.string)
    assert values[f"{kg}flag"] == Literal(True)


def test_a_shape_without_constraints_is_still_valid_turtle() -> None:
    turtle = shapes_turtle([NodeShape(URIRef("urn:example:EmptyShape"))], prefixes={})
    assert (URIRef("urn:example:EmptyShape"), None, SH.NodeShape) in _parse(turtle)
