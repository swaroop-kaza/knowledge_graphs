"""An ontology's controlled vocabularies as SKOS concept schemes."""

from __future__ import annotations

from collections import defaultdict

from rdflib import RDF, SKOS, Graph, Literal, URIRef

from knowledge_graphs.capabilities.ontology_schema.structured_ontology import (
    instance_iri,
    vocabularies_by_class,
)
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.modeling import ControlledVocabulary, OntologySchema
from knowledge_graphs.domain.models import normalize_text
from knowledge_graphs.domain.schema import local_name


@variant(
    "ontology_schema",
    "skos",
    name="skos_vocabulary_projection",
    role="ontology_projection",
    kind="deterministic",
    sources=[
        "s7727949d680",  # SKOS Tool: A Tool for Creating Knowledge Graphs to Support Semantic Text Classification (2020)
        "s5ea2c419e11",  # TAFNAVEGA as an Interoperable Semantic Vocabulary: From Faceted Taxonomy to Ontological Modeling (2025)
    ],
)
class SkosVocabularyProjection:
    """A concept scheme for every class whose instances come from a controlled vocabulary.

    A concept has the IRI :func:`materialize_structured_rdf` gives the same value in the
    data, so loading both graphs together labels the data's reference nodes: the value as
    declared is the preferred label, its canonical code the notation, and its aliases the
    alternative labels. A vocabulary no class uses gets a scheme under its own name.
    """

    name = "skos_vocabulary_projection"

    def __init__(self, *, instance_namespace: str = "urn:kg:") -> None:
        self.instance_namespace = instance_namespace

    def project(self, ontology: OntologySchema) -> str:
        graph = Graph(bind_namespaces="none")
        graph.bind("skos", SKOS)
        by_class = vocabularies_by_class(ontology)
        used = {vocabulary.name for vocabulary in by_class.values()}
        by_class |= {item.name: item for item in ontology.controlled_vocabularies if item.name not in used}
        for class_name, vocabulary in by_class.items():
            self._add_scheme(graph, class_name, vocabulary)
        return graph.serialize(format="turtle")

    def _add_scheme(self, graph: Graph, class_name: str, vocabulary: ControlledVocabulary) -> None:
        scheme = URIRef(f"{self.instance_namespace}{local_name(class_name)}")
        graph.add((scheme, RDF.type, SKOS.ConceptScheme))
        graph.add((scheme, SKOS.prefLabel, Literal(vocabulary.name)))
        if vocabulary.description:
            graph.add((scheme, SKOS.definition, Literal(vocabulary.description)))
        codes: dict[URIRef, str] = {}
        for code, (preferred, alternatives) in _labels(vocabulary).items():
            concept = URIRef(instance_iri(self.instance_namespace, class_name, code))
            if concept in codes:
                raise ValueError(f"{codes[concept]!r} and {code!r} of vocabulary {vocabulary.name!r} both become "
                                 f"<{concept}>; rename one, because the data would merge them too")
            codes[concept] = code
            graph.add((concept, RDF.type, SKOS.Concept))
            graph.add((concept, SKOS.inScheme, scheme))
            graph.add((concept, SKOS.topConceptOf, scheme))
            graph.add((scheme, SKOS.hasTopConcept, concept))
            graph.add((concept, SKOS.notation, Literal(code)))
            graph.add((concept, SKOS.prefLabel, Literal(preferred)))
            for label in alternatives - {preferred}:
                graph.add((concept, SKOS.altLabel, Literal(label)))


def _labels(vocabulary: ControlledVocabulary) -> dict[str, tuple[str, set[str]]]:
    """The preferred and alternative labels of each canonical code."""

    preferred: dict[str, str] = {}
    alternatives: dict[str, set[str]] = defaultdict(set)
    for value in (*vocabulary.permissible_values, *vocabulary.aliases):
        code = vocabulary.canonical_value(value)
        if code is None:
            continue
        if normalize_text(value) == code:
            preferred.setdefault(code, value)
        alternatives[code].add(value)
    for target in vocabulary.aliases.values():  # an open vocabulary may name a value only as an alias's target
        preferred.setdefault(normalize_text(target), target)
    return {code: (preferred.get(code, code), labels) for code, labels in alternatives.items()}


__all__ = ["SkosVocabularyProjection"]
