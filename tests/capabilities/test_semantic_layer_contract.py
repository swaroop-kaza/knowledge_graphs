"""Contract tier: a business term has one meaning, resolves to data with its source, and never counts twice."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from rdflib import DCAT, DCTERMS, ODRL2, PROV, RDF, SKOS, Graph, Literal

from knowledge_graphs.capabilities.construction_pipeline.api import construct_kg
from knowledge_graphs.capabilities.kgqa.port import QuestionAnswerer
from knowledge_graphs.capabilities.semantic_layer_governance.catalogue import DcatCatalogue
from knowledge_graphs.capabilities.semantic_layer_governance.policies import (
    NotPermitted,
    PolicyGuard,
)
from knowledge_graphs.capabilities.semantic_layer_governance.port import (
    BusinessTerm,
    Condition,
    Request,
    SemanticLayer,
    TermError,
    conditions,
)
from knowledge_graphs.capabilities.semantic_layer_governance.questions import SemanticLayerAnswerer
from knowledge_graphs.capabilities.semantic_layer_governance.terms import (
    BusinessSemanticLayer,
    read_terms,
)
from knowledge_graphs.core import discover
from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode
from knowledge_graphs.domain.policy import Policy, Principal, Rule
from knowledge_graphs.llm.testing import question, scripted_llm, sequence_reply

ROOT = Path(__file__).resolve().parents[2]


def shop() -> PropertyGraph:
    """Three orders with five lines; one product is in two collections, one line has no product, two people are called Ana."""

    def node(node_id: str, label: str, **properties: Any) -> PropertyNode:
        source = {"evidence_id": f"e-{node_id}", "source_name": f"sqlite:///srv/private/shop.db#{label}"}
        return PropertyNode(node_id=node_id, labels=["Entity", label], properties={**properties, "evidence_support": [source]})

    nodes = [
        node("o1", "Order", day="2023-05-01T00:00:00", paid=True), node("o2", "Order", day="2024-01-31T00:00:00", paid=True),
        node("o3", "Order", day="2024-02-01T00:00:00", paid=False),
        *(node(f"l{n}", "Line", price=price, pieces=pieces) for n, (price, pieces) in enumerate([(2.5, 2), (4.0, 1), (4.0, 3), (1.0, 1), (9.0, 1)], 1)),
        node("p1", "Product", name="Pen", tags=["new", "blue"]), node("p2", "Product", name="Ink"),
        node("s1", "Collection", name="Office"), node("s2", "Collection", name="Gifts"),
        node("c1", "Client", firstName="Ana", lastName="Ruiz", email="ana@ruiz.example"),
        node("c2", "Client", firstName="Ana", lastName="Ruiz", email="other@ruiz.example"),
        node("t1", "Town", name="Porto"), node("t2", "Town", name="Oslo"),
    ]
    joined = [("l1", "in_order", "o1"), ("l2", "in_order", "o1"), ("l3", "in_order", "o2"), ("l4", "in_order", "o3"), ("l5", "in_order", "o3"),
              ("l1", "of_product", "p1"), ("l2", "of_product", "p2"), ("l3", "of_product", "p2"), ("l4", "of_product", "p1"),
              ("p1", "in_collection", "s1"), ("p1", "in_collection", "s2"), ("p2", "in_collection", "s1"),
              ("o1", "from_client", "c1"), ("o2", "from_client", "c2"), ("o3", "from_client", "c2"),
              ("c1", "lives_in", "t1"), ("c1", "born_in", "t2"), ("c2", "lives_in", "t2")]
    return PropertyGraph(nodes=nodes, edges=[
        PropertyEdge(edge_id=f"{source}-{kind}-{target}", source_id=source, target_id=target, type=kind) for source, kind, target in joined])


def term(name: str, kind: str, of: str, value: str = "", **more: Any) -> BusinessTerm:
    return BusinessTerm(name=name, kind=kind, of=of, value=value, **{"meaning": f"what {name} means", "owner": "Sales", **more})


TERMS = (
    term("takings", "measure", "Line", "price * pieces", total="sum", unit="EUR", synonyms=("revenue",)),
    term("orders", "measure", "Order"),
    term("dear lines", "measure", "Line", where="price >= 4"),
    term("price per piece", "measure", "Line", "price / pieces", total="highest"),
    term("price", "dimension", "Line", "price"),
    term("product", "dimension", "Product", "name", synonyms=("article",)),
    term("client", "dimension", "Client"),
    term("year", "dimension", "Order", "day", part="year"),
    term("paid", "dimension", "Order", "paid"),
    term("home town", "dimension", "Town", "name", via=("lives_in",)),
)


@pytest.fixture(scope="module")
def layer() -> BusinessSemanticLayer:
    return BusinessSemanticLayer(shop(), TERMS)


# --------------------------------------------------------------------------- answers
@pytest.mark.parametrize(("asked", "rows"), [
    ("takings", [(31.0,)]),
    ("Revenue by ARTICLE", [("Ink", 16.0), (None, 9.0), ("Pen", 6.0)]),
    ("takings by year", [("2023", 9.0), ("2024", 22.0)]),
    ("takings by year top 1", [("2024", 22.0)]),
    ("takings top 1 where paid = true by year", [("2024", 12.0)]),
    ("takings by product bottom 1", [("Pen", 6.0)]),
    ("takings where product = pen", [(6.0,)]),
    ("takings where product != 'Pen'", [(16.0,)]),
    ("takings by product where year >= 2024 and paid = true", [("Ink", 12.0)]),
    ("dear lines by product", [("Ink", 2), (None, 1)]),
    ("dear lines where price < 5", [(2,)]),
    ("price per piece", [(9.0,)]),
    ("price per piece where product = 'Ink' and year = 2024", [(4.0 / 3,)]),
    ("orders by home town", [("Oslo", 2), ("Porto", 1)]),
    ("orders by client", [("Ana Ruiz", 2), ("Ana Ruiz", 1)]),
    ("orders where client = 'ana ruiz'", [(3,)]),
])
def test_a_request_is_answered_from_the_definitions(layer: BusinessSemanticLayer, asked: str, rows: list[Any]) -> None:
    found = layer.ask(asked)
    assert [tuple(pytest.approx(value) if isinstance(value, float) else value for value in row) for row in found.rows] == rows
    assert layer.graph.engine.execute(found.query, found.parameters).rows, "the query is there to be run again"


@pytest.mark.parametrize("measure", ["takings", "orders", "dear lines"])
def test_the_parts_add_up_to_the_whole(layer: BusinessSemanticLayer, measure: str) -> None:
    ((whole,),) = layer.ask(measure).rows
    for name, item in layer.terms.items():
        if item.kind == "dimension":
            try:
                rows = layer.ask(f"{measure} by {name}").rows
            except TermError as refused:
                assert "more than once" in str(refused)
                continue
            assert sum(row[-1] for row in rows) == pytest.approx(whole), name


@pytest.mark.parametrize(("asked", "told"), [
    ("profit", "'profit' is not defined; there is dear lines, orders, price per piece, takings"),
    ("product", "'product' is a dimension, and a measure is needed here"),
    ("takings by orders", "'orders' is a measure, and a dimension is needed here"),
    ("orders by product", "one Order can have several Line (in_order)"),
    ("takings where product = Pens", "no product is 'Pens'; the closest are 'Pen' (Product.name)"),
    ("takings where client = Bob", "no client is called 'Bob'"),
    ("takings where client > 'Ana Ruiz'", "client can only be = or != a name"),
    ("takings where price = cheap", "price is a number, not 'cheap'"),
    ("takings where paid = maybe", "paid is true or false"),
    ("takings by", "expected a dimension after 'by'"),
    ("takings top none", "'top' needs a number"),
    ("takings where product", "needs a comparison"),
    ("takings by year by product", "did not expect 'by'; a request is: measure by dimensions where conditions top number"),
    ("takings by 'product", "cannot read"),
    ("", "expected the name of a measure"),
])
def test_a_request_that_cannot_be_met_says_why(layer: BusinessSemanticLayer, asked: str, told: str) -> None:
    with pytest.raises(TermError) as refused:
        layer.ask(asked)
    assert told in str(refused.value)


def test_a_value_cannot_become_part_of_the_query(layer: BusinessSemanticLayer) -> None:
    attack = "x' OR true RETURN m //"
    found = layer.ask(Request("takings", where=(Condition("year", "=", attack),)))
    assert attack not in found.query and found.parameters == {"v0": attack} and found.rows == ((None,),)


def test_a_request_reads_the_same_after_it_is_written_out() -> None:
    for text in ("takings", "takings by year, product where product = 'Rock and Roll' and year >= '2024' bottom 3"):
        assert str(Request.parse(text)) == text and Request.parse(str(Request.parse(text))) == Request.parse(text)
    assert conditions(r"a = 'it\'s'") == conditions(str(Condition("a", "=", "it's"))) == (Condition("a", "=", "it's"),)


# --------------------------------------------------------------------------- definitions
@pytest.mark.parametrize(("wrong", "told"), [
    (term("takings", "measure", "Order"), "'takings' already means 'what takings means'"),
    (term("sales", "measure", "Order", synonyms=("REVENUE",)), "'REVENUE' already means 'what takings means'"),
    (term("x", "measure", "Basket"), "the graph has no type 'Basket'"),
    (term("x", "dimension", "Product", "colour"), "Product has no property 'colour'; it has name"),
    (term("x", "measure", "Order", "day", total="sum"), "Order.day holds text, which cannot be calculated with"),
    (term("x", "measure", "Line", "price ** 2", total="sum"), "may only have properties, numbers"),
    (term("x", "measure", "Line", "__import__('os')", total="sum"), "Line has no property '__import__'"),
    (term("x", "measure", "Line", "price *", total="sum"), "cannot read the calculation"),
    (term("x", "dimension", "Product", "name", part="year"), "does not hold dates"),
    (term("x", "dimension", "Product", "tags"), "holds lists"),
    (term("x", "measure", "Line", where="colour = red"), "'colour' is not defined"),
])
def test_a_definition_that_does_not_fit_is_refused_and_changes_nothing(layer: BusinessSemanticLayer, wrong: BusinessTerm, told: str) -> None:
    before = dict(layer.terms)
    with pytest.raises(TermError) as refused:
        layer.register([term("spare", "dimension", "Town", "name"), wrong])
    assert told in str(refused.value) and layer.terms == before
    with pytest.raises(TermError):
        layer.resolve("spare")


def test_two_ways_to_a_dimension_must_be_settled_by_the_definition() -> None:
    open_question = BusinessSemanticLayer(shop(), [term("orders", "measure", "Order"), term("town", "dimension", "Town", "name")])
    with pytest.raises(TermError, match=r"in several ways \(from_client/born_in or from_client/lives_in\)"):
        open_question.ask("orders by town")


@pytest.mark.parametrize("wrong", [
    {"name": "sales by year"}, {"name": "a,b"}, {"kind": "measure", "value": "price"}, {"kind": "measure", "total": "sum"},
    {"unit": "EUR"}, {"part": "year", "value": ""}, {"meaning": ""}, {"kind": "measure", "via": ("x",)}])
def test_a_definition_that_contradicts_itself_is_refused(wrong: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        BusinessTerm.model_validate({"name": "x", "kind": "dimension", "meaning": "x", "of": "Line", **wrong})


def test_every_term_resolves_to_data_with_its_source(layer: BusinessSemanticLayer) -> None:
    for name in layer.terms:
        found = layer.resolve(name)
        assert found.sources and layer.graph.engine.execute(found.query, {"v0": 4.0} if "$v0" in found.query else {}).rows
    assert layer.resolve("revenue").sources == ("sqlite:///srv/private/shop.db#Line",)
    assert layer.ask("takings by product").sources == ("sqlite:///srv/private/shop.db#Line", "sqlite:///srv/private/shop.db#Product")
    assert not layer.gaps()
    unowned = BusinessSemanticLayer(shop(), [term("orders", "measure", "Order", owner="")])
    assert unowned.gaps() == ["orders has no owner"]


def test_terms_over_a_graph_the_pipeline_built_name_the_file_and_agree_with_it(tmp_path: Path) -> None:
    (tmp_path / "sales.csv").write_text("sale_id,region,amount\n1,North,10.5\n2,South,4\n3,North,2\n", encoding="utf-8")
    graph = construct_kg(tmp_path / "sales.csv", source_type="csv").property_graph
    kinds = BusinessSemanticLayer(graph).graph.schema.fields
    (kind,) = [name for name, fields in kinds.items() if any(item.name == "amount" for item in fields)]
    built = BusinessSemanticLayer(graph, [term("sold", "measure", kind, "amount", total="sum")])
    assert built.ask("sold").rows == ((16.5,),) and "sales.csv" in built.ask("sold").sources[0]


def test_the_example_terms_can_be_read() -> None:
    names = [item.name for item in read_terms(ROOT / "examples/semantic_layer/music_shop.yaml")]
    assert "revenue" in names and len(names) == len(set(names))


# --------------------------------------------------------------------------- policies
OPEN = Rule(rule_id="open", effect="permit", actions=("read",), targets=("*",))
PRIVATE = Rule(rule_id="names", effect="prohibit", targets=("property:Client.lastName",), roles=("agent",), why="names stay with the shop")
AGENT = Principal("bot", ("agent",))


def guarded(*rules: Rule) -> BusinessSemanticLayer:
    return BusinessSemanticLayer(shop(), TERMS, guard=PolicyGuard([Policy(policy_id="shop", version="3", rules=rules)]))


def test_a_term_is_no_way_around_a_rule_about_its_data() -> None:
    held = guarded(OPEN, PRIVATE)
    for asked in ("orders by client", "takings where client = 'Ana Ruiz'", "takings where client = 'Nobody'"):
        with pytest.raises(NotPermitted, match="bot may not read property:Client.lastName: names stay with the shop") as refused:
            held.ask(asked, AGENT)
        assert "Ana" not in str(refused.value)
    found = held.ask("orders by home town", AGENT)
    assert found.rows and found.decision and found.decision.effect == "permit"
    assert held.ask("orders by client", Principal("Mia", ("sales",))).rows
    assert [item.name for item in held.open_to(AGENT)] == [item.name for item in TERMS if item.name != "client"]
    assert [rule.rule_id for _, rule in held.policies("client")] == ["open", "names"]
    outcomes = [record["body"]["effect"] for record in held.guard.log.records("decision")] if held.guard else []
    assert outcomes == ["prohibit"] * 3 + ["permit"] * 2, "looking up what is open is no decision"


def test_without_a_permission_nothing_is_answered() -> None:
    with pytest.raises(NotPermitted, match="anonymous may not read term:orders: no rule permits it"):
        guarded().ask("orders")
    only_the_term = guarded(Rule(rule_id="r", effect="permit", targets=("term:*",)))
    with pytest.raises(NotPermitted, match="type:Order"):
        only_the_term.ask("orders", AGENT)


# --------------------------------------------------------------------------- questions in plain words
@pytest.fixture
def answering() -> Iterator[Any]:
    def made(*replies: str, held: BusinessSemanticLayer | None = None, **more: Any) -> SemanticLayerAnswerer:
        return SemanticLayerAnswerer(held or BusinessSemanticLayer(shop(), TERMS), scripted_llm(sequence_reply(replies)), **more)

    yield made


def test_a_question_becomes_a_request_and_what_is_wrong_goes_back(answering: Any) -> None:
    asking = answering("takings by article top 1", "takings by colour", "takings by product top 1")
    assert isinstance(asking, QuestionAnswerer)
    found = asking.answer("Which article earns most?")
    assert (found.status, found.rows, found.attempts[-1].query) == ("answered", (("Ink", 16.0),), "takings by article top 1") and found.query
    found = asking.answer("Which product earns most?")
    assert found.rows == (("Ink", 16.0),) and "'colour' is not defined" in found.attempts[0].problem
    prompt = question(asking.llm.implementation.calls[-1][0])
    assert "takings by colour" in prompt and "is not defined" in prompt


@pytest.mark.parametrize(("asked", "reply", "doubt"), [
    ("How much did we take for Pen in Oslo?", "takings where product = 'Pen'", "the question names 'Oslo', which the request does not use"),
    ("Which article earns least?", "takings by product top 1", "the question asks for 'least', which is \"bottom\", not \"top\""),
    ("How much did we take with 4.0?", "takings where price = 4.0", ""),
    ("What did we take per article?", "takings by product top 1", "the question does not ask for only 1; leave out 'top 1'"),
    ("What are the two biggest articles?", "takings by product top 2", ""),
])
def test_a_request_that_works_but_seems_wrong_goes_back_once_and_keeps_its_warning(answering: Any, asked: str, reply: str, doubt: str) -> None:
    sure = answering(reply, reply)
    found = sure.answer(asked)
    assert found.status == "answered" and found.reason == doubt and len(sure.llm.implementation.calls) == (2 if doubt else 1)
    if doubt:
        assert "send it again unchanged" in question(sure.llm.implementation.calls[1][0])


def test_a_name_that_stands_for_two_things_is_pointed_out(answering: Any) -> None:
    graph = shop()
    graph.nodes.append(PropertyNode(node_id="s3", labels=["Entity", "Collection"], properties={"name": "Pen"}))
    held = BusinessSemanticLayer(graph, [*TERMS, term("collection", "dimension", "Collection", "name"), term("collections", "measure", "Collection")])
    reply = "collections where collection = 'Pen'"
    assert answering(reply, reply, held=held).answer("How many are there of Pen?").reason == (
        "'Pen' may be collection or product, and the question does not say which")
    assert answering(reply, held=held).answer("How many are there of the collection Pen?").reason == ""


def test_a_total_does_not_show_how_a_computer_adds() -> None:
    lines = [PropertyNode(node_id=f"l{n}", labels=["Entity", "Line"], properties={"price": price}) for n, price in enumerate((0.1, 0.2))]
    held = BusinessSemanticLayer(PropertyGraph(nodes=lines, edges=[]), [term("takings", "measure", "Line", "price", total="sum")])
    assert held.ask("takings").rows == ((0.3,),)  # a computer adds 0.1 and 0.2 up to 0.30000000000000004


def test_the_example_policy_hides_customers_from_agents_but_not_from_support() -> None:
    policy = Policy.from_yaml(ROOT / "examples/semantic_layer/policy.yaml")
    guard = PolicyGuard([policy])
    email, birthday = ["property:Customer.Email"], ["property:Employee.BirthDate"]
    agent, support = Principal("a", ("agent",)), Principal("s", ("support",))
    assert guard.check(agent, "read", email).effect == "prohibit" and guard.check(support, "read", email).effect == "permit"
    assert {guard.check(who, "read", birthday).effect for who in (agent, support)} == {"prohibit"}
    assert guard.check(support, "write", ["type:Customer"]).effect == "prohibit"


def test_what_no_term_covers_is_not_answered(answering: Any) -> None:
    assert answering("NONE").answer("Who owns the shop?").status == "unanswerable"
    stubborn = answering(*["profit"] * 5)
    assert stubborn.answer("What is the profit?").status == "failed" and len(stubborn.llm.implementation.calls) == 2
    with pytest.raises(ValueError, match="max_attempts"):
        answering(max_attempts=0)


def test_the_model_sees_and_gets_only_what_the_asker_may(answering: Any) -> None:
    asking = answering("orders by client", held=guarded(OPEN, PRIVATE), principal=AGENT)
    found = asking.answer("How many orders did Ruiz place for a pen?")
    assert found.status == "failed" and "may not read" in found.reason and not found.rows
    prompt = question(asking.llm.implementation.calls[0][0])
    assert "'Pen' is a product" in prompt and "client" not in prompt and "'Ruiz'" not in prompt


# --------------------------------------------------------------------------- the published catalogue
def test_the_catalogue_names_every_source_term_and_rule_and_no_server_path() -> None:
    held = guarded(OPEN, PRIVATE)
    text = DcatCatalogue(publisher="The shop", licences={"sqlite:///srv/private/shop.db#Line": "https://example.org/licence"}).write(held, "Shop")
    graph = Graph().parse(data=text, format="turtle")
    assert "private/" not in text and "srv" not in text and "ruiz" not in text.casefold()
    datasets = set(graph.subjects(RDF.type, DCAT.Dataset))
    assert len(datasets) == 6 and set(graph.objects(None, DCAT.dataset)) == datasets
    assert {str(label) for label in graph.objects(None, SKOS.prefLabel)} == set(held.terms)
    for concept in graph.subjects(RDF.type, SKOS.Concept):
        assert set(graph.objects(concept, PROV.wasDerivedFrom)) <= datasets and (concept, SKOS.definition, None) in graph
    assert len(set(graph.objects(None, ODRL2.permission))) == len(set(graph.objects(None, ODRL2.prohibition))) == 1
    assert (None, DCTERMS.title, Literal("shop.db#Line")) in graph and len(list(graph.objects(None, DCTERMS.license))) == 1


def test_the_layer_is_registered_behind_its_port(layer: BusinessSemanticLayer) -> None:
    assert [spec.name for spec in discover().by_role("semantic_layer")] == [layer.name] and isinstance(layer, SemanticLayer)
