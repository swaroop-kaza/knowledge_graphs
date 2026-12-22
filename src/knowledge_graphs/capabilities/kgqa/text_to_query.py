"""Answer a question by writing a query for it, checking the query, and running it."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from functools import cached_property
from typing import Any

from knowledge_graphs.capabilities.graph_query.knowledge import (
    SCHEMA,
    Field,
    QueryableGraph,
    quoted,
    text_literals,
)
from knowledge_graphs.capabilities.graph_query.port import QueryError, ResultSet
from knowledge_graphs.capabilities.kgqa.port import Answer, Attempt, Status
from knowledge_graphs.common.text import longest_names, words
from knowledge_graphs.core.registry import variant
from knowledge_graphs.llm import LLM
from knowledge_graphs.llm.types import OutputError

_NAME_FIELDS = ("name", "title", "label")
_LATE_FILTER = re.compile(r"\bRETURN\b(?:(?!\b(?:MATCH|WITH|UNION)\b).)*\bWHERE\b", re.IGNORECASE | re.DOTALL)
_FILTER_FIRST = "; WHERE cannot follow RETURN, so filter first: WITH x, count(y) AS n WHERE n > 1 RETURN x"


@dataclass(frozen=True, slots=True)
class _Tried:
    """How a query fared. With a ``result`` its ``problem`` is only a doubt, which the model may overrule."""

    problem: str = "no query was written"
    result: ResultSet | None = None
    not_stored: bool = False


@variant(
    "kgqa",
    "text_to_query",
    name="text_to_query_answerer",
    role="question_answerer",
    kind="llm",
    requires=("ollama",),
    sources=[
        "s4856535bd14",  # Enhancing knowledge graph interactions: A comprehensive Text-to-Cypher pipeline with large langua (2026)
        "s6b1d12b1adc",  # VeriCypher: Named-Entity Verification for GraphRAG via Text-to-Cypher Generation (2025)
        "s0a4bcd0d410",  # From Graph Retrieval to Schema Realization: Counterfactual Validation for Text-to-SPARQL over Het (2025)
    ],
)
class TextToQueryAnswerer:
    """A language model writes the query; everything else is checked.

    The model sees the graph's own names, a few stored values, and which words of the
    question are stored values. A relationship written backwards is turned round. Then each
    name must exist, each relationship must join the types it is used between, and each compared text must be stored
    where the query looks for it. What fails goes back to the model with the closest names
    or values, up to ``max_attempts`` times. An answer that still leaves a doubt says so in
    ``reason``. The engine refuses anything but a read, so a query can find the wrong
    thing but cannot change or leave the graph.
    """

    name = "text_to_query_answerer"

    def __init__(self, graph: QueryableGraph, llm: LLM, *, max_attempts: int = 3, max_types: int = 20) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        self.graph = graph
        self.llm = llm
        self.max_attempts = max_attempts
        self.max_types = max_types

    def answer(self, question: str) -> Answer:
        stored = self._stored_in(question)
        prompt: dict[str, Any] = {
            "language": "SPARQL" if self.graph.engine.language == "sparql" else "Cypher",
            "graph": self.describe(question),
            "stored": [f"'{value}' is {', '.join(places[:4])}" for value, places in stored.items()] or "(none)",
            "examples": self._examples,
            "question": question,
        }
        attempts: list[Attempt] = []
        last = _Tried()
        for _ in range(self.max_attempts):
            try:
                reply = self.llm.ask("text_to_query", feedback=_feedback(attempts, last), **prompt).value
            except OutputError as unusable:
                return Answer(question, "failed", attempts=tuple(attempts), reason=str(unusable))
            if reply is None:
                return Answer(question, "unanswerable", attempts=tuple(attempts),
                              reason="the model finds nothing in the graph that could answer this")
            query = self._turned(str(reply))
            if attempts and query == attempts[-1].query:
                break
            last = self._try(query, question)
            attempts.append(Attempt(query, last.problem))
            if not last.problem:
                break
        if last.result is None:
            status: Status = "unanswerable" if last.not_stored else "failed"
            return Answer(question, status, attempts=tuple(attempts), reason=last.problem)
        rows = tuple(tuple(self.graph.readable(value) for value in row) for row in last.result.rows)
        cut = f"only the first {len(rows)} rows" if last.result.truncated else ""
        return Answer(question, "answered", rows, attempts[-1].query, attempts=tuple(attempts),
                      reason="; ".join(filter(None, (last.problem, cut))))

    def _turned(self, query: str) -> str:
        try:
            return self.graph.schema.turned(query, self.graph.engine.language)
        except QueryError:  # it cannot be read; the engine will say why
            return query

    def _try(self, query: str, question: str) -> _Tried:
        engine = self.graph.engine
        try:
            if wrong_names := self.graph.schema.problems(query, engine.language):
                return _Tried("; ".join(wrong_names))
            if unknown := self.graph.unknown_values(query):
                return _Tried("; ".join(unknown), not_stored=True)
            if engine.explain(query).cartesian:
                return _Tried("two parts of the query share no variable, so every row of one is paired with every row of the other")
            result = engine.execute(query)
        except QueryError as refused:
            late = _LATE_FILTER.search(query) if engine.language == "cypher" else None
            return _Tried(f"{refused}{_FILTER_FIRST if late else ''}")
        doubts = [f"the question does not mention '{text}'" for text in _unasked(query, question)]
        doubts += [f"the question names '{text}', which the query does not look for" for text in self._unused(query, question)]
        if all(value in (0, None) for row in result.rows for value in row):  # a count or sum of nothing is one row
            doubts.append("the query finds nothing")
        return _Tried("; ".join(doubts), result)

    def _unused(self, query: str, question: str) -> list[str]:
        """The stored texts a question names, spelled as they are stored, of which a query uses not one word."""

        used = {word.casefold() for word in words(query)}
        first = words(question)[:1]
        return [value for value in self._stored_in(question)
                if value in question and value[:1].isupper() and words(value) != first
                and not used & {word.casefold() for word in words(value)}]

    # ----------------------------------------------------------------- stored values
    def _stored_in(self, question: str) -> dict[str, tuple[str, ...]]:
        """The stored texts whose words the question contains, with where each is stored."""

        asked = [word.casefold() for word in words(question)]
        found = [value for _, name in longest_names(asked, self._by_words, max_words=8) for value in self._by_words[name]]
        return {value: self.graph.values[value] for value in dict.fromkeys(found[:12])}

    @cached_property
    def _by_words(self) -> dict[tuple[str, ...], list[str]]:
        found: dict[tuple[str, ...], list[str]] = defaultdict(list)
        for value in self.graph.values:
            if 0 < len(name := tuple(word.casefold() for word in words(value))) <= 8:
                found[name].append(value)
        return dict(found)

    # ----------------------------------------------------------------- what the model is shown
    def describe(self, question: str) -> str:
        """The names a query may use. In a graph with many types, those nearest to the question."""

        schema, sparql = self.graph.schema, self.graph.engine.language == "sparql"
        kept = self._types_for(question)
        prefix = "kg:" if sparql else ""
        lines = [f"PREFIX kg: <{SCHEMA}>", ""] if sparql else []
        lines.append("Types and their properties:")
        for name in kept:
            fields = ", ".join(self._field(item, prefix) for item in schema.fields[name])
            lines.append(f"{prefix}{name if sparql else quoted(name)}: {fields or '(none)'}")
        lines += ["", "Relationships:"]
        for link in schema.links:
            if link.source in kept and link.target in kept:
                fields = ", ".join(self._field(item, "") for item in link.fields) if not sparql else ""
                lines.append(link.pattern(self.graph.engine.language, "a", "b") + (f", which has {fields}" if fields else ""))
        return "\n".join(lines)

    def _types_for(self, question: str) -> list[str]:
        schema = self.graph.schema
        if len(schema.fields) <= self.max_types:
            return list(schema.fields)
        asked = {word.casefold().rstrip("s") for word in words(question)}
        score: dict[str, float] = {name: 0.0 for name in schema.fields}
        for name, fields in schema.fields.items():
            named = {part.casefold().rstrip("s") for text in (name, *(item.name for item in fields)) for part in _parts(text)}
            score[name] += len(asked & named)
        for places in self._stored_in(question).values():
            for place in places:
                score[place.partition(".")[0]] += 1
        for link in schema.links:
            near = 1.0 if asked & {part.casefold().rstrip("s") for part in _parts(link.name)} else 0.0
            for one, other in ((link.source, link.target), (link.target, link.source)):
                score[one] += near + (0.5 if score[other] >= 1 else 0.0)
        best = sorted(schema.fields, key=lambda name: (-score[name], -schema.counts.get(name, 0), name))
        return sorted(best[: self.max_types])

    @staticmethod
    def _field(item: Field, prefix: str) -> str:
        examples = f", such as '{item.examples[0]}'" if item.kind == "text" and item.examples else ""
        return f"{prefix}{item.name if prefix else quoted(item.name)} ({item.kind}{examples})"

    @cached_property
    def _examples(self) -> str:
        """Three queries over this graph's commonest relationship, so that every name in them is real."""

        schema, sparql = self.graph.schema, self.graph.engine.language == "sparql"
        for link in sorted(schema.links, key=lambda item: -item.count):
            start, end = (self._name_field(name) for name in (link.source, link.target))
            if start is None or end is None or not end.examples or link.source == link.target:
                continue
            pattern = link.pattern(self.graph.engine.language, "a", "b")
            value = end.examples[0].replace("\\", "\\\\").replace("'", "\\'")
            if sparql:
                return "\n".join([
                    f"PREFIX kg: <{SCHEMA}>",
                    f"SELECT ?name WHERE {{ {pattern} . ?b kg:{end.name} '{value}' . ?a kg:{start.name} ?name }}", "",
                    f"PREFIX kg: <{SCHEMA}>",
                    f"SELECT ?name (COUNT(?a) AS ?count) WHERE {{ {pattern} . ?b kg:{end.name} ?name }} "
                    "GROUP BY ?b ?name ORDER BY DESC(?count) LIMIT 1", "",
                    f"PREFIX kg: <{SCHEMA}>",
                    f"SELECT ?name WHERE {{ {pattern} . ?b kg:{end.name} ?name }} GROUP BY ?b ?name HAVING (COUNT(?a) > 1000)",
                ])
            return "\n".join([
                f"MATCH {pattern} WHERE b.{quoted(end.name)} = '{value}' RETURN a.{quoted(start.name)}",
                f"MATCH {pattern} RETURN b.{quoted(end.name)}, count(a) AS count ORDER BY count DESC LIMIT 1",
                f"MATCH {pattern} WITH b, count(a) AS count WHERE count > 1000 RETURN b.{quoted(end.name)}",
            ])
        return "(none)"

    def _name_field(self, kind: str) -> Field | None:
        fields = {item.name.casefold(): item for item in self.graph.schema.fields[kind]}
        return next((fields[name] for name in _NAME_FIELDS if name in fields), None)


def _parts(name: str) -> list[str]:
    return re.findall(r"[A-Z]?[a-z]+|[A-Z]+|\d+", name)


def _unasked(query: str, question: str) -> list[str]:
    """The texts a query compares with of which the question holds not one word."""

    from rapidfuzz import fuzz

    asked = [word.casefold() for word in words(question)]
    return [text for text in dict.fromkeys(text_literals(query))
            if re.match(r"[^\W\d]", text) and not text.startswith(SCHEMA)
            and not any(fuzz.ratio(word.casefold(), other) >= 75 for word in words(text) for other in asked)]


def _feedback(attempts: list[Attempt], last: _Tried) -> str:
    if not attempts:
        return ""
    then = "If you are sure it is right, send it again unchanged." if last.result is not None else "Write a better one."
    return f"Your last query was:\n{attempts[-1].query}\n\nWhat is wrong with it: {last.problem}.\n{then}"


__all__ = ["TextToQueryAnswerer"]
