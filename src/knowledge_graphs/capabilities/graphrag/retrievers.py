"""Four ways to find what an index holds about a question.

``passage_retriever`` never looks at the graph. It is the control: a graph is worth its
cost only where the others find what it cannot.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Sequence
from functools import cached_property
from typing import Any

from knowledge_graphs.capabilities.graph_analytics.graph_ml import (
    PageRankConfig,
    pagerank_scores,
    to_networkx_graph,
)
from knowledge_graphs.capabilities.graphrag.index import KnowledgeIndex, Ranking, best, fused
from knowledge_graphs.capabilities.graphrag.port import Context
from knowledge_graphs.core.registry import variant


@variant(
    "graphrag",
    "hybrid_vector_graph",
    name="passage_retriever",
    role="graph_retriever",
    kind="embedding",
    sources=[
        "se5bd06d8713",  # HybridRAG: Integrating Knowledge Graphs and Vector Retrieval Augmented Generation for Efficient I (2024)
        "s72913d22d03",  # HybGRAG: Hybrid Retrieval-Augmented Generation on Textual and Relational Knowledge Bases (2024)
    ],
)
class PassageRetriever:
    """The passages closest in meaning to the question, by vectors alone: plain RAG."""

    name = "passage_retriever"

    def __init__(self, index: KnowledgeIndex, *, max_passages: int = 5) -> None:
        self.index = index
        self.max_passages = max_passages

    def retrieve(self, question: str) -> Context:
        ranked = self.index.closest(question, self.index.passage_texts)[: self.max_passages]
        return _context(self.index, question, self.name, passages=ranked)


@variant(
    "graphrag",
    "local_subgraph_rag",
    name="neighbourhood_retriever",
    role="graph_retriever",
    kind="hybrid",
    sources=[
        "s38db3bf9276",  # KG-Retriever: Efficient Knowledge Indexing for Retrieval-Augmented Large Language Models (2024)
        "s9b7d168fd56",  # Subgraph Retrieval Enhanced Model for Multi-hop Knowledge Base Question Answering (2022)
        "sc7b6a03c804",  # Knowledge Graph-Guided Retrieval Augmented Generation (2025)
    ],
)
class NeighbourhoodRetriever:
    """The facts within ``depth`` steps of the entities a question names, those closest to its meaning first.

    For every further step a fact must be closer in meaning by ``step_cost`` to come first. A
    well-connected entity can bring in most of a graph, so at most ``max_candidates`` facts are
    compared, nearest first. The passages are the ones the chosen facts were read from.
    """

    name = "neighbourhood_retriever"

    def __init__(
        self, index: KnowledgeIndex, *, depth: int = 2, max_facts: int = 20, max_passages: int = 5,
        max_seeds: int = 5, max_candidates: int = 2000, step_cost: float = 0.1,
    ) -> None:
        if depth < 1:
            raise ValueError("depth must be at least 1")
        self.index = index
        self.depth = depth
        self.max_facts = max_facts
        self.max_passages = max_passages
        self.max_seeds = max_seeds
        self.max_candidates = max_candidates
        self.step_cost = step_cost

    def retrieve(self, question: str) -> Context:
        seeds = self.index.seeds(question, limit=self.max_seeds)
        steps = self._around([entity_id for entity_id, _ in seeds])
        closest = self.index.closest(question, {fact_id: self.index.facts[fact_id].sentence() for fact_id in steps})
        facts = best((fact_id, score - self.step_cost * (steps[fact_id] - 1)) for fact_id, score in closest)[: self.max_facts]
        return _context(self.index, question, self.name, seeds=seeds, facts=facts,
                        passages=_passages_behind(self.index, facts)[: self.max_passages])

    def _around(self, seeds: Sequence[str]) -> dict[str, int]:
        """Each fact near the seeds, and how many steps away it is."""

        index, steps = self.index, dict[str, int]()
        reached, frontier = set(seeds), list(seeds)
        for step in range(1, self.depth + 1):
            beyond: list[str] = []
            for fact_id in (item for entity_id in frontier for item in index.facts_of[entity_id]):
                if len(steps) >= self.max_candidates:
                    return steps
                steps.setdefault(fact_id, step)
                fact = index.facts[fact_id]
                for entity_id in (fact.subject_id, fact.object_id):
                    if entity_id is not None and entity_id not in reached:
                        reached.add(entity_id)
                        beyond.append(entity_id)
            frontier = beyond
        return steps


@variant(
    "graphrag",
    "ppr_rag",
    name="pagerank_retriever",
    role="graph_retriever",
    kind="hybrid",
    sources=[
        "s155a59689a3",  # OSU-NLP-Group/HippoRAG
        "s0b7d428b79b",  # Introducing ✨HippoRAG 2 ✨ 📣 📣 “From RAG to Memory: Non-Parametric Continual ...
    ],
)
class PageRankRetriever:
    """Passages whose entities a random walk from the question's entities visits most (HippoRAG's search step).

    The walk follows edges both ways and returns to its start half the time, so it stays near
    while still crossing several steps at once. An entity found in many passages says little
    about any one of them, and starts with less weight. The walk also picks the facts, five
    times as many as are returned, and closeness to the question orders those. There is no
    language model here: HippoRAG uses one to read the question; this looks its names up.
    """

    name = "pagerank_retriever"

    def __init__(
        self, index: KnowledgeIndex, *, damping: float = 0.5, max_facts: int = 20, max_passages: int = 5,
        max_seeds: int = 5,
    ) -> None:
        self.index = index
        self.config = PageRankConfig(alpha=damping)
        self.max_facts = max_facts
        self.max_passages = max_passages
        self.max_seeds = max_seeds

    def retrieve(self, question: str) -> Context:
        index = self.index
        seeds = index.seeds(question, limit=self.max_seeds)
        start = {entity_id: max(weight, 0.0) / max(1, len(index.passages_of[entity_id])) for entity_id, weight in seeds}
        if not any(start.values()):
            return _context(index, question, self.name, seeds=seeds)
        visits = pagerank_scores(self._network, self.config, start=start)
        passages = _visited(((passage_id, sum(visits[entity_id] for entity_id in entities))
                         for passage_id, entities in index.entities_in.items()), self.max_passages)
        nearby = _visited(((fact.fact_id, visits[fact.subject_id] + visits.get(fact.object_id or "", 0.0))
                           for fact in index.facts.values()), 5 * self.max_facts)
        facts = index.closest(question, {fact_id: index.facts[fact_id].sentence() for fact_id, _ in nearby})[: self.max_facts]
        return _context(index, question, self.name, seeds=seeds, facts=facts, passages=passages)

    @cached_property
    def _network(self) -> Any:
        return to_networkx_graph(self.index.graph, directed=False)


@variant(
    "graphrag",
    "hybrid_vector_graph",
    name="hybrid_retriever",
    role="graph_retriever",
    kind="hybrid",
    sources=[
        "se5bd06d8713",  # HybridRAG: Integrating Knowledge Graphs and Vector Retrieval Augmented Generation for Efficient I (2024)
        "s72913d22d03",  # HybGRAG: Hybrid Retrieval-Augmented Generation on Textual and Relational Knowledge Bases (2024)
        "s32ac7e41873",  # Towards Practical GraphRAG: Efficient Knowledge Graph Construction and Hybrid Retrieval at Scale (2025)
    ],
)
class HybridRetriever:
    """Passages found by meaning, by shared words and through the graph, joined by reciprocal rank fusion.

    Each search misses what another finds: vectors miss codes and rare names, words miss
    paraphrases, and both miss a passage that is only linked to the question through another.
    """

    name = "hybrid_retriever"

    def __init__(self, index: KnowledgeIndex, *, max_passages: int = 5, max_candidates: int = 50, **graph: Any) -> None:
        self.index = index
        self.max_passages = max_passages
        self.max_candidates = max_candidates
        self.neighbourhood = NeighbourhoodRetriever(index, max_passages=max_candidates, **graph)

    def retrieve(self, question: str) -> Context:
        texts = self.index.passage_texts
        graph = self.neighbourhood.retrieve(question)
        rankings = [
            self.index.closest(question, texts)[: self.max_candidates],
            self.index.sharing_words(question, texts)[: self.max_candidates],
            [(passage.passage_id, graph.scores[passage.passage_id]) for passage in graph.passages],
        ]
        return _context(self.index, question, self.name, seeds=[(item, 1.0) for item in graph.seeds],
                        facts=[(fact.fact_id, graph.scores[fact.fact_id]) for fact in graph.facts],
                        passages=fused(rankings)[: self.max_passages])


def _visited(scored: Iterable[tuple[str, float]], limit: int) -> Ranking:
    return best(item for item in scored if item[1] > 0)[:limit]


def _passages_behind(index: KnowledgeIndex, facts: Ranking) -> Ranking:
    """The passages some facts were read from, those behind the most and best placed facts first."""

    scores: dict[str, float] = defaultdict(float)
    for place, (fact_id, _) in enumerate(facts, start=1):
        for passage_id in index.facts[fact_id].passages:
            scores[passage_id] += 1 / place
    return best(scores.items())


def _context(
    index: KnowledgeIndex, question: str, retriever: str, *, seeds: Ranking = (), facts: Ranking = (),
    passages: Ranking = (),
) -> Context:
    return Context(
        question=question,
        retriever=retriever,
        seeds=tuple(entity_id for entity_id, _ in seeds),
        facts=tuple(index.facts[fact_id] for fact_id, _ in facts),
        passages=tuple(index.passages[passage_id] for passage_id, _ in passages),
        scores=dict([*facts, *passages]),
    )


__all__ = ["HybridRetriever", "NeighbourhoodRetriever", "PageRankRetriever", "PassageRetriever"]
