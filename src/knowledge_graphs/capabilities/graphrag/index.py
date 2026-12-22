"""The index every GraphRAG retriever reads: a graph, the passages it was built from, and the links between them.

The index adds no knowledge. It keeps the part of the graph that says something
(:func:`~knowledge_graphs.capabilities.graph_data_model.knowledge_view.knowledge_view`), reads which
passage each statement came from out of the evidence the graph recorded, and measures
how close a question is to a text by vectors or by shared words.
"""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from functools import cached_property
from typing import Any

import numpy as np

from knowledge_graphs.capabilities.entity_resolution.neural_matching import EmbeddingModelProtocol
from knowledge_graphs.capabilities.graph_data_model.knowledge_view import (
    knowledge_view,
    local_name,
    readable_name,
)
from knowledge_graphs.capabilities.graphrag.port import Fact, Passage
from knowledge_graphs.common.text import longest_names, words
from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode
from knowledge_graphs.domain.models import JsonDict, stable_id
from knowledge_graphs.runtime.model_contracts import load_sentence_transformer

DEFAULT_ENCODER = "sentence-transformers/all-MiniLM-L6-v2"

Ranking = Sequence[tuple[str, float]]


class KnowledgeIndex:
    """A graph and its passages, searchable by name, by words, by meaning and along edges.

    ``encoder`` turns texts into vectors; by default the local MiniLM model, loaded when
    a search first needs it.
    """

    def __init__(
        self,
        graph: PropertyGraph,
        passages: Iterable[Passage] = (),
        *,
        encoder: EmbeddingModelProtocol | None = None,
    ) -> None:
        self.graph = knowledge_view(graph)
        self.passages = {passage.passage_id: passage for passage in passages}
        self.names = {node.node_id: readable_name(node) for node in self.graph.nodes}
        self.types = {node.node_id: frozenset(node.labels) for node in self.graph.nodes}
        self._encoder = encoder
        self._vectors: dict[str, np.ndarray] = {}
        evidence = {item.node_id: item.properties for item in graph.nodes} | {
            item.edge_id: item.properties for item in graph.edges}
        self.passages_of = self._link_entities(evidence)
        self.facts = {fact.fact_id: fact for fact in self._read_facts(evidence)}
        self.facts_of: dict[str, list[str]] = defaultdict(list)
        self.facts_in: dict[str, list[str]] = defaultdict(list)
        self.entities_in: dict[str, list[str]] = defaultdict(list)
        for fact in self.facts.values():
            for entity_id in dict.fromkeys((fact.subject_id, fact.object_id)):
                if entity_id is not None:
                    self.facts_of[entity_id].append(fact.fact_id)
            for passage_id in fact.passages:
                self.facts_in[passage_id].append(fact.fact_id)
        for entity_id, found in self.passages_of.items():
            for passage_id in found:
                self.entities_in[passage_id].append(entity_id)

    # ----------------------------------------------------------------- finding entities
    def named_in(self, text: str, *, any_case: bool = True) -> dict[str, float]:
        """The entities whose names ``text`` contains, the longest name at each place.

        A name several entities share counts less for each. So does a one-word name written
        in another letter case, which may be an ordinary word (the album "One", "which one");
        without ``any_case`` it does not count at all.
        """

        written = words(text)
        found: dict[str, float] = {}
        for place, name in longest_names([word.casefold() for word in written], self._by_name, max_words=self._longest_name):
            owners = self._by_name[name]
            for entity_id, first_word in owners.items():
                same_case = len(name) > 1 or first_word == written[place]
                if same_case or any_case:
                    weight = (1.0 if same_case else 0.5) / len(owners)
                    found[entity_id] = max(found.get(entity_id, 0.0), weight)
        return found

    def called(self, name: str) -> dict[str, str]:
        """The entities whose name or alias is ``name``, whatever its letter case and punctuation."""

        return self._by_name.get(tuple(_words(name)), {})

    def seeds(self, question: str, *, limit: int = 5) -> Ranking:
        """Where a search starts: the entities the question names, or those closest in meaning when it names none.

        Of several entities with one name the best connected comes first: "Iron Maiden" is
        the band with its twenty albums before it is one of their songs.
        """

        named = self.named_in(question)
        if not named:
            return self.closest(question, self._descriptions)[:limit]
        return sorted(named.items(), key=lambda item: (-item[1], -len(self.facts_of[item[0]]), item[0]))[:limit]

    # ----------------------------------------------------------------- comparing texts
    def closest(self, question: str, texts: Mapping[str, str]) -> Ranking:
        """``texts`` by the cosine of their vectors with the question's, best first. Each text is encoded once."""

        if not texts:
            return []
        self._encode([question, *texts.values()])
        matrix = np.stack([self._vectors[text] for text in texts.values()])
        return best(zip(texts, (matrix @ self._vectors[question]).tolist(), strict=True))

    def sharing_words(self, question: str, texts: Mapping[str, str]) -> Ranking:
        """``texts`` that share words with the question, by BM25 (k1 1.2, b 0.75), best first."""

        documents = {key: Counter(_words(text)) for key, text in texts.items()}
        if not documents:
            return []
        average = sum(sum(counts.values()) for counts in documents.values()) / len(documents) or 1.0
        scores: dict[str, float] = defaultdict(float)
        for word in set(_words(question)):
            holding = {key: counts[word] for key, counts in documents.items() if word in counts}
            rarity = math.log(1 + (len(documents) - len(holding) + 0.5) / (len(holding) + 0.5))
            for key, count in holding.items():
                length = sum(documents[key].values()) / average
                scores[key] += rarity * count * 2.2 / (count + 1.2 * (0.25 + 0.75 * length))
        return best(scores.items())

    @cached_property
    def passage_texts(self) -> dict[str, str]:
        return {passage_id: passage.text for passage_id, passage in self.passages.items()}

    def _encode(self, texts: Iterable[str]) -> None:
        missing = [text for text in dict.fromkeys(texts) if text not in self._vectors]
        if not missing:
            return
        if self._encoder is None:
            self._encoder = load_sentence_transformer(DEFAULT_ENCODER)
        vectors = np.asarray(self._encoder.encode(missing), dtype=float)
        lengths = np.linalg.norm(vectors, axis=1, keepdims=True)
        self._vectors |= dict(zip(missing, vectors / np.where(lengths == 0, 1.0, lengths), strict=True))

    # ----------------------------------------------------------------- building
    @cached_property
    def _by_name(self) -> dict[tuple[str, ...], dict[str, str]]:
        """Every name as its words, with the entities that carry it and the first word as they spell it."""

        names: dict[tuple[str, ...], dict[str, str]] = defaultdict(dict)
        for node in self.graph.nodes:
            aliases = node.properties.get("aliases")
            for name in dict.fromkeys([self.names[node.node_id], *(aliases if isinstance(aliases, list) else ())]):
                if key := tuple(_words(str(name))):
                    names[key].setdefault(node.node_id, words(str(name))[0])
        return dict(names)

    @cached_property
    def _longest_name(self) -> int:
        return max(map(len, self._by_name), default=0)

    @cached_property
    def _descriptions(self) -> dict[str, str]:
        return {node.node_id: f"{self.names[node.node_id]} ({' '.join(node.labels)})" for node in self.graph.nodes}

    def _link_entities(self, evidence: Mapping[str, JsonDict]) -> dict[str, tuple[str, ...]]:
        """The passages each entity appears in: by the evidence the graph kept, and wherever its name is written."""

        found: dict[str, dict[str, None]] = {
            node.node_id: dict.fromkeys(self._cited(evidence[node.node_id])) for node in self.graph.nodes}
        for passage in self.passages.values():
            for entity_id in self.named_in(passage.text, any_case=False):
                found[entity_id][passage.passage_id] = None
        return {entity_id: tuple(passages) for entity_id, passages in found.items()}

    def _read_facts(self, evidence: Mapping[str, JsonDict]) -> Iterable[Fact]:
        for edge in self.graph.edges:
            yield self._relation(edge, evidence[edge.edge_id])
        for node in self.graph.nodes:
            yield from self._values(node)

    def _relation(self, edge: PropertyEdge, evidence: JsonDict) -> Fact:
        both = [item for item in self.passages_of[edge.source_id] if item in self.passages_of[edge.target_id]]
        return Fact(
            edge.edge_id, edge.source_id, self.names[edge.source_id],
            str(edge.properties.get("name") or in_words(edge.type)), self.names[edge.target_id], edge.target_id,
            tuple(self._cited(evidence) or both),
        )

    def _values(self, node: PropertyNode) -> Iterable[Fact]:
        name = self.names[node.node_id]
        for key, value in node.properties.items():
            if key == "aliases" or value == name:
                continue
            for item in value if isinstance(value, list) else [value]:
                text = str(item)
                passages = tuple(place for place in self.passages_of[node.node_id] if text in self.passages[place].text)
                yield Fact(stable_id("value", node.node_id, key, text), node.node_id, name, in_words(key), text, None, passages)

    def _cited(self, properties: JsonDict) -> list[str]:
        """The passages that hold the characters this item's evidence points at."""

        found = []
        for support in properties.get("evidence_support", ()):
            place = support.get("location", {})
            if place.get("kind") != "span":
                continue
            for passage in self._passages_by_source.get(str(support.get("source_id")), ()):
                offset = 0 if support["source_id"] == passage.passage_id else passage.start
                if place["start"] < offset + len(passage.text) and place["end"] > offset:
                    found.append(passage.passage_id)
        return list(dict.fromkeys(found))

    @cached_property
    def _passages_by_source(self) -> dict[str, list[Passage]]:
        by_source: dict[str, list[Passage]] = defaultdict(list)
        for passage in self.passages.values():
            for source_id in {passage.source_id, passage.passage_id}:
                by_source[source_id].append(passage)
        return dict(by_source)


def in_words(term: str) -> str:
    """``REPORTS_TO`` and ``reportsTo`` as ``reports to``."""

    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", local_name(term))
    return " ".join(re.split(r"[\W_]+", spaced)).strip().casefold() or term


def _words(text: str) -> list[str]:
    return [word.casefold() for word in words(text)]


def best(scored: Iterable[tuple[str, Any]]) -> Ranking:
    """Highest score first; equal scores in the order of their ids, so an answer never depends on chance."""

    return sorted(((key, float(score)) for key, score in scored), key=lambda item: (-item[1], item[0]))


def fused(rankings: Sequence[Ranking], *, constant: int = 60) -> Ranking:
    """Several rankings as one, by reciprocal rank fusion: it needs places only, so unlike scores can be combined."""

    scores: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        for place, (key, _score) in enumerate(ranking, start=1):
            scores[key] += 1 / (constant + place)
    return best(scores.items())


__all__ = ["DEFAULT_ENCODER", "KnowledgeIndex", "Ranking", "best", "fused", "in_words"]
