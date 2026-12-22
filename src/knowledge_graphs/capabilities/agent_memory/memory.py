"""Memory for agents, put together from the library's own parts: extraction, entity resolution, two-time facts and retrieval."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Any

from knowledge_graphs.capabilities.agent_memory.periods import (
    ENDING,
    FORMER,
    PAST,
    PLAINLY_OVER,
    Period,
    is_date,
    stated_period,
)
from knowledge_graphs.capabilities.agent_memory.port import Episode, Remembered
from knowledge_graphs.capabilities.entity_extraction.port import EntityExtractor
from knowledge_graphs.capabilities.entity_extraction.regex import (
    RegexEntityExtractor,
    RegexPattern,
)
from knowledge_graphs.capabilities.entity_resolution.matchers import NormalizedStringResolver
from knowledge_graphs.capabilities.entity_resolution.neural_matching import EmbeddingModelProtocol
from knowledge_graphs.capabilities.entity_resolution.port import EntityResolver
from knowledge_graphs.capabilities.graphrag.index import DEFAULT_ENCODER, KnowledgeIndex, in_words
from knowledge_graphs.capabilities.graphrag.port import Context, Fact, Passage
from knowledge_graphs.capabilities.graphrag.retrievers import HybridRetriever
from knowledge_graphs.capabilities.llm_kg_construction.graph_extraction import (
    LLMGraphExtractor,
    MentionExtractor,
)
from knowledge_graphs.capabilities.provenance_versioning.bitemporal import (
    BitemporalFactStore,
    FactVersion,
    Time,
    as_time,
)
from knowledge_graphs.common.text import sentence_spans, words
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.graph_objects import PropertyNode
from knowledge_graphs.domain.models import (
    ConstructionBatch,
    EntityCandidate,
    SourceRecord,
    stable_id,
    utc_now,
)
from knowledge_graphs.llm import LLM
from knowledge_graphs.llm.types import OutputError
from knowledge_graphs.runtime.model_contracts import load_sentence_transformer

MEMORY_TYPES = ("Person", "Organization", "Place", "Product", "Topic", "Event")
_THINGS = ("Organization", "Place", "Product", "Topic", "Event")
MEMORY_RELATIONS: Mapping[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "WORKS_AT": (("Person",), ("Organization",)), "MEMBER_OF": (("Person",), ("Organization",)), "LIVES_IN": (("Person",), ("Place",)),
    "KNOWS": (("Person",), ("Person",)), "LIKES": (("Person",), _THINGS), "DISLIKES": (("Person",), _THINGS),
    "OWNS": (("Person", "Organization"), ("Organization", "Place", "Product")), "USES": (("Person", "Organization"), ("Product", "Topic")),
}
"""Each relation with the types it can go from and to. A small model also finds that a company lives in a town."""
ONE_AT_A_TIME = ("WORKS_AT", "LIVES_IN")
"""Relations of which a person is taken to have one at a time, so that a new one ends the one before."""

_CALENDAR = (r"(?:January|February|March|July|September|October|November|December|(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day"
             r"|(?<=[Ii]n )(?:April|May|June|August)|(?<=[Ss]ince )(?:April|May|June|August))")
_CAPITAL = r"[A-ZÀ-ÖØ-Þ]"
_WORD = rf"{_CAPITAL}[\w&-]*(?:['’](?!s\b)\w+)?"
WRITTEN_NAMES = RegexEntityExtractor((RegexPattern("Name", re.compile(
    rf"\b(?!{_CALENDAR}\b){_WORD}(?: (?:(?:of|de|la|van|von) )?(?!{_CALENDAR}\b){_WORD})*"), confidence=0.5),))
"""Finds names by their capitals. A model still types each one or drops it; what is written small, like *chess*, is not found."""


@dataclass(frozen=True, slots=True)
class _Statement:
    """What one sentence said of two things, by their names, so that it can be applied again without a model."""

    episode_id: str
    subject: tuple[str, str]  # name and type
    predicate: str
    object: tuple[str, str]
    said: datetime
    start: datetime | None = None
    end: datetime | None = None
    ended: bool = False


@variant(
    "agent_memory",
    "temporal_agent_memory",
    name="temporal_agent_memory",
    role="memory",
    kind="hybrid",
    requires=("ollama",),
    sources=[
        "scc2574d8f41",  # Zep: A Temporal Knowledge Graph Architecture for Agent Memory (2025)
        "s49030315d1e",  # The End of AI Amnesia: An Introduction to Graphiti (2026)
    ],
)
class TemporalAgentMemory:
    """Turns what is said into facts with a time, and answers from the facts that held at a given date.

    Each sentence goes through ``extractor``. A fact holds from the date the sentence states,
    else from when it was said. A new value of a ``single_valued`` relation ends the old one, and
    so does a sentence like "I left Acme"; whether a past tense tells of an end or a beginning is
    asked of ``llm``, or without one read off a short list of words. The same fact told again adds
    a source. Two things of one name are one thing to it. What does not fit ``relations``, which
    says between which types each can be, is not believed.

    With ``path`` everything is kept in one JSON file, rewritten after each change. Only the
    episodes and what they stated are stored; the facts follow from those, so forgetting an
    episode undoes all it caused.
    """

    name = "temporal_agent_memory"

    def __init__(
        self,
        extractor: EntityExtractor,
        *,
        llm: LLM | None = None,
        relations: Mapping[str, tuple[tuple[str, ...], tuple[str, ...]]] | None = None,
        single_valued: Iterable[str] = ONE_AT_A_TIME,
        resolver: EntityResolver | None = None,
        encoder: EmbeddingModelProtocol | None = None,
        path: str | Path | None = None,
    ) -> None:
        self.extractor = extractor
        self.llm = llm
        self.relations = relations
        self.single_valued = tuple(single_valued)
        self.resolver = resolver or NormalizedStringResolver()
        self.path = Path(path) if path is not None else None
        self.encoder = _OnceEncoder(encoder)
        self.episodes: dict[str, Episode] = {}
        self.forgotten: list[dict[str, Any]] = []
        self._recorded: dict[str, datetime] = {}
        self._statements: list[_Statement] = []
        if self.path is not None and self.path.exists():
            self._load(json.loads(self.path.read_text(encoding="utf-8")))
        self._replay()

    @classmethod
    def with_llm(cls, llm: LLM, *, relations: Mapping[str, tuple[tuple[str, ...], tuple[str, ...]]] = MEMORY_RELATIONS,
                 types: Iterable[str] = MEMORY_TYPES, mentions: MentionExtractor | None = WRITTEN_NAMES,
                 **options: Any) -> TemporalAgentMemory:
        """A memory whose extractor and questions both use ``llm``.

        ``mentions`` finds the names, which small models do poorly; with ``None`` the model is asked for them too.
        """

        extractor = LLMGraphExtractor(llm, allowed_node_types=list(types), allowed_relationship_types=list(relations), mention_extractor=mentions)
        return cls(extractor, llm=llm, relations=relations, **options)

    # ----------------------------------------------------------------- the port
    def add_episode(self, text: str, *, time: Time | None = None, actor: str = "user") -> Remembered:
        said = as_time(time) or utc_now()
        episode = Episode(stable_id("episode", actor, said.isoformat(), text), text, said, actor)
        if episode.episode_id in self.episodes or not text.strip():
            return Remembered(episode, ())
        now = max(utc_now(), *self._recorded.values()) if self._recorded else utc_now()
        told = in_third_person(text, actor)
        statements = [item for start, end in sentence_spans(told) for item in self._read(told[start:end], episode)]
        self.episodes[episode.episode_id] = episode
        self._recorded[episode.episode_id] = now
        self._statements += statements
        added = [version for item in statements for version in self._apply(item, now)]
        self._save()
        return Remembered(episode, tuple(added))

    def search(self, query: str, *, as_of: Time | None = None) -> Context:
        when = as_time(as_of)
        graph = self.facts.graph(when, names=self.entities)
        edges = [edge.model_copy(update={"properties": {**edge.properties, "evidence_support": [
            {"source_id": source, "location": {"kind": "span", "start": 0, "end": 1}} for source in edge.properties["source_ids"]]}})
            for edge in graph.edges]
        passages = [Passage(item.episode_id, f"{item.actor}, {item.time.date()}: {item.text}", item.episode_id, 0, len(item.text))
                    for item in self.episodes.values() if when is None or item.time <= when]
        if not passages:
            return Context(query, self.name)
        index = KnowledgeIndex(graph.model_copy(update={"edges": edges}), passages, encoder=self.encoder)
        found = HybridRetriever(index).retrieve(query)
        self.encoder.vectors.pop(query, None)  # a question is not part of the memory
        return replace(found, retriever=self.name, facts=tuple(self._dated(fact) for fact in found.facts))

    def forget(self, *, about: str = "", before: Time | None = None) -> int:
        limit = as_time(before)
        if not about.strip() and limit is None:
            raise ValueError("say what to forget: about a name, before a time, or both")
        name = _words(about)
        gone = {item.episode_id for item in self.episodes.values()
                if (not name or self._names(item, name)) and (limit is None or item.time < limit)}
        if gone:
            self.episodes = {key: item for key, item in self.episodes.items() if key not in gone}
            self._recorded = {key: time for key, time in self._recorded.items() if key not in gone}
            self._statements = [item for item in self._statements if item.episode_id not in gone]
            self.forgotten.append({"at": utc_now().isoformat(), "episodes": len(gone)})  # that, and never what
            self.encoder.vectors.clear()
            self._replay()
            self._save()
        return len(gone)

    # ----------------------------------------------------------------- from a sentence to statements
    def _read(self, sentence: str, episode: Episode) -> list[_Statement]:
        batch = self.extractor.extract(SourceRecord(source_id=episode.episode_id, source_type="text", source_name="episode", content=sentence))
        named = {item.candidate_id: (item.name, item.entity_type) for item in batch.entities if not is_date(item.name)}
        found = dict.fromkeys((named[item.source], item.relation_type, named[item.target])
                              for item in batch.relations if item.source in named and item.target in named
                              and self._fits(named[item.source][1], item.relation_type, named[item.target][1]))
        period = stated_period(sentence, episode.time)
        statements = [self._stated(sentence, period, episode, *item) for item in found]
        told = {(_words(subject[0]), predicate, _words(object_[0])) for subject, predicate, object_ in found}
        if PAST.search(sentence):  # it may end what was known before, which an extractor of facts does not report
            for version in self._named_in(sentence, episode.time):
                subject, object_ = self._described(version.subject), self._described(version.object)
                if (_words(subject[0]), version.predicate, _words(object_[0])) not in told:
                    ending = self._stated(sentence, period, episode, subject, version.predicate, object_)
                    statements += [ending] if ending.ended else []
        return statements

    def _fits(self, start: str, relation: str, end: str) -> bool:
        if self.relations is None:
            return True
        starts, ends = self.relations.get(relation, ((), ()))
        return start in starts and end in ends

    def _stated(self, sentence: str, period: Period, episode: Episode, subject: tuple[str, str], predicate: str,
                object_: tuple[str, str]) -> _Statement:
        statement = _Statement(episode.episode_id, subject, predicate, object_, episode.time, period.start, period.end)
        ended = period.end is not None and period.end <= episode.time
        if not ended and PAST.search(sentence):
            ended = self._is_over(sentence, f"{subject[0]} {in_words(predicate)} {object_[0]}")
        if not period.on:
            return replace(statement, ended=ended)
        first, after = period.on
        if not ended:
            return replace(statement, start=first)
        return replace(statement, ended=True, end=first) if ENDING.search(sentence) else replace(statement, ended=True, start=first, end=after)

    def _is_over(self, sentence: str, statement: str) -> bool:
        if self.llm is not None and not PLAINLY_OVER.search(sentence):
            try:
                return not self.llm.ask("fact_still_true", text=sentence, statement=statement).value
            except OutputError:
                pass
        return FORMER.search(sentence) is not None

    # ----------------------------------------------------------------- from statements to facts
    def _replay(self) -> None:
        self.facts = BitemporalFactStore(single_valued=self.single_valued)
        self.entities: dict[str, PropertyNode] = {}
        self._called: dict[tuple[str, ...], str] = {}
        for statement in self._statements:
            self._apply(statement, self._recorded[statement.episode_id])

    def _apply(self, item: _Statement, now: datetime) -> tuple[FactVersion, ...]:
        subject, object_ = self._entity(*item.subject), self._entity(*item.object)
        told: dict[str, Any] = {"sources": [item.episode_id], "at": now}
        if not item.ended:
            return self.facts.record(subject, item.predicate, object_, valid_from=item.start or item.said, valid_to=item.end, **told)
        known = [version for version in self.facts.history(subject, item.predicate, known=now) if version.object == object_]
        if lasting := next((version for version in known if version.valid_to is None), None):
            over = item.end or item.said
            if lasting.valid_from is None or lasting.valid_from < over:
                ended = self.facts.end(subject, item.predicate, object_, valid_to=over, at=now)
                return (self.facts.cite(ended.version_id, item.episode_id),)
            self.facts.retract(lasting.version_id, at=now)  # it was over before it was first told
        elif known and item.start is None and item.end is None:
            return ()  # nothing new: it is known to be over
        end = item.end
        if end is None:  # some time before now, so before anything else that is known if only one can hold
            beside = [version for version in self.facts.history(subject, item.predicate, known=now)
                      if version.object != object_ and item.predicate in self.single_valued]
            if any(version.valid_from is None for version in beside):
                return ()  # nor is it known when that began, so there is no telling which came first
            end = min([item.said, *(version.valid_from for version in beside
                                    if version.valid_from and (item.start is None or version.valid_from > item.start))])
        start = item.start if item.start and item.start < end else None
        return self.facts.record(subject, item.predicate, object_, valid_from=start, valid_to=end, **told)

    def _entity(self, name: str, kind: str) -> str:
        """The entity a name stands for, as the names before it settle: the same words, or a spelling the resolver takes for the same."""

        if (key := _words(name)) in self._called:
            return self._called[key]
        candidates = [EntityCandidate.build(entity_type="Entity", name=known, evidence=[], extractor_name=self.name, technique=self.name,
                                            properties={"entity": entity})
                      for known, entity in [(name, ""), *((" ".join(words_), entity) for words_, entity in self._called.items())]]
        resolved = self.resolver.resolve(ConstructionBatch(entities=candidates)).entities
        mine = resolved[0].properties.get("canonical_entity_id")
        same = next((item.properties["entity"] for item in resolved[1:] if mine and item.properties.get("canonical_entity_id") == mine), None)
        if same is None:
            same = stable_id("entity", *key)
            self.entities[same] = PropertyNode(node_id=same, labels=["Entity", kind], properties={"name": name})
        else:
            node = self.entities[same]
            self.entities[same] = node.model_copy(update={"properties": {
                **node.properties, "aliases": [*node.properties.get("aliases", []), name]}})
        self._called[key] = same
        return same

    # ----------------------------------------------------------------- parts
    def _named_in(self, sentence: str, time: datetime) -> list[FactVersion]:
        """The facts that hold at ``time`` between two things the sentence names."""

        said = _words(sentence)
        there = {entity for name, entity in self._called.items() if _within(name, said)}
        return [item for item in self.facts.as_of(time) if {item.subject, item.object} <= there]

    def _names(self, episode: Episode, name: tuple[str, ...]) -> bool:
        """Whether an episode is about ``name``: it names it, or states something of an entity that is called so."""

        entity = self._called.get(name)
        stated = {self._called[_words(side[0])] for item in self._statements if item.episode_id == episode.episode_id
                  for side in (item.subject, item.object)}
        return _within(name, _words(episode.text)) or entity in stated or name == _words(episode.actor)

    def _described(self, entity: str) -> tuple[str, str]:
        node = self.entities[entity]
        return str(node.properties["name"]), node.labels[-1]

    def _dated(self, fact: Fact) -> Fact:
        """A fact with its time written out, because a model that reads it has nothing else to tell old from new."""

        version = self.facts.versions.get(fact.fact_id)
        if version is None:
            return fact
        start = f"since {version.valid_from.date()}" if version.valid_from else ""
        end = f"until {version.valid_to.date()}" if version.valid_to else ""
        return replace(fact, object=f"{fact.object} ({' '.join(filter(None, (start, end)))})") if start or end else fact

    def _save(self) -> None:
        if self.path is None:
            return
        content = {"episodes": [{**asdict(item), "recorded": self._recorded[item.episode_id]} for item in self.episodes.values()],
                   "statements": [asdict(item) for item in self._statements], "forgotten": self.forgotten}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        beside = self.path.with_name(f"{self.path.name}.new")
        beside.write_text(json.dumps(content, ensure_ascii=False, indent=1, default=lambda value: value.isoformat()), encoding="utf-8")
        os.replace(beside, self.path)  # never half a file

    def _load(self, content: dict[str, Any]) -> None:
        for item in content["episodes"]:
            self._recorded[item["episode_id"]] = as_time(item.pop("recorded"))
            self.episodes[item["episode_id"]] = Episode(**{**item, "time": as_time(item["time"])})
        self._statements = [_Statement(**{**item, "subject": tuple(item["subject"]), "object": tuple(item["object"]),
                                          **{key: as_time(item[key]) for key in ("said", "start", "end")}}) for item in content["statements"]]
        self.forgotten = content["forgotten"]


class _OnceEncoder:
    """Encodes each text once, however often the memory is searched."""

    def __init__(self, encoder: EmbeddingModelProtocol | None) -> None:
        self.encoder = encoder
        self.vectors: dict[str, Any] = {}

    def encode(self, texts: list[str]) -> list[Any]:
        if missing := [text for text in dict.fromkeys(texts) if text not in self.vectors]:
            if self.encoder is None:
                self.encoder = load_sentence_transformer(DEFAULT_ENCODER)
            self.vectors |= dict(zip(missing, self.encoder.encode(missing), strict=True))
        return [self.vectors[text] for text in texts]


def in_third_person(text: str, actor: str) -> str:
    """``I moved to Oslo with my dog`` as ``Ada moved to Oslo with Ada's dog``: a fact needs a name, and a sentence is read alone."""

    for pattern, said in ((r"\bI(?:['’]m| am)\b", f"{actor} is"), (r"\bI(?:['’]ve| have)\b", f"{actor} has"), (r"\bI['’]ll\b", f"{actor} will"),
                          (r"\bI['’]d\b", f"{actor} would"), (r"\b(?:I|[Mm]e|[Mm]yself)\b", actor), (r"\b(?:[Mm]y|[Mm]ine)\b", f"{actor}'s")):
        text = re.sub(pattern, said.replace("\\", r"\\"), text)
    return text


def _words(text: str) -> tuple[str, ...]:
    return tuple(re.sub(r"['’]s$", "", word.casefold()) for word in words(text))


def _within(name: tuple[str, ...], text: tuple[str, ...]) -> bool:
    return bool(name) and any(text[place : place + len(name)] == name for place in range(len(text) - len(name) + 1))


__all__ = ["MEMORY_RELATIONS", "MEMORY_TYPES", "ONE_AT_A_TIME", "TemporalAgentMemory", "in_third_person"]
