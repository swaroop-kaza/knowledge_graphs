"""Contract tier: every retriever returns only what the index holds, the same way every time, and within its limits.

The encoder here counts words, so a "meaning" is the words two texts share. That is enough
to test what the retrievers do with an encoder; ``tests/real/test_graphrag_models.py`` runs
them with the real one.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any
from zlib import crc32

import numpy as np
import pytest

from knowledge_graphs.capabilities.document_ingestion.chunking import SentenceChunker
from knowledge_graphs.capabilities.graphrag.communities import CommunityRetriever, unsupported
from knowledge_graphs.capabilities.graphrag.context import (
    FactStyle,
    estimated_tokens,
    write_context,
)
from knowledge_graphs.capabilities.graphrag.index import KnowledgeIndex, fused, in_words
from knowledge_graphs.capabilities.graphrag.port import GraphRetriever, Passage
from knowledge_graphs.capabilities.graphrag.retrievers import (
    HybridRetriever,
    NeighbourhoodRetriever,
    PageRankRetriever,
    PassageRetriever,
)
from knowledge_graphs.core import discover
from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode
from knowledge_graphs.domain.models import SourceRecord
from knowledge_graphs.llm.testing import scripted_llm

TEXTS = {
    "p1": "Ada Lovelace leads the Search Team.",
    "p2": "The Search Team owns the Ranking API.",
    "p3": "The Ranking API depends on the Feature Store.",
    "p4": "The Feature Store keeps its rows in Cassandra.",
    "p5": "Grace Hopper leads the Billing Team.",
    "p6": "The Billing Team owns the Invoice Service.",
    "p7": "Lunch is served at noon, and the team owns its own leads.",
}
RELATIONS = [
    ("Ada Lovelace", "LEADS", "Search Team", "p1"), ("Search Team", "OWNS", "Ranking API", "p2"),
    ("Ranking API", "DEPENDS_ON", "Feature Store", "p3"), ("Feature Store", "STORED_IN", "Cassandra", "p4"),
    ("Grace Hopper", "LEADS", "Billing Team", "p5"), ("Billing Team", "OWNS", "Invoice Service", "p6"),
]
TWO_STEPS_AWAY = "What does the system of Ada Lovelace need?"
RETRIEVERS = {spec.name: spec.factory for spec in discover().by_role("graph_retriever")}


class WordCounts:
    """A vector per text with a place per word: equal words, equal places."""

    def __init__(self) -> None:
        self.encoded: list[str] = []

    def encode(self, texts: list[str]) -> Any:
        self.encoded += texts
        vectors = np.zeros((len(texts), 512))
        for row, text in enumerate(texts):
            for word in in_words(text).split():
                vectors[row, crc32(word.encode()) % 512] += 1
        return vectors


def evidence(passage: str) -> dict[str, Any]:
    return {"evidence_support": [{"source_id": passage, "location": {"kind": "span", "start": 0, "end": 5}}]}


def small_graph() -> PropertyGraph:
    names = dict.fromkeys(name for source, _, target, _ in RELATIONS for name in (source, target))
    nodes = [PropertyNode(node_id=name.casefold(), labels=["Entity", "Thing"], properties={"name": name}) for name in names]
    nodes[0].properties["born"] = 1815
    nodes.append(PropertyNode(node_id="mention-1", labels=["Entity", "Mention"], properties={"name": "Ada Lovelace"}))
    edges = [PropertyEdge(edge_id=f"{source}-{kind}", source_id=source.casefold(), target_id=target.casefold(), type=kind,
                          properties=evidence(passage)) for source, kind, target, passage in RELATIONS]
    return PropertyGraph(nodes=nodes, edges=edges)


def small_index(**changes: Any) -> KnowledgeIndex:
    passages = [Passage(key, text, key, 0, len(text)) for key, text in TEXTS.items()]
    return KnowledgeIndex(changes.get("graph", small_graph()), changes.get("passages", passages), encoder=WordCounts())


def named(*names: str, kind: str = "Thing") -> PropertyGraph:
    return PropertyGraph(nodes=[PropertyNode(node_id=f"{place}:{name}", labels=["Entity", kind], properties={"name": name})
                                for place, name in enumerate(names)])


# --------------------------------------------------------------------------- every retriever
@pytest.mark.parametrize("name", sorted(RETRIEVERS))
def test_every_retriever_selects_from_the_index_and_repeats_itself(name: str) -> None:
    index = small_index()
    retriever = RETRIEVERS[name](index)
    assert isinstance(retriever, GraphRetriever) and retriever.name == name
    for question in (TWO_STEPS_AWAY, "Who leads the billing team?", "Is there a café in Zürich?"):
        found = retriever.retrieve(question)
        assert (found.question, found.retriever) == (question, name)
        assert all(index.facts[fact.fact_id] is fact for fact in found.facts)
        assert all(index.passages[passage.passage_id] is passage for passage in found.passages)
        assert {item for summary in found.summaries for item in summary.fact_ids} <= set(index.facts)
        assert set(found.seeds) <= set(index.names)
        ids = [item.fact_id for item in found.facts] + [item.passage_id for item in found.passages]
        ids += [item.summary_id for item in found.summaries]
        assert set(ids) == set(found.scores) and len(ids) == len(set(ids))
        for kind in (found.facts, found.passages, found.summaries):
            scores = [found.scores[getattr(item, next(iter(type(item).__slots__)))] for item in kind]
            assert scores == sorted(scores, reverse=True), "each list is best first"
        assert RETRIEVERS[name](small_index()).retrieve(question) == found


@pytest.mark.parametrize("name", sorted(RETRIEVERS))
def test_every_retriever_answers_over_nothing_with_nothing(name: str) -> None:
    found = RETRIEVERS[name](small_index(graph=PropertyGraph(), passages=[])).retrieve("Anything?")
    assert not (found.facts or found.passages or found.summaries or found.seeds)


def test_the_control_never_uses_the_graph() -> None:
    with_graph, without = small_index(), small_index(graph=PropertyGraph())
    assert PassageRetriever(with_graph).retrieve(TWO_STEPS_AWAY) == PassageRetriever(without).retrieve(TWO_STEPS_AWAY)


@pytest.mark.parametrize("retriever", [NeighbourhoodRetriever, PageRankRetriever, HybridRetriever])
def test_following_links_finds_the_passage_that_shares_no_words_with_the_question(
    retriever: Callable[..., GraphRetriever],
) -> None:
    index, question = small_index(), "Ada Lovelace?"
    texts = {passage.passage_id for passage in retriever(index, max_passages=3).retrieve(question).passages}
    assert {"p1", "p2"} <= texts
    plain = PassageRetriever(index, max_passages=1).retrieve(question)
    assert [passage.passage_id for passage in plain.passages] == ["p1"], "p2 does not name her"


# --------------------------------------------------------------------------- finding the entities
def test_the_longest_name_wins_and_signs_belong_to_the_name() -> None:
    index = small_index(graph=named("Feature Store", "Feature Store API", "C", "C++"), passages=[])
    assert set(index.named_in("Who runs the feature store api?")) == {"1:Feature Store API"}
    assert set(index.named_in("Is it written in C++?")) == {"3:C++"}
    assert set(index.named_in("Is it written in C?")) == {"2:C"}


def test_a_shared_or_ordinary_looking_name_counts_less() -> None:
    index = small_index(graph=named("Paris", "Paris", "One", "Texas"), passages=[Passage("a", "No one came.", "a")])
    assert index.named_in("Paris, Texas") == {"0:Paris": 0.5, "1:Paris": 0.5, "3:Texas": 1.0}
    assert index.named_in("which one?") == {"2:One": 0.5}
    assert index.passages_of["2:One"] == (), "the word 'one' in a passage is not the album"


def test_a_question_that_names_nothing_starts_from_the_closest_entities() -> None:
    index = small_index()
    assert index.seeds("the ranking system")[0][0] == "ranking api"


def test_records_of_how_the_graph_was_made_are_not_retrieved() -> None:
    index = small_index()
    assert "mention-1" not in index.names
    assert {fact.predicate for fact in index.facts.values()} == {"leads", "owns", "depends on", "stored in", "born"}


# --------------------------------------------------------------------------- evidence
def test_a_statement_leads_to_the_passage_it_was_read_from() -> None:
    document = "Ada leads Search. Grace leads Billing. " + "Nothing else happened that day. " * 3
    source = SourceRecord.from_text(document, source_name="memory://notes")
    pieces = [Passage.from_source(piece) for piece in SentenceChunker(max_words=7, overlap=0).preprocess(source)]
    assert len(pieces) > 1 and all(document[piece.start : piece.end] == piece.text for piece in pieces)
    where = document.index("Grace leads Billing")
    graph = named("Grace", "Billing")
    span = {"source_id": source.source_id, "location": {"kind": "span", "start": where, "end": where + 19}}
    graph.edges.append(PropertyEdge(edge_id="e", source_id="0:Grace", target_id="1:Billing", type="LEADS",
                                    properties={"evidence_support": [span]}))
    (fact,) = KnowledgeIndex(graph, pieces, encoder=WordCounts()).facts.values()
    assert fact.passages and all("Grace" in piece.text for piece in pieces if piece.passage_id in fact.passages)


# --------------------------------------------------------------------------- limits
def test_a_crowded_entity_does_not_bring_in_the_whole_graph() -> None:
    nodes = [PropertyNode(node_id="hub", labels=["Genre"], properties={"name": "Rock"})]
    nodes += [PropertyNode(node_id=f"n{n}", labels=["Track"], properties={"name": f"Song {n}"}) for n in range(300)]
    edges = [PropertyEdge(edge_id=f"e{n}", source_id=f"n{n}", target_id="hub", type="HAS_GENRE") for n in range(300)]
    encoder = WordCounts()
    index = KnowledgeIndex(PropertyGraph(nodes=nodes, edges=edges), encoder=encoder)
    found = NeighbourhoodRetriever(index, max_candidates=50, max_facts=7).retrieve("Which songs are Rock?")
    assert len(found.facts) == 7 and len(encoder.encoded) <= 51
    with pytest.raises(ValueError, match="depth"):
        NeighbourhoodRetriever(index, depth=0)


def test_each_text_is_encoded_once() -> None:
    index = small_index()
    retriever = PassageRetriever(index)
    retriever.retrieve("one question")
    retriever.retrieve("another question")
    assert len(index._encoder.encoded) == len(TEXTS) + 2  # type: ignore[union-attr]


def test_rankings_are_joined_by_place_alone() -> None:
    assert [key for key, _ in fused([[("a", 9.0), ("b", 8.0)], [("b", 0.2), ("c", 0.1)]])] == ["b", "a", "c"]


# --------------------------------------------------------------------------- summaries
def test_without_a_model_a_summary_lists_the_facts_of_one_linked_group() -> None:
    index = small_index()
    summaries = CommunityRetriever(index, min_entities=2).summaries.values()
    assert summaries and all(summary.written_by == "facts" for summary in summaries)
    for summary in summaries:
        ends = {index.facts[item].object_id for item in summary.fact_ids} - {None}
        assert ends <= set(summary.entity_ids)
        assert all(index.facts[item].sentence() in summary.text for item in summary.fact_ids)
    found = CommunityRetriever(index, min_entities=2, max_summaries=1).retrieve("Grace Hopper leads billing")
    assert "Billing Team" in found.summaries[0].text


@pytest.mark.parametrize(("reply", "used"), [
    ("Grace Hopper leads the Billing Team, which owns the Invoice Service.", True),
    ("Grace Hopper leads the Billing Team in Berlin.", False),
    ("The Billing Team owns 12 services.", False),
    ("NONE", False),
])
def test_a_model_s_summary_is_used_only_when_its_names_and_numbers_are_in_the_facts(reply: str, used: bool) -> None:
    index = small_index(graph=PropertyGraph(nodes=[node for node in small_graph().nodes if node.node_id in
                                                   ("grace hopper", "billing team", "invoice service")],
                                            edges=small_graph().edges[4:]))
    (summary,) = CommunityRetriever(index, llm=scripted_llm(lambda _messages: reply)).summaries.values()
    assert (summary.text == reply) is used
    assert summary.written_by == ("offline-model" if used else "facts")


def test_unsupported_words_are_names_and_numbers_only() -> None:
    facts = "Ada Lovelace leads Search 1,200"
    assert unsupported("They work together. Ada Lovelace's team handles 1,200 things", facts) == set()
    assert unsupported("Ada Lovelace moved to Rome in 1843", facts) == {"Rome", "1843"}
    dated = "Ada Lovelace birth date 1815-12-10T00:00:00"
    assert unsupported("Lovelace was born on 1815-12-10, so in 1815", dated) == set()
    assert unsupported("Lovelace was born on 1815-12-11", dated) == {"1815-12-11"}


# --------------------------------------------------------------------------- the text a prompt gets
@pytest.mark.parametrize("style", FactStyle.__args__)  # type: ignore[attr-defined]
@pytest.mark.parametrize("budget", [0, 12, 60, 5000])
def test_a_context_never_exceeds_its_budget_and_every_number_in_it_leads_to_an_item(style: Any, budget: int) -> None:
    index = small_index()
    context = HybridRetriever(index).retrieve(TWO_STEPS_AWAY)
    written = write_context(context, style=style, max_tokens=budget)
    assert written.tokens == estimated_tokens(written.text) <= budget
    assert len(written.citations) + written.left_out == len(context.facts) + len(context.passages)
    assert list(written.citations) == list(range(1, len(written.citations) + 1))
    assert set(written.citations.values()) <= {*index.facts, *index.passages}
    for number, item in written.citations.items():
        text = index.passages[item].text if item in index.passages else index.facts[item].object
        assert text in written.text and (f"[{number}]" in written.text or f'"n": {number},' in written.text)
    if budget == 5000:
        assert written.left_out == 0


def test_an_item_that_does_not_fit_makes_room_for_a_shorter_one() -> None:
    index = small_index(graph=PropertyGraph(), passages=[Passage("long", "word " * 200, "long"), Passage("short", "word", "short")])
    written = write_context(PassageRetriever(index).retrieve("word"), max_tokens=20)
    assert list(written.citations.values()) == ["short"] and written.left_out == 1


def test_the_same_facts_in_four_styles() -> None:
    index = small_index(passages=[])
    context = NeighbourhoodRetriever(index, depth=1).retrieve("Ada Lovelace")
    texts = {style: write_context(context, style=style).text for style in ("triples", "table", "sentences", "json")}
    assert "(Ada Lovelace, leads, Search Team)" in texts["triples"]
    assert "Ada Lovelace leads Search Team." in texts["sentences"]
    assert texts["table"].count("Ada Lovelace") == 1 and "leads Search Team [" in texts["table"]
    assert {"subject": "Ada Lovelace", "predicate": "born", "object": "1815"}.items() <= max(
        json.loads(texts["json"].partition("\n")[2]), key=lambda row: row["predicate"] == "born").items()
    with pytest.raises(ValueError, match="style"):
        write_context(context, style="xml")  # type: ignore[arg-type]
