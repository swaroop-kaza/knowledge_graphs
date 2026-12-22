"""Real tier: GraphRAG with the real encoder and a real language model."""

from __future__ import annotations

import pytest

from knowledge_graphs.capabilities.graphrag.communities import CommunityRetriever, unsupported
from knowledge_graphs.capabilities.graphrag.index import KnowledgeIndex
from knowledge_graphs.capabilities.graphrag.port import GraphRetriever, Passage
from knowledge_graphs.capabilities.graphrag.retrievers import (
    HybridRetriever,
    NeighbourhoodRetriever,
    PageRankRetriever,
    PassageRetriever,
)
from tests.capabilities.test_graphrag_contract import TEXTS, small_graph


@pytest.fixture(scope="module")
def index() -> KnowledgeIndex:
    """The contract tier's small graph, with all-MiniLM-L6-v2 in place of its word counts."""

    return KnowledgeIndex(small_graph(), [Passage(key, text, key, 0, len(text)) for key, text in TEXTS.items()])


def test_meaning_is_matched_without_a_shared_word(index: KnowledgeIndex) -> None:
    best = PassageRetriever(index, max_passages=1).retrieve("At what time can people eat?")
    assert [passage.passage_id for passage in best.passages] == ["p7"], "'Lunch is served at noon'"


@pytest.mark.parametrize("retriever", [NeighbourhoodRetriever, PageRankRetriever, HybridRetriever])
def test_the_graph_leads_to_what_the_question_does_not_name(retriever: type[GraphRetriever], index: KnowledgeIndex) -> None:
    found = retriever(index).retrieve("Which system does the team of Ada Lovelace own?")
    assert "ada lovelace" in found.seeds
    assert "Search Team owns Ranking API" in [fact.sentence() for fact in found.facts]


def test_a_real_summary_is_kept_only_when_the_facts_support_it(index: KnowledgeIndex, ollama_llm) -> None:
    summaries = CommunityRetriever(index, llm=ollama_llm, min_entities=2).summaries
    assert summaries
    for summary in summaries.values():
        facts = "\n".join(index.facts[item].sentence() for item in summary.fact_ids)
        assert summary.text and not unsupported(summary.text, facts)
