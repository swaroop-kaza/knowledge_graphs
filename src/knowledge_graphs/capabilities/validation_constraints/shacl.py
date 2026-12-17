"""Standards-based SHACL validation through pySHACL."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict

from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.graph_objects import RDFGraph
from knowledge_graphs.domain.schema import GraphSchema


class ShaclValidationResult(BaseModel):
    """Result of validating an RDF graph against SHACL shapes."""

    model_config = ConfigDict(extra="forbid")

    conforms: bool
    results_text: str
    results_graph_turtle: str
    shacl_turtle: str


def run_shacl(data_graph: Any, shapes_graph: Any, *, inference: str = "none", strict: bool = True) -> tuple[bool, Any, str]:
    """The one pySHACL invocation: (conforms, results graph, results text).

    ``strict`` makes info- and warning-level results fail conformance, which the
    promotion gates require; plain validation reports them without failing.
    """
    from pyshacl import validate

    conforms, results_graph, results_text = validate(
        data_graph=data_graph,
        shacl_graph=shapes_graph,
        inference=inference,
        abort_on_first=False,
        allow_infos=not strict,
        allow_warnings=not strict,
        advanced=False,
        meta_shacl=False,
    )
    return bool(conforms), results_graph, str(results_text)


@variant(
    "validation_constraints",
    "shacl",
    name="shacl_validator",
    role="rdf_validator",
    kind="ontology",
    sources=[
        "s08344714e2b",  # Astrea: Automatic Generation of SHACL Shapes from Ontologies (2020)
        "s91ca6cbda02",  # Towards Improving the Quality of Knowledge Graphs with Data-driven Ontology Patterns and SHACL (2018)
        "s21550bebcb4",  # Schímatos: A SHACL-Based Web-Form Generator for Knowledge Graph Editing (2020)
    ],
)
class ShaclValidator:
    """Validate RDF graphs against generated or supplied SHACL shapes."""

    name = "shacl_validator"
    technique = "pyshacl_rdf_validation"

    def validate_rdf_graph(
        self,
        rdf_graph: RDFGraph,
        *,
        graph_schema: GraphSchema | None = None,
        shacl_turtle: str | None = None,
        inference: str = "rdfs",
    ) -> ShaclValidationResult:
        """Validate a data graph using pySHACL."""

        if graph_schema is None and shacl_turtle is None:
            raise ValueError("Provide either graph_schema or shacl_turtle for SHACL validation.")
        shapes_turtle = shacl_turtle or (graph_schema.to_shacl_turtle() if graph_schema else "")

        from rdflib import Graph

        shapes_graph = Graph()
        shapes_graph.parse(data=shapes_turtle, format="turtle")
        conforms, results_graph, results_text = run_shacl(
            rdf_graph.to_rdflib_graph(), shapes_graph, inference=inference, strict=False
        )
        return ShaclValidationResult(
            conforms=bool(conforms),
            results_text=str(results_text),
            results_graph_turtle=str(results_graph.serialize(format="turtle")),
            shacl_turtle=shapes_turtle,
        )


__all__ = ["ShaclValidationResult", "ShaclValidator", "run_shacl"]
