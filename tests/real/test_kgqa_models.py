"""Real tier: a real language model answers questions over a small graph, in both query languages."""

from __future__ import annotations

from typing import Any

import pytest

from knowledge_graphs.capabilities.graph_query.knowledge import QueryableGraph
from knowledge_graphs.capabilities.graphrag.index import KnowledgeIndex
from knowledge_graphs.capabilities.graphrag.retrievers import NeighbourhoodRetriever
from knowledge_graphs.capabilities.kgqa.retrieval import RetrievalAnswerer
from knowledge_graphs.capabilities.kgqa.text_to_query import TextToQueryAnswerer
from tests.capabilities.test_kgqa_contract import music


@pytest.mark.parametrize("language", ["cypher", "sparql"])
def test_a_model_writes_queries_that_answer(language: Any, ollama_llm) -> None:
    answering = TextToQueryAnswerer(QueryableGraph.of(music(), language), ollama_llm)
    found = answering.answer("Which albums have the artist Queen?")
    assert found.status == "answered" and found.query
    assert answering.graph.engine.execute(found.query).rows == found.rows
    assert set(found.rows) == {("Jazz",), ("The Game",)} or found.reason, "a small model may be wrong, but not unnoticed"


def test_a_name_the_graph_does_not_know_is_not_answered(ollama_llm) -> None:
    found = TextToQueryAnswerer(QueryableGraph.of(music()), ollama_llm).answer("Which albums have the artist Zorblatt?")
    assert found.status != "answered" and found.reason


def test_a_model_reads_the_answer_and_its_source_is_named(ollama_llm) -> None:
    index = KnowledgeIndex(music())
    answering = RetrievalAnswerer(NeighbourhoodRetriever(index), ollama_llm)
    found = answering.answer("Who is the artist of the album Arrival?")
    assert found.rows == (("Abba",),)
    assert "Arrival has artist Abba" in [index.facts[item].sentence() for item in found.evidence]
    assert answering.answer("What is the shoe size of the artist Abba?").status != "answered"
