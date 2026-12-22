"""Form an ontology from a modelling policy and gate a release with SHACL.

Given a ``ModelingPolicy`` (which lowers to an ``OntologySchema`` with classes,
predicates, domain/range, cardinality, and datatypes), this module:

1. proposes the ontology through a proposed -> quarantine -> promoted lifecycle
   built on the existing ``GraphSchema`` lifecycle;
2. generates SHACL shapes encoding class targets, datatype constraints, object
   ranges (``sh:class`` + ``sh:nodeKind sh:IRI``), and cardinality
   (``sh:minCount`` / ``sh:maxCount``); and
3. runs a release gate: a graph passes only with zero SHACL ``Violation`` results.

It also provides a small, RDF-only materialiser that turns a policy and records
into an ontology-conformant graph, so the gate can be exercised directly.
"""

from __future__ import annotations

import logging
import re
from collections import defaultdict
from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict, Field
from rdflib import Literal as RDFLiteral
from rdflib import Namespace
from rdflib.namespace import SH, XSD

from knowledge_graphs.capabilities.structured_mapping.modeling_policy import ModelingPolicy
from knowledge_graphs.capabilities.validation_constraints.shacl import ShaclValidator
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.graph_objects import RDFGraph, RDFTriple
from knowledge_graphs.domain.modeling import (
    ColumnRole,
    ControlledVocabulary,
    OntologyPredicate,
    OntologySchema,
)
from knowledge_graphs.domain.models import content_hash
from knowledge_graphs.domain.schema import (
    GraphSchema,
    JsonType,
    SchemaLifecycleStatus,
    local_name,
    xsd_local_name,
)
from knowledge_graphs.domain.shapes import NodeShape, PropertyShape, shapes_turtle

JsonDict = dict[str, object]

logger = logging.getLogger(__name__)

_RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
_SLUG_RE = re.compile(r"[^0-9A-Za-z]+")



def _slug(value: str) -> str:
    """Return an IRI-safe path segment for an instance value."""

    slug = _SLUG_RE.sub("-", value).strip("-").lower()
    return slug or content_hash(value, length=12)


def vocabularies_by_class(ontology: OntologySchema) -> dict[str, ControlledVocabulary]:
    """The vocabulary whose values become the instances of each reference class."""

    vocabularies = {vocabulary.name: vocabulary for vocabulary in ontology.controlled_vocabularies}
    by_class: dict[str, ControlledVocabulary] = {}
    for predicate in ontology.predicates:
        if predicate.kind == "object" and predicate.controlled_vocabulary in vocabularies:
            by_class[predicate.range] = vocabularies[predicate.controlled_vocabulary]
    # Backward-compatible inference for non-strict policies.  Product
    # declarations carry the explicit predicate binding above.
    for ontology_class in ontology.classes:
        if ontology_class.name in vocabularies:
            by_class.setdefault(ontology_class.name, vocabularies[ontology_class.name])
    return by_class


def generate_shacl_shapes(ontology: OntologySchema, *, namespace: str = "urn:kg:schema:") -> str:
    """Generate SHACL node/property shapes from an ontology (Astrea-style)."""

    kg = Namespace(namespace)
    predicates_by_domain: dict[str, list[OntologyPredicate]] = defaultdict(list)
    for predicate in ontology.predicates:
        predicates_by_domain[predicate.domain].append(predicate)
    vocabularies = {
        vocabulary.name: vocabulary
        for vocabulary in ontology.controlled_vocabularies
    }
    concept_vocabulary_by_class = vocabularies_by_class(ontology)

    shapes = []
    for ontology_class in sorted(ontology.classes, key=lambda item: item.name):
        properties = [
            _property_shape(kg, predicate, vocabulary=vocabularies.get(predicate.controlled_vocabulary or ""))
            for predicate in predicates_by_domain.get(ontology_class.name, [])
        ]
        concept_vocabulary = concept_vocabulary_by_class.get(ontology_class.name)
        if concept_vocabulary is not None and concept_vocabulary.closed:
            properties.append(
                PropertyShape(kg.code, datatype=XSD.string, in_values=_codes(concept_vocabulary), min_count=1)
            )
        shapes.append(
            NodeShape(
                kg[f"{local_name(ontology_class.name)}Shape"],
                target_class=kg[local_name(ontology_class.name)],
                properties=tuple(properties),
            )
        )
    return shapes_turtle(shapes, prefixes={"kg": namespace})


def _property_shape(
    kg: Namespace,
    predicate: OntologyPredicate,
    *,
    vocabulary: ControlledVocabulary | None = None,
) -> PropertyShape:
    is_datatype = predicate.kind == "datatype"
    closed_codes = vocabulary is not None and vocabulary.closed and is_datatype
    return PropertyShape(
        kg[local_name(predicate.name)],
        datatype=XSD[xsd_local_name(predicate.range)] if is_datatype else None,
        value_class=None if is_datatype else kg[local_name(predicate.range)],
        node_kind=None if is_datatype else SH.IRI,
        in_values=_codes(vocabulary) if closed_codes and vocabulary is not None else None,
        min_count=predicate.cardinality.min_count if predicate.cardinality.min_count >= 1 else None,
        max_count=predicate.cardinality.max_count,
    )


def _codes(vocabulary: ControlledVocabulary) -> tuple[RDFLiteral, ...]:
    """The vocabulary's canonical codes, sorted, as ``xsd:string`` literals for ``sh:in``."""

    codes = {code for value in vocabulary.permissible_values if (code := vocabulary.canonical_value(value)) is not None}
    return tuple(RDFLiteral(code, datatype=XSD.string) for code in sorted(codes))


class StructuredOntologyProposal(BaseModel):
    """A proposed ontology + generated shapes, with a governance lifecycle."""

    model_config = ConfigDict(extra="forbid")

    ontology: OntologySchema
    graph_schema: GraphSchema
    shacl_turtle: str
    owl_turtle: str | None = None
    quarantined_terms: list[str] = Field(default_factory=list)
    status: SchemaLifecycleStatus = "proposed"

    @property
    def promotable(self) -> bool:
        """A proposal can be promoted only once quarantined terms are resolved."""

        return not self.quarantined_terms

    def _with_status(self, status: SchemaLifecycleStatus) -> StructuredOntologyProposal:
        return self.model_copy(
            update={"status": status, "graph_schema": self.graph_schema.with_status(status)}
        )

    def approve(self) -> StructuredOntologyProposal:
        return self._with_status("approved")

    def reject(self) -> StructuredOntologyProposal:
        return self._with_status("rejected")

    def promote(self) -> StructuredOntologyProposal:
        if not self.promotable:
            raise ValueError(
                f"cannot promote: {len(self.quarantined_terms)} term(s) are quarantined "
                f"({self.quarantined_terms})"
            )
        return self._with_status("promoted")


@variant(
    "ontology_schema",
    "owl",
    name="structured_ontology_proposal",
    role="schema",
    kind="deterministic",
    inputs=("csv", "sql", "excel"),
    sources=[
        "sd64ddf186b9",  # Mapping Rules of MDR2023 Meta-Model to OWL and Its Application in Ontology Generation (2025)
        "sebdd46f4799",  # linkml/schema-automator: schemas induced from tabular data, projected to OWL and SHACL
        "s1596c30ffaa",  # sparna-git/owl2shacl: SHACL shapes derived from an OWL ontology
    ],
)
def propose_structured_ontology(
    policy: ModelingPolicy,
    *,
    namespace: str = "urn:kg:schema:",
    version: str = "v1",
    emit_owl: bool = True,
) -> StructuredOntologyProposal:
    """Propose an OWL ontology and the SHACL shapes that enforce it, from a modelling policy.

    The ontology (classes, datatype and object properties with domains, ranges and
    cardinalities) comes from the policy; the shapes are projected from that same
    ontology by :func:`generate_shacl_shapes`, so the two cannot drift apart.
    """

    ontology = policy.to_ontology_schema().model_copy(
        update={"namespace": namespace, "version": version}
    )
    graph_schema = ontology.to_graph_schema().with_status("proposed")
    quarantined = ontology.unresolved_predicate_references()
    logger.info(
        "Proposed ontology with %d classes and %d predicates (%d quarantined terms)",
        len(ontology.classes),
        len(ontology.predicates),
        len(quarantined),
    )
    return StructuredOntologyProposal(
        ontology=ontology,
        graph_schema=graph_schema,
        shacl_turtle=generate_shacl_shapes(ontology, namespace=namespace),
        owl_turtle=graph_schema.to_owl_turtle() if emit_owl else None,
        quarantined_terms=ontology.unresolved_predicate_references(),
        status="proposed",
    )


def _class_iri(namespace: str, name: str) -> str:
    return f"{namespace}{local_name(name)}"


def _predicate_iri(namespace: str, name: str) -> str:
    return f"{namespace}{local_name(name)}"


def instance_iri(instance_namespace: str, class_name: str, value: str) -> str:
    """The IRI of the node a value of ``class_name`` becomes, in the data and in its SKOS concept scheme."""

    return f"{instance_namespace}{local_name(class_name)}/{_slug(value)}"


def materialize_structured_rdf(
    policy: ModelingPolicy,
    records: list[JsonDict],
    *,
    namespace: str = "urn:kg:schema:",
    instance_namespace: str = "urn:kg:",
) -> RDFGraph:
    """Materialise an ontology-conformant RDF graph from a policy and records.

    Used to exercise the SHACL gate. Categorical and reference values collapse into
    shared, typed reference-node IRIs (one per canonical value); measures,
    temporals, and free text become typed literals.
    """

    ontology = policy.to_ontology_schema()
    predicates = [p for p in ontology.predicates if p.domain == policy.record_type and p.source_columns]
    id_column = policy.id_columns[0] if policy.id_columns else None
    triples: dict[tuple[str, str, str, str, str], RDFTriple] = {}

    def add(subject: str, predicate: str, obj: str, *, literal: str | None = None) -> None:
        object_type: Literal["iri", "literal"] = "literal" if literal is not None else "iri"
        datatype = str(XSD[xsd_local_name(literal)]) if literal is not None and literal in get_args(JsonType) else None
        key = (subject, predicate, obj, object_type, datatype or "")
        triples.setdefault(
            key,
            RDFTriple(subject=subject, predicate=predicate, object=obj, object_type=object_type, datatype=datatype),
        )

    def type_node(iri: str, class_name: str) -> None:
        add(iri, _RDF_TYPE, _class_iri(namespace, class_name))

    for index, row in enumerate(records):
        identity_value = str(row.get(id_column)) if id_column and row.get(id_column) not in (None, "") else str(index)
        record_iri = instance_iri(instance_namespace, policy.record_type, identity_value)
        type_node(record_iri, policy.record_type)

        for predicate in predicates:
            column = predicate.source_columns[0]
            value = row.get(column)
            if value in (None, ""):
                continue
            predicate_iri = _predicate_iri(namespace, predicate.name)
            if predicate.kind == "datatype":
                add(record_iri, predicate_iri, str(value), literal=predicate.range)
                continue
            column_policy = policy.column_policy(column)
            is_self_reference = (
                column_policy is not None
                and column_policy.role == ColumnRole.ENTITY_REFERENCE
                and predicate.range == policy.record_type
            )
            vocabulary: ControlledVocabulary | None = None
            canonical = ""
            if is_self_reference:
                target_iri = instance_iri(instance_namespace, policy.record_type, str(value))
            else:
                vocabulary_name = (
                    (column_policy.controlled_vocabulary if column_policy else None)
                    or predicate.controlled_vocabulary
                    or predicate.range
                )
                vocabulary = policy.vocabulary(vocabulary_name)
                resolved_code = (
                    vocabulary.canonical_value(str(value))
                    if vocabulary is not None
                    else policy.canonicalization_for(column).apply(str(value))
                )
                if resolved_code is None:
                    raise ValueError(
                        f"value {value!r} in row {index}, column {column!r} is "
                        f"not permitted by closed vocabulary {vocabulary_name!r}"
                    )
                canonical = resolved_code
                target_iri = instance_iri(instance_namespace, predicate.range, canonical)
            type_node(target_iri, predicate.range)
            if not is_self_reference and vocabulary is not None:
                add(
                    target_iri,
                    _predicate_iri(namespace, "code"),
                    canonical,
                    literal="string",
                )
            add(record_iri, predicate_iri, target_iri)

    return RDFGraph(triples=[triples[key] for key in sorted(triples)])


class ShaclReleaseReport(BaseModel):
    """Result of the structured SHACL release gate."""

    model_config = ConfigDict(extra="forbid")

    conforms: bool
    violation_count: int
    warning_count: int
    info_count: int
    results_text: str
    shacl_turtle: str

    @property
    def release_ok(self) -> bool:
        """A release graph passes only with zero SHACL Violations."""

        return self.violation_count == 0


class StructuredReleaseGate:
    """Validate a structured RDF graph against proposed SHACL shapes."""

    name = "structured_shacl_release_gate"

    def __init__(self, validator: ShaclValidator | None = None) -> None:
        self.validator = validator or ShaclValidator()

    def validate(
        self,
        rdf_graph: RDFGraph,
        *,
        shacl_turtle: str | None = None,
        proposal: StructuredOntologyProposal | None = None,
        inference: str = "none",
    ) -> ShaclReleaseReport:
        """Validate ``rdf_graph`` and count results by severity."""

        shapes = shacl_turtle or (proposal.shacl_turtle if proposal else None)
        if shapes is None:
            raise ValueError("Provide shacl_turtle or a proposal for the release gate.")
        result = self.validator.validate_rdf_graph(
            rdf_graph, shacl_turtle=shapes, inference=inference
        )
        violation, warning, info = _count_severities(result.results_graph_turtle)
        logger.info(
            "SHACL release gate: conforms=%s violations=%d warnings=%d",
            result.conforms,
            violation,
            warning,
        )
        return ShaclReleaseReport(
            conforms=result.conforms,
            violation_count=violation,
            warning_count=warning,
            info_count=info,
            results_text=result.results_text,
            shacl_turtle=shapes,
        )


def _count_severities(results_graph_turtle: str) -> tuple[int, int, int]:
    from rdflib import Graph, Namespace

    sh = Namespace("http://www.w3.org/ns/shacl#")
    graph = Graph()
    graph.parse(data=results_graph_turtle, format="turtle")
    violations = len(list(graph.subjects(sh.resultSeverity, sh.Violation)))
    warnings = len(list(graph.subjects(sh.resultSeverity, sh.Warning)))
    infos = len(list(graph.subjects(sh.resultSeverity, sh.Info)))
    return violations, warnings, infos


__all__ = [
    "ShaclReleaseReport",
    "StructuredOntologyProposal",
    "StructuredReleaseGate",
    "generate_shacl_shapes",
    "instance_iri",
    "materialize_structured_rdf",
    "propose_structured_ontology",
    "vocabularies_by_class",
]
