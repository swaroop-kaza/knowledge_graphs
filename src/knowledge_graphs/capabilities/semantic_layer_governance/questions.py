"""Answer a question in plain words through the semantic layer: a model picks the terms, never the query."""

from __future__ import annotations

import re
from typing import Any

from knowledge_graphs.capabilities.kgqa.port import Answer, Attempt
from knowledge_graphs.capabilities.semantic_layer_governance.policies import NotPermitted
from knowledge_graphs.capabilities.semantic_layer_governance.port import (
    BusinessTerm,
    Request,
    TermAnswer,
    TermError,
)
from knowledge_graphs.capabilities.semantic_layer_governance.terms import BusinessSemanticLayer
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.policy import Principal
from knowledge_graphs.llm import LLM
from knowledge_graphs.llm.types import OutputError

_MOST = re.compile(r"\b(most|highest|largest|biggest|best|longest)\b", re.IGNORECASE)
_LEAST = re.compile(r"\b(fewest|least|lowest|smallest|worst|shortest)\b", re.IGNORECASE)
_SOME = re.compile(r"\b(\w+est|most|least|top|bottom|first|last|leading|main|favou?rite|\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b", re.IGNORECASE)


@variant(
    "semantic_layer_governance",
    "semantic_layer",
    name="semantic_layer_answerer",
    role="question_answerer",
    kind="llm",
    requires=("ollama",),
    sources=[
        "s2f70367c22b",  # Ontology vs Knowledge Graph vs Semantic Layer: What Each One Lets an AI Agent Answer (2026)
        "s05386d3e1c9",  # Semantic Layers Grow Up: Dell, Snowflake, and the New Context Contract for Agents (2026)
    ],
)
class SemanticLayerAnswerer:
    """A language model turns the question into a request such as ``revenue by genre top 5``.

    The model chooses among terms people have defined, so it cannot join the wrong things or
    add up the wrong column; it can still choose the wrong term. What the layer cannot read
    goes back to the model with the reason, and so does a request that leaves out a name the
    question gives or settles what a name stands for; if the model insists, it is answered
    with that doubt in ``reason``. The
    request behind an answer is in its last attempt.
    """

    name = "semantic_layer_answerer"

    def __init__(self, layer: BusinessSemanticLayer, llm: LLM, *, principal: Principal | None = None, max_attempts: int = 3) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        self.layer = layer
        self.llm = llm
        self.principal = principal
        self.max_attempts = max_attempts

    def answer(self, question: str) -> Answer:
        terms = self.layer.open_to(self.principal)
        stored = self._stored(question, terms)
        shown: dict[str, Any] = {
            "measures": self._measures(terms), "dimensions": [_described(term) for term in terms if term.kind == "dimension"],
            "examples": self._examples(terms), "question": question,
            "stored": [f"'{value}' is a {name}" for value, names in stored.items() for name in names] or "(none)"}
        attempts: list[Attempt] = []
        found: TermAnswer | None = None
        for _ in range(self.max_attempts):
            try:
                reply = self.llm.ask("term_request", feedback=_feedback(attempts, found), **shown).value
            except OutputError as unusable:
                return Answer(question, "failed", attempts=tuple(attempts), reason=str(unusable))
            if reply is None:
                return Answer(question, "unanswerable", attempts=tuple(attempts), reason="no defined term covers this question")
            if attempts and reply == attempts[-1].query:
                break  # it is sure
            found = None
            try:
                found = self.layer.ask(str(reply), self.principal)
                attempts.append(Attempt(str(reply), "; ".join(self._doubts(question, found.request, stored))))
            except NotPermitted as refused:
                return Answer(question, "failed", attempts=(*attempts, Attempt(str(reply), str(refused))), reason=str(refused))
            except TermError as wrong:
                attempts.append(Attempt(str(reply), str(wrong)))
            if found and not attempts[-1].problem:
                break
        if found is None:
            return Answer(question, "failed", attempts=tuple(attempts), reason=attempts[-1].problem)
        cut = f"only the first {len(found.rows)} rows" if found.truncated else ""
        return Answer(question, "answered", found.rows, found.query, attempts=tuple(attempts),
                      reason="; ".join(filter(None, (attempts[-1].problem, cut))))

    def _doubts(self, question: str, request: Request, stored: dict[str, list[str]]) -> list[str]:
        """What suggests that a request which works is not the one the question asks for."""

        found = [f"the question names '{value}', which the request does not use"
                 for value in self.layer.graph.overlooked(question, str(request)) if value in stored]
        for item in request.where:
            held = next((names for value, names in stored.items() if value.casefold() == item.value.casefold()), [])
            if len(held) > 1 and not any(name.casefold() in question.casefold() for name in held):
                found.append(f"'{item.value}' may be {' or '.join(held)}, and the question does not say which")
        for words, wrong, right in ((_LEAST, "top", "bottom"), (_MOST, "bottom", "top")):
            if request.limit and request.order == wrong and words.search(question) and not {_LEAST: _MOST, _MOST: _LEAST}[words].search(question):
                found.append(f"the question asks for '{words.search(question)[0]}', which is \"{right}\", not \"{wrong}\"")  # type: ignore[index]
        if request.limit and not _SOME.search(question):
            found.append(f"the question does not ask for only {request.limit}; leave out '{request.order} {request.limit}'")
        return found

    def _measures(self, terms: list[BusinessTerm]) -> list[str]:
        """Each measure with the dimensions that go with it, so that a request which cannot work is not even tried."""

        names = {term.name for term in terms}
        return [f"{_described(term)}. Goes with {', '.join(name for name in self.layer.splits(term.name) if name in names) or 'no dimension'}"
                for term in terms if term.kind == "measure"]

    def _stored(self, question: str, terms: list[BusinessTerm]) -> dict[str, list[str]]:
        """The values of the question that an open dimension holds, with the names of those dimensions."""

        places, names = self.layer.places(), {term.name for term in terms}
        found = {value: [name for place in stored for name in places.get(place, ()) if name in names]
                 for value, stored in self.layer.graph.stored_in(question).items()}
        return {value: list(dict.fromkeys(held)) for value, held in found.items() if held}

    def _examples(self, terms: list[BusinessTerm]) -> list[str]:
        """Requests in these very terms: a model copies the form of an example better than it follows a description."""

        names = {term.name for term in terms}
        for term in terms:
            goes_with = [name for name in self.layer.splits(term.name) if name in names] if term.kind == "measure" else []
            if len(goes_with) > 1:
                one, other = goes_with[0], goes_with[-1]
                return [term.name, f"{term.name} by {one}", f"{term.name} by {one} top 1", f"{term.name} by {other}, {one} bottom 3",
                        f"{term.name} by {one} where {other} = 'some value' top 5"]
        return [term.name for term in terms if term.kind == "measure"][:1]


def _described(term: BusinessTerm) -> str:
    return (f"{term.name}: {term.meaning}" + (f" ({term.unit})" if term.unit else "")
            + (f". Also called {', '.join(term.synonyms)}" if term.synonyms else ""))


def _feedback(attempts: list[Attempt], found: TermAnswer | None) -> str:
    if not attempts:
        return ""
    then = "If you are sure it is right, send it again unchanged." if found else "Write a better one."
    return f"Your last request was: {attempts[-1].query}\nWhat is wrong with it: {attempts[-1].problem}.\n{then}"


__all__ = ["SemanticLayerAnswerer"]
