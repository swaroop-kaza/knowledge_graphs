"""Check a text against a graph, sentence by sentence."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, replace
from functools import cached_property

from knowledge_graphs.capabilities.fact_verification.lookup import (
    FactLookupVerifier,
    relation_key,
)
from knowledge_graphs.capabilities.fact_verification.port import Claim, Outcome, Verdict
from knowledge_graphs.capabilities.graphrag.communities import NUMBER, unsupported
from knowledge_graphs.capabilities.graphrag.context import write_context
from knowledge_graphs.capabilities.graphrag.port import GraphRetriever
from knowledge_graphs.capabilities.graphrag.retrievers import NeighbourhoodRetriever
from knowledge_graphs.common.text import longest_names, sentence_spans, words
from knowledge_graphs.core.registry import variant
from knowledge_graphs.llm import LLM
from knowledge_graphs.llm.types import OutputError

_DENIAL = re.compile(r"\b(not|never|no longer|neither|nor|without)\b|n['’]t\b", re.IGNORECASE)
_VALUE = re.compile(rf"{NUMBER}|\d")


@dataclass(frozen=True, slots=True)
class TextReport:
    """The verdict on every sentence of a text, in order."""

    verdicts: tuple[Verdict, ...]

    def of(self, outcome: Outcome) -> tuple[Verdict, ...]:
        return tuple(verdict for verdict in self.verdicts if verdict.outcome == outcome)

    @property
    def outcome(self) -> Outcome:
        """``refuted`` if any sentence is, ``supported`` if all are, else ``unknown``."""

        found = {verdict.outcome for verdict in self.verdicts}
        return "refuted" if "refuted" in found else "supported" if found == {"supported"} else "unknown"


@variant(
    "fact_verification",
    "hallucination_mitigation",
    name="grounded_text_verifier",
    role="fact_verifier",
    kind="llm",
    requires=("ollama",),
    sources=[
        "s34ac1cd6771",  # GraphEval: A Knowledge-Graph Based LLM Hallucination Evaluation Framework (2024)
        "s6cd5462784c",  # HalluGraph: Auditable Hallucination Detection for Legal RAG Systems via Knowledge Graph Alignment (2025)
        "s9e737db48f7",  # GraphCheck: Multi-Path Fact-Checking with Entity-Relationship Graphs (2025)
    ],
)
class GroundedTextVerifier:
    """A language model reads the sentence, and ``lookup`` has to confirm what it concludes.

    The names and numbers of a sentence are looked up in every relation that could join them.
    The model then says whether the facts support or contradict the sentence. "Supported" counts
    only if the graph states a fact for every name and number in it, "contradicted" only if it
    states another value for one; the sentence is unknown otherwise. A model may still
    take one relation for another: that a person lives in a country, for being born there.

    Use it on a model's own answers before showing them. Pronouns are not resolved.
    """

    name = "grounded_text_verifier"

    def __init__(self, lookup: FactLookupVerifier, llm: LLM, *, retriever: GraphRetriever | None = None, max_tokens: int = 1500) -> None:
        self.lookup = lookup
        self.llm = llm
        self.retriever = retriever or NeighbourhoodRetriever(lookup.index, depth=1)
        self.max_tokens = max_tokens

    def check(self, text: str) -> TextReport:
        return TextReport(tuple(self.verify(Claim("", "", "", text=text[start:end])) for start, end in sentence_spans(text)))

    def verify(self, claim: Claim) -> Verdict:
        said = claim.sentence()
        facts = self.lookup.index.facts
        names = self._names_in(said)
        looked_up = self._look_up(names)
        stated = dict.fromkeys(item for verdict in looked_up if verdict.outcome == "supported" for item in verdict.evidence)
        denied = dict.fromkeys(item for verdict in looked_up if verdict.outcome == "refuted" for item in verdict.evidence)
        context = self.retriever.retrieve(said)
        first = [facts[item] for item in (*stated, *denied)]
        context = replace(context, facts=(*first, *(fact for fact in context.facts if fact not in first)))
        written = write_context(context, style="sentences", max_tokens=self.max_tokens)
        if not written.citations:
            return Verdict(claim, "unknown", "nothing in the graph bears on this")
        single = dict.fromkeys(fact.predicate for fact in context.facts if relation_key(fact.predicate) in self.lookup.single_valued)
        try:
            label = self.llm.ask("claim_verdict", context=written.text, claim=said,
                                 single_valued=", ".join(single) or "(not known of any)").value
        except OutputError as unusable:
            return Verdict(claim, "unknown", str(unusable))
        if label is None:
            return Verdict(claim, "unknown", "what the graph has does not settle this")
        joined = {name for verdict in looked_up if verdict.outcome == "supported" for name in (verdict.claim.subject, verdict.claim.object)}
        loose = sorted({name for name in names if name not in joined} | unsupported(said, written.text))
        denial = _DENIAL.search(said) is not None
        if (label == "SUPPORTED") != denial:  # either way the graph has to state what the sentence is about
            if stated and not loose:
                return Verdict(claim, "refuted" if denial else "supported", _listing(facts[item].sentence() for item in stated), tuple(stated))
            missing = f"the graph states nothing here about {', '.join(loose)}" if loose else "no fact joins what it names"
            return Verdict(claim, "unknown", missing, tuple(stated))
        if denied:
            return Verdict(claim, "supported" if denial else "refuted", _listing(facts[item].sentence() for item in denied), tuple(denied))
        return Verdict(claim, "unknown", "the graph says nothing that rules this out", tuple(stated))

    def _look_up(self, names: list[str]) -> list[Verdict]:
        """Every claim that the names of a sentence could make, looked up."""

        index, found = self.lookup.index, []
        for subject in names:
            relations = {index.facts[item].predicate for entity in index.called(subject) for item in index.facts_of[entity]
                         if index.facts[item].subject_id == entity}
            for relation in sorted(relations):
                for value in names:
                    if value != subject and self._may_have(relation, value):
                        found.append(self.lookup.verify(Claim(subject, relation, value)))
        return found

    def _may_have(self, relation: str, value: str) -> bool:
        """Whether ``value`` is of the kind that ``relation`` leads to, so that it can be what a sentence means."""

        index = self.lookup.index
        return (_VALUE.fullmatch(value) is not None or _words(value) in self._values[relation]
                or any(index.types[entity] & self._types[relation] for entity in index.called(value)))

    def _names_in(self, text: str) -> list[str]:
        """The entities, stored values, numbers and dates ``text`` names. A lone first word may be any word, so it is left out."""

        values = _VALUE.findall(text)
        written = words(_VALUE.sub(" ", text))
        found = [" ".join(written[place : place + len(name)])
                 for place, name in longest_names([word.casefold() for word in written], self._known, max_words=12)
                 if written[place][0].isupper() and (place or len(name) > 1 or self.lookup.index.called(written[0]))]
        return list(dict.fromkeys([*found, *values]))

    @cached_property
    def _values(self) -> dict[str, set[tuple[str, ...]]]:
        """The texts each relation leads to."""

        found: dict[str, set[tuple[str, ...]]] = defaultdict(set)
        for fact in self.lookup.index.facts.values():
            found[fact.predicate].add(_words(fact.object))
        return found

    @cached_property
    def _types(self) -> dict[str, set[str]]:
        """The types of the entities each relation leads to."""

        found: dict[str, set[str]] = defaultdict(set)
        for fact in self.lookup.index.facts.values():
            found[fact.predicate] |= self.lookup.index.types[fact.object_id] if fact.object_id else set()
        return found

    @cached_property
    def _known(self) -> set[tuple[str, ...]]:
        """Every name and stored text, as its words."""

        names = {_words(name) for name in self.lookup.index.names.values()}.union(*self._values.values())
        return {name for name in names if any(word[0].isalpha() for word in name)}


def _words(text: str) -> tuple[str, ...]:
    return tuple(word.casefold() for word in words(text))


def _listing(sentences: Iterable[str]) -> str:
    found = list(sentences)
    return f"the graph states: {'; '.join(found[:3])}" + (f"; and {len(found) - 3} more" if len(found) > 3 else "")


__all__ = ["GroundedTextVerifier", "TextReport"]
