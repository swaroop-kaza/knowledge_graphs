"""Summaries of a graph's communities, for questions no single passage answers ("what are the main themes?")."""

from __future__ import annotations

import logging
import re
from collections import defaultdict
from functools import cached_property

from knowledge_graphs.capabilities.graph_analytics.graph_ml import (
    CommunityAlgorithm,
    CommunityDetectionConfig,
    CommunityDetectionEnricher,
)
from knowledge_graphs.capabilities.graphrag.index import KnowledgeIndex
from knowledge_graphs.capabilities.graphrag.port import Context, Fact, Summary
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.models import stable_id
from knowledge_graphs.llm import LLM
from knowledge_graphs.llm.types import OutputError

log = logging.getLogger(__name__)

NUMBER = r"\d{4}-\d{2}-\d{2}|\d[\d.,]*\d"  # a date is one
_NAME_OR_NUMBER = re.compile(rf"{NUMBER}|\d|[A-Z][\w'’&-]*")


@variant(
    "graphrag",
    "community_summary_rag",
    name="community_retriever",
    role="graph_retriever",
    kind="hybrid",
    sources=[
        "s9ce9e35ab9a",  # From Local to Global: A Graph RAG Approach to Query-Focused Summarization (2024)
        "s09f8e16c18a",  # Efficient KG-Augmented RAG with Reusable Graph Community Summaries (2026)
    ],
)
class CommunityRetriever:
    """The summaries closest to the question, one per group of closely linked entities.

    The groups are found by community detection and summarised once, before the first
    question: with ``llm`` by a model, one call per group, else by listing their
    best-connected facts, which costs nothing. A model's summary that has a number or a name
    its facts do not have is thrown away and the facts are listed instead, so a summary
    cannot bring in anything the graph does not say.
    """

    name = "community_retriever"

    def __init__(
        self, index: KnowledgeIndex, *, llm: LLM | None = None, max_summaries: int = 3, min_entities: int = 3,
        facts_per_summary: int = 30, algorithm: CommunityAlgorithm = "leiden", resolution: float = 1.0,
    ) -> None:
        self.index = index
        self.llm = llm
        self.max_summaries = max_summaries
        self.min_entities = min_entities
        self.facts_per_summary = facts_per_summary
        self.config = CommunityDetectionConfig(algorithm=algorithm, resolution=resolution)

    def retrieve(self, question: str) -> Context:
        ranked = self.index.closest(question, {item: summary.text for item, summary in self.summaries.items()})
        found = ranked[: self.max_summaries]
        return Context(question, self.name, summaries=tuple(self.summaries[item] for item, _ in found), scores=dict(found))

    @cached_property
    def summaries(self) -> dict[str, Summary]:
        """One per community of at least ``min_entities``, the largest first."""

        groups: dict[int, list[str]] = defaultdict(list)
        for node in CommunityDetectionEnricher(self.config).enrich(self.index.graph).nodes:
            groups[node.properties[self.config.property_name]].append(node.node_id)
        large = [sorted(groups[number]) for number in sorted(groups) if len(groups[number]) >= self.min_entities]
        found = [summary for entities in large if (summary := self._summary(entities))]
        return {summary.summary_id: summary for summary in found}

    def _summary(self, entities: list[str]) -> Summary | None:
        facts = self._central_facts(entities)
        if not facts:
            return None
        listed = "; ".join(fact.sentence() for fact in facts) + "."
        text, author = self._written(facts), self.llm.model if self.llm else "facts"
        if text is None:
            text, author = listed, "facts"
        return Summary(stable_id("community", *entities), text, tuple(entities), tuple(fact.fact_id for fact in facts), author)

    def _central_facts(self, entities: list[str]) -> list[Fact]:
        """The facts within the group, relations before plain values, best-connected entities first."""

        index, inside = self.index, set(entities)
        weight = {entity_id: sum(index.facts[item].object_id is not None for item in index.facts_of[entity_id])
                  for entity_id in entities}
        facts = {item: index.facts[item] for entity_id in entities for item in index.facts_of[entity_id]
                 if index.facts[item].subject_id in inside and index.facts[item].object_id in inside | {None}}
        order = sorted(facts.values(), key=lambda fact: (
            fact.object_id is None, -weight[fact.subject_id] - weight.get(fact.object_id or "", 0), fact.fact_id))
        return order[: self.facts_per_summary]

    def _written(self, facts: list[Fact]) -> str | None:
        """The model's summary, or ``None`` when there is none to trust."""

        if self.llm is None:
            return None
        sentences = [fact.sentence() for fact in facts]
        try:
            text = self.llm.ask("community_summary", facts=sentences).value
        except OutputError as problem:
            log.warning("community summary not usable, listing the facts instead: %s", problem)
            return None
        if not text:
            return None
        if invented := unsupported(str(text), " ".join(sentences)):
            log.warning("community summary names %s, which its facts do not; listing the facts instead", sorted(invented))
            return None
        return f"{text}."


def unsupported(summary: str, facts: str) -> set[str]:
    """The numbers and names in ``summary`` that ``facts`` do not have.

    A word with a capital at the start of a sentence may be an ordinary word, so it does not
    count. This catches invented names and figures; it cannot catch two real names wrongly joined.
    """

    known = {word.casefold() for word in re.findall(rf"{NUMBER}|[\w'’&-]+", facts)}
    known |= set(re.findall(r"\d{4}(?=-\d{2}-)", facts))  # and tells the year
    found = set()
    for match in _NAME_OR_NUMBER.finditer(summary):
        starts_sentence = match.group()[0].isalpha() and re.search(r"(^|[.!?:]\s+)$", summary[: match.start()])
        word = re.sub(r"['’]s$", "", match.group())
        if not starts_sentence and word.casefold() not in known:
            found.add(word)
    return found


__all__ = ["NUMBER", "CommunityRetriever", "unsupported"]
