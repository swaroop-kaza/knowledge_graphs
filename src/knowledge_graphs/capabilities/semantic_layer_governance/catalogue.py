"""Publish what data there is, what its words mean and who may use it, in the W3C's own vocabularies."""

from __future__ import annotations

from collections.abc import Mapping
from urllib.parse import quote

from rdflib import DCAT, DCTERMS, ODRL2, PROV, RDF, SKOS, XSD, BNode, Graph, Literal, URIRef

from knowledge_graphs.capabilities.provenance_versioning.lineage import source_label
from knowledge_graphs.capabilities.semantic_layer_governance.terms import BusinessSemanticLayer
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.models import content_hash, utc_now
from knowledge_graphs.domain.policy import Policy


@variant(
    "semantic_layer_governance",
    "data_catalogue",
    name="dcat_catalogue",
    role="operations",
    kind="deterministic",
    sources=[
        "s52118b8d8cc",  # Constructing Knowledge Graphs from Data Catalogues (2019)
        "s98f8e102458",  # An Approach to Construct a Metadata Graph for Specifying Enterprise Knowledge Graphs (2024)
        "s0aa1f668b3e",  # Metadata-Driven Construction of Semantic Views in Enterprise Knowledge Graphs with LLM Agents (2025)
    ],
)
class DcatCatalogue:
    """A semantic layer as a DCAT catalogue in Turtle.

    The graph is one ``dcat:Dataset``, derived (PROV) from one per source. Each term is a
    SKOS concept that names the sources behind it, and each policy an ODRL set. It holds
    names, definitions and rules, and none of the data. Of a source's name only the last part
    is published, because the rest may show a folder or a server; ``rename`` gives it another.
    """

    name = "dcat_catalogue"

    def __init__(self, *, base: str = "urn:kg:catalogue:", publisher: str = "", licences: Mapping[str, str] | None = None,
                 rename: Mapping[str, str] | None = None) -> None:
        self.base = base
        self.publisher = publisher
        self.licences = dict(licences or {})
        self.names = dict(rename or {})

    def write(self, layer: BusinessSemanticLayer, title: str) -> str:
        graph = Graph(bind_namespaces="none")
        for prefix, namespace in (("dcat", DCAT), ("dct", DCTERMS), ("odrl", ODRL2), ("prov", PROV), ("skos", SKOS), ("xsd", XSD)):
            graph.bind(prefix, namespace)
        catalogue, whole, scheme = self._iri("catalogue"), self._iri("dataset", title), self._iri("terms")
        graph.add((catalogue, RDF.type, DCAT.Catalog))
        graph.add((catalogue, DCTERMS.title, Literal(title)))
        graph.add((catalogue, DCTERMS.issued, Literal(utc_now().date().isoformat(), datatype=XSD.date)))
        graph.add((catalogue, DCAT.themeTaxonomy, scheme))
        if self.publisher:
            graph.add((catalogue, DCTERMS.publisher, Literal(self.publisher)))
        graph.add((scheme, RDF.type, SKOS.ConceptScheme))
        sources = {source for name in layer.terms for source in layer.resolve(name).sources}
        for source, node in [(title, whole), *((source, self._source(source)) for source in sorted(sources))]:
            graph.add((catalogue, DCAT.dataset, node))
            graph.add((node, RDF.type, DCAT.Dataset))
            graph.add((node, DCTERMS.title, Literal(source if node == whole else self._shown(source))))
            if source in self.licences:
                graph.add((node, DCTERMS.license, URIRef(self.licences[source])))
            if node != whole:
                graph.add((whole, PROV.wasDerivedFrom, node))
        for name, term in layer.terms.items():
            node = self._iri("term", name)
            graph.add((node, RDF.type, SKOS.Concept))
            graph.add((node, SKOS.inScheme, scheme))
            graph.add((node, SKOS.prefLabel, Literal(name, lang="en")))
            graph.add((node, SKOS.definition, Literal(term.meaning, lang="en")))
            graph.add((node, SKOS.notation, Literal(layer.resolve(name).query)))
            for synonym in term.synonyms:
                graph.add((node, SKOS.altLabel, Literal(synonym, lang="en")))
            if term.owner:
                graph.add((node, DCTERMS.creator, Literal(term.owner)))
            for source in layer.resolve(name).sources:
                graph.add((node, PROV.wasDerivedFrom, self._source(source)))
        for policy in layer.guard.policies if layer.guard else ():
            graph.add((whole, ODRL2.hasPolicy, self._policy(graph, policy)))
        return str(graph.serialize(format="turtle"))

    def _policy(self, graph: Graph, policy: Policy) -> URIRef:
        node = self._iri("policy", policy.policy_id, policy.version)
        graph.add((node, RDF.type, ODRL2.Set))
        graph.add((node, ODRL2.uid, Literal(f"{policy.policy_id}@{policy.version}")))
        graph.add((node, ODRL2.conflict, ODRL2.prohibit))  # a prohibition beats a permission
        if policy.title:
            graph.add((node, DCTERMS.title, Literal(policy.title)))
        for rule in policy.rules:
            part = BNode(f"{policy.policy_id}-{rule.rule_id}")
            graph.add((node, ODRL2.permission if rule.effect == "permit" else ODRL2.prohibition, part))
            graph.add((part, RDF.type, ODRL2.Permission if rule.effect == "permit" else ODRL2.Prohibition))
            for predicate, kind, values in ((ODRL2.action, "action", rule.actions), (ODRL2.target, "target", rule.targets),
                                            (ODRL2.assignee, "role", rule.roles), (ODRL2.duty, "duty", rule.duties)):
                for value in values:
                    graph.add((part, predicate, self._iri(kind, value)))
            if rule.why:
                graph.add((part, DCTERMS.description, Literal(rule.why)))
        return node

    def _source(self, source: str) -> URIRef:
        return self._iri("dataset", self._shown(source), content_hash(source, length=8, normalize=False))

    def _shown(self, source: str) -> str:
        return self.names.get(source) or source_label(source)

    def _iri(self, *parts: str) -> URIRef:
        return URIRef(self.base + ":".join(quote(part, safe="") for part in parts))


__all__ = ["DcatCatalogue"]
