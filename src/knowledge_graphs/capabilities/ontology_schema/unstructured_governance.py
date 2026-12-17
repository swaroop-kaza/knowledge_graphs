"""Governed ontology and pre-promotion SHACL gates for unstructured claims.

The unstructured product path does not learn its publication vocabulary from a
document.  It loads one reviewed, versioned schema, aligns extractor surface
predicates to that schema, and validates every claim with pySHACL before the
claim can enter the promoted graph.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from importlib.resources import files
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from rdflib import RDF, RDFS, Graph, Literal, Namespace, URIRef
from rdflib.namespace import PROV, SH, XSD

from knowledge_graphs.capabilities.graph_data_model.rdf_graph import RDFGraphBuilder
from knowledge_graphs.capabilities.validation_constraints.shacl import run_shacl
from knowledge_graphs.domain.claim import Claim, ClaimKind
from knowledge_graphs.domain.graph_objects import RDFGraph
from knowledge_graphs.domain.models import (
    ConstructionBatch,
    canonical_sha256,
    normalize_text,
)
from knowledge_graphs.domain.shapes import NodeShape, PropertyShape, required_one, shapes_graph

_FINAL_RESOURCE_SHACL_VERSION = "governed-final-resource-shacl-v1"
_PUBLICATION_SCHEMA = Namespace("urn:kg:schema:")


def _term_key(value: str) -> str:
    """Return the comparison key used for governed predicate alignment."""

    return normalize_text(value).replace("-", " ").replace("_", " ")


class GovernedPredicate(BaseModel):
    """One approved predicate and the reviewed extractor terms aligned to it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(min_length=1, pattern=r"^[a-z][a-z0-9_]*$")
    aliases: tuple[str, ...] = ()
    claim_kinds: tuple[ClaimKind, ...] = (
        ClaimKind.RELATION,
        ClaimKind.EVENT,
        ClaimKind.FACT,
        ClaimKind.INTENT,
    )

    @field_validator("aliases")
    @classmethod
    def _aliases_are_non_empty(cls, values: tuple[str, ...]) -> tuple[str, ...]:
        if any(not value.strip() for value in values):
            raise ValueError("predicate aliases must be non-empty")
        return values


class GovernedUnstructuredSchema(BaseModel):
    """Reviewed publication vocabulary for the unstructured construction path."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_id: str = Field(min_length=1)
    version: str = Field(min_length=1)
    namespace: str = Field(min_length=1)
    entity_types: tuple[str, ...] = Field(min_length=1)
    entity_type_aliases: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    predicates: tuple[GovernedPredicate, ...] = Field(min_length=1)
    source_path: Path | None = None
    source_sha256: str = Field(min_length=64, max_length=64)

    @model_validator(mode="after")
    def _terms_are_unambiguous(self) -> GovernedUnstructuredSchema:
        names = [item.name for item in self.predicates]
        if len(names) != len(set(names)):
            raise ValueError("governed predicate names must be unique")
        if len(self.entity_types) != len(set(self.entity_types)):
            raise ValueError("governed entity types must be unique")
        entity_alignments: dict[str, str] = {}
        for entity_type in self.entity_types:
            for term in (entity_type, *self.entity_type_aliases.get(entity_type, ())):
                key = _term_key(term)
                previous = entity_alignments.get(key)
                if previous is not None and previous != entity_type:
                    raise ValueError(
                        f"governed entity type alignment {term!r} maps to both "
                        f"{previous!r} and {entity_type!r}"
                    )
                entity_alignments[key] = entity_type
        unknown_alias_targets = set(self.entity_type_aliases) - set(self.entity_types)
        if unknown_alias_targets:
            raise ValueError(
                "entity_type_aliases target undeclared governed types: "
                f"{sorted(unknown_alias_targets)}"
            )
        if any(
            not alias.strip()
            for aliases in self.entity_type_aliases.values()
            for alias in aliases
        ):
            raise ValueError("entity type aliases must be non-empty")
        alignments: dict[str, str] = {}
        for predicate in self.predicates:
            for term in (predicate.name, *predicate.aliases):
                key = _term_key(term)
                previous = alignments.get(key)
                if previous is not None and previous != predicate.name:
                    raise ValueError(
                        f"governed alignment term {term!r} maps to both "
                        f"{previous!r} and {predicate.name!r}"
                    )
                alignments[key] = predicate.name
        return self

    @classmethod
    def from_yaml(cls, path: Path) -> GovernedUnstructuredSchema:
        """Load and content-bind a reviewed schema document."""

        if not path.is_file():
            raise FileNotFoundError(f"governed unstructured schema does not exist: {path}")
        raw_bytes = path.read_bytes()
        return cls._from_bytes(raw_bytes, source_path=path.resolve())

    @classmethod
    def from_package_resource(cls) -> GovernedUnstructuredSchema:
        """Load the immutable wheel-safe default schema."""

        resource = files("knowledge_graphs").joinpath(
            "resources/governed_unstructured_ontology.yaml"
        )
        return cls._from_bytes(resource.read_bytes(), source_path=None)

    @classmethod
    def _from_bytes(
        cls,
        raw_bytes: bytes,
        *,
        source_path: Path | None,
    ) -> GovernedUnstructuredSchema:
        payload = yaml.safe_load(raw_bytes)
        if not isinstance(payload, dict):
            raise ValueError("governed unstructured schema must be a mapping")
        return cls.model_validate(
            {
                **payload,
                "source_path": source_path,
                "source_sha256": hashlib.sha256(raw_bytes).hexdigest(),
            }
        )

    @classmethod
    def from_predicates(
        cls,
        predicates: set[str],
        *,
        schema_id: str = "inline-governed-unstructured-schema",
        version: str = "v1",
    ) -> GovernedUnstructuredSchema:
        """Create a content-bound schema for explicit programmatic contracts."""

        normalized = tuple(
            GovernedPredicate(name=item) for item in sorted(predicates)
        )
        payload = {
            "schema_id": schema_id,
            "version": version,
            "namespace": "urn:kg:unstructured:",
            "entity_types": (
                "Entity",
                "Person",
                "Organization",
                "Location",
                "Place",
                "Event",
                "Product",
                "Artifact",
                "Date",
                "Concept",
                "System",
                "Service",
                "Incident",
                "Identifier",
                "Version",
            ),
            "entity_type_aliases": {
                "Identifier": ("EmailAddress",),
            },
            "predicates": [item.model_dump(mode="json") for item in normalized],
        }
        return cls.model_validate(
            {
                **payload,
                "source_sha256": canonical_sha256(payload),
            }
        )

    @property
    def predicate_names(self) -> frozenset[str]:
        return frozenset(item.name for item in self.predicates)

    def aligned_entity_type(self, entity_type: str) -> str | None:
        """Return a reviewed canonical type for one provider-emitted label."""

        key = _term_key(entity_type)
        for canonical in self.entity_types:
            if key in {
                _term_key(canonical),
                *map(_term_key, self.entity_type_aliases.get(canonical, ())),
            }:
                return canonical
        return None

    def aligned_predicate(
        self,
        predicate: str,
        *,
        kind: ClaimKind,
    ) -> str | None:
        """Return the approved predicate for one extractor term and claim kind."""

        key = _term_key(predicate)
        for definition in self.predicates:
            if kind not in definition.claim_kinds:
                continue
            if key in {_term_key(definition.name), *map(_term_key, definition.aliases)}:
                return definition.name
        return None


class ClaimShaclResult(BaseModel):
    """Auditable result of validating one claim before promotion."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    claim_id: str = Field(min_length=1)
    schema_id: str = Field(min_length=1)
    schema_version: str = Field(min_length=1)
    schema_sha256: str = Field(min_length=64, max_length=64)
    executed: bool
    conforms: bool
    results_text: str


class GovernedClaimShaclGate:
    """Validate exact evidence/provenance and the approved term with pySHACL."""

    name = "governed_unstructured_claim_shacl_gate"
    technique = "pre_promotion_pyshacl_claim_validation"

    def __init__(self, schema: GovernedUnstructuredSchema) -> None:
        self.schema = schema
        self._namespace = Namespace(schema.namespace)
        self._shapes = self._build_shapes()

    @property
    def shapes(self) -> Graph:
        """The SHACL shapes this gate validates against."""

        return self._shapes

    def validate(self, claim: Claim, document_text: str) -> ClaimShaclResult:
        """Execute the SHACL gate for one immutable claim."""

        data = self._claim_graph(claim, document_text)
        conforms, _, results_text = run_shacl(data, self._shapes)
        return ClaimShaclResult(
            claim_id=claim.claim_id,
            schema_id=self.schema.schema_id,
            schema_version=self.schema.version,
            schema_sha256=self.schema.source_sha256,
            executed=True,
            conforms=bool(conforms),
            results_text=str(results_text),
        )

    def _claim_graph(self, claim: Claim, document_text: str) -> Graph:
        kg = self._namespace
        graph = Graph()
        claim_iri = URIRef(f"{self.schema.namespace}claim/{claim.claim_id}")
        graph.add((claim_iri, RDF.type, kg.Claim))
        graph.add((claim_iri, kg.kind, Literal(claim.kind.value)))
        graph.add((claim_iri, kg.subject, Literal(claim.subject)))
        graph.add((claim_iri, kg.predicate, Literal(claim.predicate)))
        graph.add((claim_iri, kg.provider, Literal(claim.provenance.provider)))
        graph.add((claim_iri, kg.modelVersion, Literal(claim.provenance.model_version)))
        graph.add(
            (
                claim_iri,
                kg.configurationId,
                Literal(claim.provenance.configuration_id),
            )
        )
        graph.add(
            (
                claim_iri,
                kg.confidence,
                Literal(claim.provenance.confidence, datatype=XSD.decimal),
            )
        )
        if claim.object is not None:
            graph.add((claim_iri, kg.object, Literal(claim.object)))
        for evidence in claim.evidence:
            evidence_iri = URIRef(
                f"{self.schema.namespace}evidence/{evidence.evidence_id}"
            )
            graph.add((claim_iri, kg.evidence, evidence_iri))
            graph.add((evidence_iri, RDF.type, kg.ExactEvidence))
            graph.add((evidence_iri, kg.quote, Literal(evidence.span.text)))
            graph.add(
                (
                    evidence_iri,
                    kg.start,
                    Literal(evidence.span.start, datatype=XSD.integer),
                )
            )
            graph.add(
                (
                    evidence_iri,
                    kg.end,
                    Literal(evidence.span.end, datatype=XSD.integer),
                )
            )
            graph.add(
                (
                    evidence_iri,
                    kg.exact,
                    Literal(
                        evidence.is_exact_for(claim.document, document_text),
                        datatype=XSD.boolean,
                    ),
                )
            )
        return graph

    def _build_shapes(self) -> Graph:
        kg = self._namespace
        predicates = tuple(Literal(name) for name in sorted(self.schema.predicate_names))
        shapes = [
            NodeShape(
                kg.ClaimShape,
                target_class=kg.Claim,
                properties=(
                    required_one(kg.kind),
                    required_one(kg.predicate, in_values=predicates),
                    required_one(kg.subject),
                    PropertyShape(kg.evidence, min_count=1),
                    required_one(kg.provider),
                    required_one(kg.modelVersion),
                    required_one(kg.configurationId),
                ),
            ),
            NodeShape(
                kg.ExactEvidenceShape,
                target_class=kg.ExactEvidence,
                properties=(
                    required_one(kg.quote),
                    required_one(kg.start, datatype=XSD.integer),
                    required_one(kg.end, datatype=XSD.integer),
                    required_one(kg.exact, datatype=XSD.boolean, has_value=Literal(True)),
                ),
            ),
        ]
        # No prefix for the schema namespace: pySHACL's report text names shapes as before.
        return shapes_graph(shapes, prefixes={})


class FinalResourceShaclResult(BaseModel):
    """Content-bound SHACL verdict for the post-promotion RDF dataset."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_id: str = Field(min_length=1)
    schema_version: str = Field(min_length=1)
    schema_sha256: str = Field(min_length=64, max_length=64)
    shacl_contract_version: str = Field(min_length=1)
    shacl_contract_sha256: str = Field(min_length=64, max_length=64)
    rdf_graph_sha256: str = Field(min_length=64, max_length=64)
    rdf_triple_count: int = Field(ge=0)
    rdf_quad_count: int = Field(ge=0)
    executed: bool
    conforms: bool
    results_text: str
    results_graph_turtle: str


def final_rdf_graph_sha256(rdf_graph: RDFGraph) -> str:
    """Hash the complete RDF dataset, including provenance named graphs."""

    payload = {
        "triples": sorted(
            (
                item.subject,
                item.predicate,
                item.object,
                item.object_type,
                item.datatype,
            )
            for item in rdf_graph.triples
        ),
        "quads": sorted(
            (
                item.subject,
                item.predicate,
                item.object,
                item.object_type,
                item.datatype,
                item.graph,
            )
            for item in rdf_graph.quads
        ),
    }
    return canonical_sha256(payload)


class GovernedResourceShaclGate:
    """Validate the complete RDF resource layer after identity promotion.

    This gate deliberately runs after external identity reconciliation because
    that stage can add canonical resources and rewrite relation endpoints.  It
    validates the union of the default graph and provenance named graphs, then
    binds the exact RDF dataset and reviewed shape contract by SHA-256.
    """

    name = "governed_unstructured_final_resource_shacl_gate"
    technique = "post_promotion_resource_layer_pyshacl"

    def __init__(self, schema: GovernedUnstructuredSchema) -> None:
        self.schema = schema
        self._shapes = self._build_shapes()
        self.shacl_contract_sha256 = canonical_sha256(
            {
                "contract_version": _FINAL_RESOURCE_SHACL_VERSION,
                "schema_id": schema.schema_id,
                "schema_version": schema.version,
                "schema_sha256": schema.source_sha256,
                "entity_types": sorted(schema.entity_types),
                "predicates": sorted(schema.predicate_names),
            }
        )

    @property
    def shapes(self) -> Graph:
        """The SHACL shapes this gate validates against."""

        return self._shapes

    def validate(
        self,
        batch: ConstructionBatch,
    ) -> tuple[RDFGraph, FinalResourceShaclResult]:
        """Build and validate the exact final RDF dataset, failing no checks open."""

        rdf_graph = RDFGraphBuilder().build(batch)
        data_graph = Graph()
        dataset = rdf_graph.to_rdflib_dataset()
        for subject, predicate, object_, _context in dataset.quads(
            (None, None, None, None)
        ):
            data_graph.add((subject, predicate, object_))
        conforms, results_graph, results_text = run_shacl(data_graph, self._shapes)
        return rdf_graph, FinalResourceShaclResult(
            schema_id=self.schema.schema_id,
            schema_version=self.schema.version,
            schema_sha256=self.schema.source_sha256,
            shacl_contract_version=_FINAL_RESOURCE_SHACL_VERSION,
            shacl_contract_sha256=self.shacl_contract_sha256,
            rdf_graph_sha256=final_rdf_graph_sha256(rdf_graph),
            rdf_triple_count=len(rdf_graph.triples),
            rdf_quad_count=len(rdf_graph.quads),
            executed=True,
            conforms=bool(conforms),
            results_text=str(results_text),
            results_graph_turtle=str(results_graph.serialize(format="turtle")),
        )

    def _build_shapes(self) -> Graph:
        kg = _PUBLICATION_SCHEMA
        shape = Namespace("urn:kg:shape:")
        identity_kind = shape.IdentityResourceKind
        claim_kind = shape.ClaimOrEventKind
        entity_types = _xsd_strings(self.schema.entity_types)
        provenance = (
            required_one(RDFS.label),
            PropertyShape(PROV.wasDerivedFrom, min_count=1, node_kind=SH.IRI),
            required_one(kg.extractorName),
            required_one(kg.technique),
            required_one(kg.schemaVersion),
            required_one(kg.provider),
            required_one(kg.modelVersion),
            required_one(kg.configurationId),
        )
        semantic_type = required_one(kg.semantic_entity_type, in_values=entity_types)
        claim_properties = (
            required_one(kg.domain_claim_id),
            required_one(kg.claim_kind),
            required_one(kg.predicate, in_values=_xsd_strings(self.schema.predicate_names)),
            required_one(kg.review_state, has_value=Literal("promoted", datatype=XSD.string)),
        )
        external_identity = (required_one(kg.external_system), required_one(kg.external_id))
        offsets = (required_one(kg.start, datatype=XSD.integer), required_one(kg.end, datatype=XSD.integer))
        shapes = [
            NodeShape(identity_kind, any_of_classes=(kg.ObservedEntity, kg.CanonicalEntity)),
            NodeShape(claim_kind, any_of_classes=(kg.Claim, kg.ClaimEvent)),
            NodeShape(
                shape.Document,
                target_class=kg.Document,
                properties=(
                    *provenance,
                    required_one(kg.document_version),
                    required_one(kg.source_type),
                    required_one(kg.content_digest),
                    required_one(kg.text_length, datatype=XSD.integer),
                    PropertyShape(kg.HAS_MENTION, value_class=kg.Mention),
                    PropertyShape(kg.ASSERTS, node=claim_kind),
                ),
            ),
            NodeShape(
                shape.Mention,
                target_class=kg.Mention,
                properties=(
                    *provenance,
                    required_one(kg.domain_mention_id),
                    required_one(kg.document_version),
                    required_one(kg.detected_entity_type, in_values=entity_types),
                    *offsets,
                    PropertyShape(kg.DENOTES_OBSERVED_ENTITY, max_count=1, value_class=kg.ObservedEntity),
                    PropertyShape(kg.REFERS_TO_CANONICAL_ENTITY, max_count=1, value_class=kg.CanonicalEntity),
                ),
            ),
            NodeShape(
                shape.LinkedMention,
                target_class=kg.LinkedMention,
                value_class=kg.Mention,
                properties=(required_one(kg.REFERS_TO_CANONICAL_ENTITY, value_class=kg.CanonicalEntity),),
            ),
            NodeShape(
                shape.ObservedEntity,
                target_class=kg.ObservedEntity,
                properties=(
                    *provenance,
                    required_one(kg.identity_layer, has_value=Literal("observed", datatype=XSD.string)),
                    semantic_type,
                    required_one(kg.mention_ids),
                    PropertyShape(kg.RESOLVED_TO_CANONICAL_ENTITY, max_count=1, value_class=kg.CanonicalEntity),
                ),
            ),
            NodeShape(
                shape.ExternallyLinkedObservedEntity,
                target_class=kg.ExternallyLinkedObservedEntity,
                value_class=kg.ObservedEntity,
                properties=(
                    *external_identity,
                    required_one(kg.RESOLVED_TO_CANONICAL_ENTITY, value_class=kg.CanonicalEntity),
                ),
            ),
            NodeShape(
                shape.CanonicalEntity,
                target_class=kg.CanonicalEntity,
                properties=(
                    *provenance,
                    required_one(kg.identity_layer, has_value=Literal("canonical", datatype=XSD.string)),
                    semantic_type,
                    required_one(kg.canonical_entity_id),
                    required_one(kg.mention_ids),
                ),
            ),
            NodeShape(
                shape.ExternalCanonicalEntity,
                target_class=kg.ExternalCanonicalEntity,
                value_class=kg.CanonicalEntity,
                properties=external_identity,
            ),
            NodeShape(
                shape.Claim,
                target_class=kg.Claim,
                properties=(
                    *provenance,
                    *claim_properties,
                    required_one(kg.HAS_SUBJECT, node=identity_kind),
                    required_one(kg.HAS_OBJECT, node=identity_kind),
                ),
            ),
            NodeShape(
                shape.Event,
                target_class=kg.ClaimEvent,
                properties=(*provenance, *claim_properties, required_one(kg.event_roles, min_length=3)),
            ),
            NodeShape(
                shape.Evidence,
                target_class=kg.Evidence,
                properties=(
                    required_one(PROV.wasDerivedFrom, node_kind=SH.IRI),
                    required_one(kg.sourceId),
                    required_one(kg.sourceName),
                    required_one(kg.sourceType),
                    required_one(kg.location),
                ),
            ),
            NodeShape(
                shape.ExactEvidence,
                target_class=kg.ExactEvidence,
                value_class=kg.Evidence,
                properties=(
                    required_one(kg.evidenceText),
                    *offsets,
                    required_one(kg.exact, datatype=XSD.boolean, has_value=Literal(True)),
                    required_one(kg.documentVersion),
                    required_one(kg.domainEvidenceId),
                ),
            ),
            NodeShape(
                shape.Fact,
                target_class=kg.Fact,
                properties=(
                    *provenance,
                    required_one(kg.subject, node_kind=SH.IRI),
                    required_one(kg.predicate, node_kind=SH.IRI),
                    required_one(kg.object, node_kind=SH.IRI),
                ),
            ),
        ]
        # Every governed predicate, as a relation edge and as a fact property, joins identity resources.
        for predicate in sorted(self.schema.predicate_names):
            for projection, relation in (("relation", kg[predicate.upper()]), ("fact", kg[predicate])):
                shapes.append(
                    NodeShape(shape[f"{predicate}:{projection}:Domain"], target_subjects_of=relation, node=identity_kind)
                )
                shapes.append(
                    NodeShape(shape[f"{predicate}:{projection}:Range"], target_objects_of=relation, node=identity_kind)
                )
        return shapes_graph(shapes, prefixes={"kg": str(kg), "prov": str(PROV)})


def _xsd_strings(values: Iterable[str]) -> tuple[Literal, ...]:
    """Sorted ``xsd:string`` literals, for an ``sh:in`` list that matches typed data."""

    return tuple(Literal(value, datatype=XSD.string) for value in sorted(values))


__all__ = [
    "ClaimShaclResult",
    "FinalResourceShaclResult",
    "GovernedClaimShaclGate",
    "GovernedPredicate",
    "GovernedResourceShaclGate",
    "GovernedUnstructuredSchema",
    "final_rdf_graph_sha256",
]
