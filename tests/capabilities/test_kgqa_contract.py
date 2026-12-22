"""Contract tier: every question answerer shows what its answer rests on, or says that it has none.

The model here follows a script, which is what makes its mistakes repeatable: each test gives
it a wrong reply and checks what becomes of it. ``tests/real/test_kgqa_models.py`` asks a real one.
"""

from __future__ import annotations

from typing import Any

import pytest

from knowledge_graphs.capabilities.graph_query.knowledge import QueryableGraph
from knowledge_graphs.capabilities.graphrag.port import Context, Fact, Passage
from knowledge_graphs.capabilities.kgqa.port import Answer, QuestionAnswerer
from knowledge_graphs.capabilities.kgqa.retrieval import RetrievalAnswerer
from knowledge_graphs.capabilities.kgqa.text_to_query import TextToQueryAnswerer
from knowledge_graphs.capabilities.semantic_layer_governance.questions import SemanticLayerAnswerer
from knowledge_graphs.capabilities.semantic_layer_governance.terms import BusinessSemanticLayer
from knowledge_graphs.core import discover
from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode
from knowledge_graphs.llm.testing import (
    by_task,
    question,
    scripted_llm,
    sequence_reply,
)

RIGHT = "MATCH (a:Album)-[:has_artist]->(r:Artist) WHERE r.Name = 'Queen' RETURN a.Title ORDER BY a.Title"
SPARQL = ("PREFIX kg: <urn:kg:schema:>\nSELECT ?t WHERE { ?a a kg:Album ; kg:has_artist ?r ; kg:Title ?t . "
          "?r a kg:Artist ; kg:Name 'Queen' } ORDER BY ?t")
ASKED = "Which albums did Queen make?"


def music(**more: int) -> PropertyGraph:
    def node(node_id: str, label: str, **properties: Any) -> PropertyNode:
        return PropertyNode(node_id=node_id, labels=["Entity", label], properties=properties)

    nodes = [node("r1", "Artist", Name="Queen"), node("r2", "Artist", Name="Abba"), node("r3", "Artist", Name="Nobody Yet"),
             node("a1", "Album", Title="Jazz", year=1978), node("a2", "Album", Title="The Game", year=1980),
             node("a3", "Album", Title="Arrival", year=1976), node("c1", "City", name="London")]
    nodes += [node(f"x{n}", f"Kind{n}", name=f"thing {n}") for n in range(more.get("types", 0))]
    edges = [PropertyEdge(edge_id=f"{source}-{kind}", source_id=source, target_id=target, type=kind) for source, kind, target in
             (("a1", "has_artist", "r1"), ("a2", "has_artist", "r1"), ("a3", "has_artist", "r2"), ("r1", "based_in", "c1"))]
    return PropertyGraph(nodes=nodes, edges=edges)


def answerer(*replies: str, language: Any = "cypher", **options: Any) -> TextToQueryAnswerer:
    return TextToQueryAnswerer(QueryableGraph.of(music(), language), scripted_llm(sequence_reply(replies)), **options)


def shown(answering: Any) -> list[str]:
    """The questions the model was asked, in order."""

    return [question(messages) for messages, _ in answering.llm.implementation.calls]


# --------------------------------------------------------------------------- text to query
@pytest.mark.parametrize(("language", "reply"), [
    ("cypher", RIGHT), ("cypher", f"```cypher\n{RIGHT};\n```"), ("sparql", SPARQL), ("sparql", f"```sparql\n{SPARQL}\n```")])
def test_an_answer_comes_with_the_query_that_gave_it(language: str, reply: str) -> None:
    answering = answerer(reply, language=language)
    found = answering.answer(ASKED)
    assert found.status == "answered" and found.rows == (("Jazz",), ("The Game",)) and found.text == "Jazz; The Game"
    assert found.query and answering.graph.engine.execute(found.query).rows == found.rows
    assert [attempt.problem for attempt in found.attempts] == [""] and not found.reason


@pytest.mark.parametrize(("wrong", "told"), [
    ("MATCH (a:Song) RETURN a", "no type 'Song'"),
    ("MATCH (a:Album) RETURN a.name", "Album has no property 'name'"),
    ("MATCH (r:Artist)-[:made]->(a:Album) RETURN a", "joined by (album:Album)-[:has_artist]->(artist:Artist)"),
    ("MATCH (r:Artist {Name: 'Qeen'}) RETURN r", "the closest are 'Queen' (Artist.Name)"),
    ("MATCH (a:Album {Title: 'Queen'}) RETURN a", "it is stored as Artist.Name"),
    ("MATCH (a:Album), (r:Artist {Name: 'Queen'}) RETURN a.Title", "share no variable"),
    ("MATCH (r:Artist {Name: 'Queen'}) DELETE r", "the engine only reads"),
    ("MATCH (a:Album) RETURN a.Title, count(a) AS n WHERE n > 1", "WHERE cannot follow RETURN"),
])
def test_what_is_wrong_goes_back_to_the_model_which_may_then_put_it_right(wrong: str, told: str) -> None:
    answering = answerer(wrong, RIGHT)
    found = answering.answer(ASKED)
    assert found.rows == (("Jazz",), ("The Game",)) and found.query == RIGHT
    assert told in found.attempts[0].problem and found.attempts[1].problem == ""
    first, second = shown(answering)
    assert wrong not in first and wrong in second and told in second


def test_a_link_written_backwards_costs_no_attempt() -> None:
    found = answerer("MATCH (r:Artist {Name: 'Queen'})-[:has_artist]->(a:Album) RETURN count(a)").answer(ASKED)
    assert found.rows == ((2,),) and len(found.attempts) == 1 and found.query and "<-[:has_artist]-" in found.query


def test_an_entity_is_answered_by_its_name() -> None:
    assert answerer("MATCH (a:Album)-[:has_artist]->(r:Artist) WHERE a.Title = 'Jazz' RETURN r").answer("Who made Jazz?").text == "Queen"
    sparql = "PREFIX kg: <urn:kg:schema:> SELECT ?r { ?a kg:has_artist ?r ; kg:Title 'Jazz' }"
    assert answerer(sparql, language="sparql").answer("Who made Jazz?").text == "Queen"


def test_a_question_the_graph_cannot_answer_is_not_answered() -> None:
    found = answerer("NONE").answer("Which label released Jazz?")
    assert (found.status, found.rows, found.query) == ("unanswerable", (), None) and found.reason == found.text != ""
    found = answerer(*["MATCH (r:Artist {Name: 'Elvis'}) RETURN count(r)"] * 3).answer("How many albums did Elvis make?")
    assert found.status == "unanswerable" and "no value 'Elvis'" in found.reason, "0 would be a claim about Elvis"


def test_a_model_that_never_gets_it_right_has_failed_which_says_nothing_about_the_graph() -> None:
    bad = [f"MATCH (a:Album) RETURN a.wrong{n}" for n in range(5)]
    found = answerer(*bad, max_attempts=3).answer(ASKED)
    assert found.status == "failed" and [attempt.query for attempt in found.attempts] == bad[:3]
    stubborn = answerer(*bad[:1] * 5)
    assert stubborn.answer(ASKED).status == "failed" and len(shown(stubborn)) == 2, "the same reply twice ends it"
    with pytest.raises(ValueError, match="max_attempts"):
        answerer(max_attempts=0)


@pytest.mark.parametrize(("query", "rows", "doubt"), [
    ("MATCH (a:Album)-[:has_artist]->(r:Artist {Name: 'Nobody Yet'}) RETURN a.Title", (), "the query finds nothing"),
    ("MATCH (a:Album)-[:has_artist]->(r:Artist {Name: 'Nobody Yet'}) RETURN count(a)", ((0,),), "the query finds nothing"),
    ("MATCH (r:Artist {Name: 'Abba'}) RETURN r", (("Abba",),), "does not mention 'Abba'"),
    ("MATCH (c:City) RETURN c", (("London",),), "names 'Nobody Yet', which the query does not look for"),
])
def test_a_doubtful_answer_is_questioned_once_and_then_says_so(query: str, rows: Any, doubt: str) -> None:
    answering = answerer(query, query)
    found = answering.answer("What did Nobody Yet make?")
    assert found.status == "answered" and found.rows == rows and doubt in found.reason
    assert len(shown(answering)) == 2 and "send it again unchanged" in shown(answering)[1]


def test_the_model_is_shown_only_names_the_graph_has() -> None:
    answering = answerer("NONE")
    answering.answer("Which albums did QUEEN make in London?")
    prompt = shown(answering)[0]
    assert "'Queen' is Artist.Name" in prompt and "'London' is City.name" in prompt and "'Abba' is" not in prompt
    schema, engine = answering.graph.schema, answering.graph.engine
    examples = [line for line in prompt.splitlines() if line.startswith("MATCH")]
    assert len(examples) == 3
    for example in examples:
        assert not schema.problems(example, "cypher")
        engine.execute(example)
    sparql = answerer("NONE", language="sparql")
    for example in sparql._examples.split("\n\n"):
        assert not sparql.graph.schema.problems(example, "sparql")
        sparql.graph.engine.execute(example)


def test_a_large_schema_is_cut_to_the_types_near_the_question() -> None:
    answering = TextToQueryAnswerer(QueryableGraph.of(music(types=40)), scripted_llm(sequence_reply([])), max_types=3)
    shown_types = answering.describe("Which albums did Queen make?")
    assert "Album: " in shown_types and "Artist: " in shown_types and "-[:has_artist]->" in shown_types
    assert sum(line.startswith(("Kind", "City", "Album", "Artist")) for line in shown_types.splitlines()) == 3


# --------------------------------------------------------------------------- reading what was retrieved
class Found:
    """A retriever that always finds the same."""

    name = "found"

    def __init__(self, *facts: Fact, passages: tuple[Passage, ...] = ()) -> None:
        self.facts, self.passages = facts, passages

    def retrieve(self, question: str) -> Context:
        scores = {**{fact.fact_id: 1.0 for fact in self.facts}, **{item.passage_id: 1.0 for item in self.passages}}
        return Context(question, self.name, facts=self.facts, passages=self.passages, scores=scores)


FACTS = (Fact("f1", "a1", "Jazz", "has artist", "Queen", "r1"), Fact("f2", "a2", "The Game", "has artist", "Queen", "r1"))
NOTE = Passage("p1", "Queen recorded Jazz in 1978, in Montreux.", "notes", 0, 41)


def reading(reply: str, *facts: Fact, passages: tuple[Passage, ...] = (NOTE,)) -> RetrievalAnswerer:
    return RetrievalAnswerer(Found(*facts, passages=passages), scripted_llm(by_task({"answer_from_context": reply})))


@pytest.mark.parametrize(("reply", "rows", "evidence"), [
    ("Montreux", (("Montreux",),), ("p1",)),
    ("jazz; The Game.", (("jazz",), ("The Game",)), ("f1", "p1", "f2")),
    ("Montreux;NONE;NONE", (("Montreux",),), ("p1",)),
])
def test_a_read_answer_names_what_it_was_read_from(reply: str, rows: Any, evidence: tuple[str, ...]) -> None:
    found = reading(reply, *FACTS).answer(ASKED)
    assert (found.status, found.rows, found.evidence) == ("answered", rows, evidence)


def test_an_answer_that_is_not_in_the_text_is_refused() -> None:
    for reply in ("Freddie Mercury", "Montreux; Freddie Mercury", "19"):
        found = reading(reply, *FACTS).answer("Who sang?")
        assert found.status == "failed" and not found.rows and "is not in what was retrieved" in found.reason


def test_nothing_retrieved_and_nothing_said_are_both_unanswerable() -> None:
    silent = reading("Queen", passages=())
    assert silent.answer(ASKED).status == "unanswerable" and not shown(silent), "the model is not asked to guess"
    for reply in ("NONE", "NONE;NONE", " ; "):
        assert reading(reply, *FACTS).answer(ASKED).status in ("unanswerable", "failed")


# --------------------------------------------------------------------------- both
def test_every_answerer_is_registered_and_never_raises_for_a_question() -> None:
    made = {"text_to_query_answerer": answerer("NONE"), "retrieval_answerer": reading("NONE", *FACTS),
            "semantic_layer_answerer": SemanticLayerAnswerer(BusinessSemanticLayer(PropertyGraph()), scripted_llm(sequence_reply(["NONE"] * 4)))}
    assert {spec.name for spec in discover().by_role("question_answerer")} == set(made)
    for name, answering in made.items():
        assert isinstance(answering, QuestionAnswerer) and answering.name == name
        for asked in ("", "?", "'); MATCH (n) DETACH DELETE n //", "Ω" * 500):
            found = answering.answer(asked)
            assert found.question == asked and found.status != "answered" and found.reason


def test_a_sum_of_prices_is_written_without_rounding_noise() -> None:
    assert Answer("?", "answered", ((2328.6000000000026, "USD"), (3, None))).text == "2328.6, USD; 3, None"
    assert Answer("?", "answered").text == "none"
