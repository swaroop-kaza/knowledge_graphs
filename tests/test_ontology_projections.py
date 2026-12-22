"""OWL, RDFS, SKOS and SHACL written from one schema say the same thing, and say nothing it does not.

The catalog's pitfall for ``rdfs``: treating ``rdfs:domain`` as a check when it is an
inference. Two domains on one property type everything that has it as both classes, so
these tests run a reasoner and a validator over data instead of comparing text.
"""

from __future__ import annotations

from collections import defaultdict

import owlrl
import pytest
from pyshacl import validate
from rdflib import OWL, RDF, RDFS, SDO, SH, SKOS, XSD, Graph, Namespace, URIRef
from rdflib.collection import Collection

from knowledge_graphs.capabilities.ontology_schema.port import OntologyProjection
from knowledge_graphs.capabilities.ontology_schema.rdfs import RdfsProjection
from knowledge_graphs.capabilities.ontology_schema.skos import SkosVocabularyProjection
from knowledge_graphs.capabilities.ontology_schema.structured_ontology import (
    materialize_structured_rdf,
)
from knowledge_graphs.capabilities.structured_mapping.modeling_policy import (
    ColumnPolicy,
    ModelingPolicy,
)
from knowledge_graphs.core import discover
from knowledge_graphs.domain.modeling import (
    ColumnRole,
    ControlledVocabulary,
    OntologyClass,
    OntologyPredicate,
    OntologySchema,
)
from knowledge_graphs.domain.schema import GraphSchema, RelationshipTypeDefinition

KG = Namespace("urn:kg:schema:")
ONTOLOGY = OntologySchema(
    classes=[OntologyClass(name="Person", description='A "human" being'), OntologyClass(name="Company"),
             OntologyClass(name="Fund"), OntologyClass(name="City")],
    predicates=[
        OntologyPredicate(name="name", domain="Person", range="string", kind="datatype"),
        OntologyPredicate(name="name", domain="Company", range="string", kind="datatype"),
        OntologyPredicate(name="code", domain="Company", range="integer", kind="datatype"),
        OntologyPredicate(name="code", domain="City", range="string", kind="datatype"),
        OntologyPredicate(name="age", domain="Person", range="integer", kind="datatype"),
        OntologyPredicate(name="works for", domain="Person", range="Company", description="Is employed by"),
        OntologyPredicate(name="invests_in", domain="Person", range="Company"),
        OntologyPredicate(name="invests_in", domain="Person", range="Fund"),
        OntologyPredicate(name="invests_in", domain="Fund", range="Company"),
    ],
)
DOMAINS = {"name": {"Person", "Company"}, "code": {"Company", "City"}, "age": {"Person"}, "works_for": {"Person"},
           "invests_in": {"Person", "Fund"}}
RANGES = {"name": {XSD.string}, "code": {XSD.integer, XSD.string}, "age": {XSD.integer}, "works_for": {KG.Company},
          "invests_in": {KG.Company, KG.Fund}}
DATA = """
@prefix kg: <urn:kg:schema:> .
<urn:ada> a kg:Person ; kg:name "Ada" ; kg:age 36 ; kg:works_for <urn:acme> ; kg:invests_in <urn:acme>, <urn:fund> .
<urn:acme> a kg:Company ; kg:name "Acme" ; kg:code 7 .
<urn:fund> a kg:Fund ; kg:invests_in <urn:acme> .
<urn:oslo> a kg:City ; kg:code "OSL" .
"""


def _turtle(text: str) -> Graph:
    return Graph().parse(data=text, format="turtle")


def _any_of(graph: Graph, node) -> set[URIRef]:
    union = graph.value(node, OWL.unionOf)
    return {node} if union is None else set(Collection(graph, union))


def _owl_constraints(graph: Graph) -> tuple[dict, dict]:
    properties = {*graph.subjects(RDF.type, OWL.DatatypeProperty), *graph.subjects(RDF.type, OWL.ObjectProperty)}
    found = []
    for predicate in (RDFS.domain, RDFS.range):
        assert all(len(list(graph.objects(item, predicate))) <= 1 for item in properties), "two of these mean both, not either"
        found.append({str(item).removeprefix(KG): _any_of(graph, node) for item in properties
                      if (node := graph.value(item, predicate)) is not None})
    return found[0], found[1]


def _rdfs_constraints(graph: Graph) -> tuple[dict, dict]:
    properties = set(graph.subjects(RDF.type, RDF.Property))
    found = []
    for exact, loose in ((RDFS.domain, SDO.domainIncludes), (RDFS.range, SDO.rangeIncludes)):
        assert all(len(list(graph.objects(item, exact))) <= 1 for item in properties)
        found.append({str(item).removeprefix(KG): {*graph.objects(item, exact), *graph.objects(item, loose)}
                      for item in properties})
    return found[0], found[1]


def _shacl_constraints(graph: Graph) -> tuple[dict, dict]:
    domains, ranges = defaultdict(set), defaultdict(set)
    for shape, target in graph.subject_objects(SH.targetClass):
        for item in graph.objects(shape, SH.property):
            name = str(graph.value(item, SH.path)).removeprefix(KG)
            domains[name].add(target)
            options = graph.value(item, SH["or"])
            allowed = [graph.value(option, SH["class"]) for option in Collection(graph, options)] if options else [
                graph.value(item, SH.datatype) or graph.value(item, SH["class"])]
            ranges[name].update(allowed)
    return dict(domains), dict(ranges)


@pytest.mark.parametrize("read, write", [
    (_owl_constraints, lambda: ONTOLOGY.to_graph_schema().to_owl_turtle()),
    (_rdfs_constraints, lambda: RdfsProjection().project(ONTOLOGY)),
    (_shacl_constraints, lambda: ONTOLOGY.to_graph_schema().to_shacl_turtle()),
], ids=["owl", "rdfs", "shacl"])
def test_every_language_states_the_same_domains_and_ranges(read, write):
    domains, ranges = read(_turtle(write()))
    assert domains == {name: {KG[item] for item in classes} for name, classes in DOMAINS.items()}
    assert ranges == RANGES


@pytest.mark.parametrize("vocabulary, semantics", [
    (lambda: ONTOLOGY.to_graph_schema().to_owl_turtle(), owlrl.OWLRL_Semantics),
    (lambda: RdfsProjection().project(ONTOLOGY), owlrl.RDFS_Semantics),
], ids=["owl", "rdfs"])
def test_a_reasoner_gives_no_node_a_type_the_data_does_not_have(vocabulary, semantics):
    graph = _turtle(DATA)
    stated = {(node, kind) for node, kind in graph.subject_objects(RDF.type)}
    graph += _turtle(vocabulary())
    owlrl.DeductiveClosure(semantics).expand(graph)
    people = {node for node, _ in stated}
    inferred = {(node, kind) for node in people for kind in graph.objects(node, RDF.type) if str(kind).startswith(KG)}
    assert inferred == stated


def test_a_single_domain_still_lets_a_reasoner_find_a_missing_type():
    """The other half: the statements are kept where they are safe."""

    graph = _turtle('@prefix kg: <urn:kg:schema:> . <urn:x> kg:age 5 .') + _turtle(RdfsProjection().project(ONTOLOGY))
    owlrl.DeductiveClosure(owlrl.RDFS_Semantics).expand(graph)
    assert (URIRef("urn:x"), RDF.type, KG.Person) in graph


def test_shacl_accepts_every_declared_target_and_refuses_the_others():
    shapes = _turtle(ONTOLOGY.to_graph_schema().to_shacl_turtle())
    assert validate(_turtle(DATA), shacl_graph=shapes)[0]
    wrong = _turtle(DATA + "<urn:ada> kg:invests_in <urn:oslo> .")
    conforms, _, text = validate(wrong, shacl_graph=shapes)
    assert not conforms and "urn:oslo" in text


def test_a_relationship_with_open_ends_is_not_given_any():
    """It used to get ``kg:Thing``, a class the vocabulary never declared."""

    schema = GraphSchema(relationship_types=[
        RelationshipTypeDefinition(name="mentions", source_types=["Note"]), RelationshipTypeDefinition(name="mentions"),
        RelationshipTypeDefinition(name="cites", source_types=["Note"])])
    graph = _turtle(schema.to_owl_turtle())
    assert set(graph.predicates(KG.mentions)) == {RDF.type}
    assert set(graph.predicates(KG.cites)) == {RDF.type, RDFS.domain}
    assert "Thing" not in schema.to_owl_turtle()


def test_rdfs_keeps_names_and_descriptions():
    graph = _turtle(RdfsProjection().project(ONTOLOGY))
    assert str(graph.value(KG.Person, RDFS.comment)) == 'A "human" being'
    assert (str(graph.value(KG.works_for, RDFS.label)), str(graph.value(KG.works_for, RDFS.comment))) == (
        "works for", "Is employed by")


# --- SKOS

DEPARTMENTS = ControlledVocabulary(
    name="Departments", description="Where people work", permissible_values=["Engineering", "Human Resources", "R&D"],
    aliases={"HR": "Human Resources", "Eng.": "Engineering", "engineering ": "Engineering"})
POLICY = ModelingPolicy(
    record_type="Person", id_columns=["id"], controlled_vocabularies=[DEPARTMENTS],
    columns=[
        ColumnPolicy(column="id", role=ColumnRole.IDENTIFIER),
        ColumnPolicy(column="department", role=ColumnRole.CATEGORICAL_DIMENSION,
                     reference_type="Department", controlled_vocabulary="Departments"),
    ])
RECORDS = [{"id": "1", "department": "HR"}, {"id": "2", "department": "Engineering"}, {"id": "3", "department": "r&d"}]


def _skos(ontology: OntologySchema) -> Graph:
    return _turtle(SkosVocabularyProjection().project(ontology))


def test_a_concept_is_the_node_the_data_already_uses():
    """Loading both graphs together labels the data, with no mapping between them."""

    skos = _skos(POLICY.to_ontology_schema())
    data = materialize_structured_rdf(POLICY, RECORDS).to_rdflib_graph()
    codes = {node: str(code) for node, code in data.subject_objects(KG.code)}
    assert len(codes) == 3
    assert {node: str(skos.value(node, SKOS.notation)) for node in codes} == codes
    assert {str(skos.value(node, SKOS.prefLabel)) for node in codes} == set(DEPARTMENTS.permissible_values)


def test_a_scheme_keeps_the_skos_integrity_rules():
    skos = _skos(POLICY.to_ontology_schema())
    (scheme,) = skos.subjects(RDF.type, SKOS.ConceptScheme)
    concepts = set(skos.subjects(RDF.type, SKOS.Concept))
    assert scheme not in concepts and len(concepts) == 3
    for concept in concepts:
        assert skos.value(concept, SKOS.inScheme) == scheme
        assert len(list(skos.objects(concept, SKOS.prefLabel))) == 1
        assert not {*skos.objects(concept, SKOS.prefLabel)} & {*skos.objects(concept, SKOS.altLabel)}
    human_resources = URIRef("urn:kg:Department/human-resources")
    assert {str(label) for label in skos.objects(human_resources, SKOS.altLabel)} == {"HR"}


def test_two_values_that_would_share_a_node_are_refused():
    """``C`` and ``C++`` both become ``…/c``: a published scheme must not hide that the data merges them."""

    vocabulary = ControlledVocabulary(name="Language", permissible_values=["C", "C++"])
    with pytest.raises(ValueError, match="both become <urn:kg:Language/c>"):
        SkosVocabularyProjection().project(OntologySchema(controlled_vocabularies=[vocabulary]))


def test_an_open_vocabulary_includes_a_value_named_only_by_an_alias():
    vocabulary = ControlledVocabulary(name="Tag", permissible_values=["a"], closed=False, aliases={"K8s": "Kubernetes"})
    skos = _skos(OntologySchema(controlled_vocabularies=[vocabulary]))
    concept = URIRef("urn:kg:Tag/kubernetes")
    assert (str(skos.value(concept, SKOS.prefLabel)), str(skos.value(concept, SKOS.altLabel))) == ("Kubernetes", "K8s")


@pytest.mark.parametrize("name", ["rdfs_schema_projection", "skos_vocabulary_projection"])
def test_a_projection_keeps_the_port_and_writes_the_same_text_every_time(name):
    projection = discover().create(name)
    assert isinstance(projection, OntologyProjection) and projection.name == name
    ontology = POLICY.to_ontology_schema()
    assert projection.project(ontology) == projection.project(ontology.model_copy(deep=True))
