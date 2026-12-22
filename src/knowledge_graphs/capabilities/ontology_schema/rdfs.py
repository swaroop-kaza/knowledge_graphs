"""An ontology as an RDF Schema vocabulary."""

from __future__ import annotations

from rdflib import RDF, RDFS, SDO, XSD, Graph, Literal, Namespace

from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.modeling import OntologySchema
from knowledge_graphs.domain.schema import local_name


@variant(
    "ontology_schema",
    "rdfs",
    name="rdfs_schema_projection",
    role="ontology_projection",
    kind="deterministic",
    sources=[
        "s6a4249b40f3",  # RDFS Knowledge Graphs Through the Lens of Logic: Semantics and Query Answering (2025)
        "sdfa087f4d85",  # Generating RDFS Based Knowledge Graph from SBVR (2018)
        "s4ddb6a57b75",  # ansell/rdf4j-schema-generator
    ],
)
class RdfsProjection:
    """Classes and properties with a label, a comment, a domain and a range.

    In RDFS a domain is an inference and not a check: two ``rdfs:domain`` statements say
    that whatever has the property is both classes. RDFS cannot say "one of these", so a
    property used with several classes gets ``schema:domainIncludes`` and
    ``schema:rangeIncludes``, which imply nothing. Cardinality and closed vocabularies
    are for SHACL (``generate_shacl_shapes``).
    """

    name = "rdfs_schema_projection"

    def project(self, ontology: OntologySchema) -> str:
        kg = Namespace(ontology.namespace)
        graph = Graph(bind_namespaces="none")
        for prefix, namespace in (("kg", kg), ("rdf", RDF), ("rdfs", RDFS), ("schema", SDO), ("xsd", XSD)):
            graph.bind(prefix, namespace)

        labels = {local_name(item.name): (item.name, item.description) for item in ontology.classes}
        for name, (label, description) in labels.items():
            graph.add((kg[name], RDF.type, RDFS.Class))
            graph.add((kg[name], RDFS.label, Literal(label)))
            if description:
                graph.add((kg[name], RDFS.comment, Literal(description)))

        spelled = {local_name(predicate.name): predicate.name for predicate in reversed(ontology.predicates)}
        for item in ontology.to_graph_schema().vocabulary_properties():
            subject = kg[item.name]
            graph.add((subject, RDF.type, RDF.Property))
            graph.add((subject, RDFS.label, Literal(spelled[item.name])))
            if item.description:
                graph.add((subject, RDFS.comment, Literal(item.description)))
            for name in item.domains:
                graph.add((subject, RDFS.domain if len(item.domains) == 1 else SDO.domainIncludes, kg[name]))
            for name in item.ranges:
                graph.add((subject, RDFS.range if len(item.ranges) == 1 else SDO.rangeIncludes,
                           kg[name] if item.is_object else XSD[name]))
        return graph.serialize(format="turtle")


__all__ = ["RdfsProjection"]
