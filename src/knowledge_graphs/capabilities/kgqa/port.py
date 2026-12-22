"""The question-answering port: a question in, an answer that shows what it rests on out."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, Protocol, runtime_checkable

Status = Literal["answered", "unanswerable", "failed"]
"""``unanswerable``: the graph does not hold what was asked. ``failed``: no usable answer was produced."""


@dataclass(frozen=True, slots=True)
class Attempt:
    """One thing that was tried, and why it was not the answer (empty for the one that was)."""

    query: str
    problem: str = ""


@dataclass(frozen=True, slots=True)
class Answer:
    """An answer and its grounds.

    ``rows`` are the answer, with entities by name; a question with one short answer has
    one row of one value. No rows from an ``answered`` question means the graph was asked
    and holds none, which is an answer. ``query`` is the query that gave them;
    ``evidence`` holds the ids of the facts and passages they were read from. An answered
    question always has one of the two.
    """

    question: str
    status: Status
    rows: tuple[tuple[Any, ...], ...] = ()
    query: str | None = None
    evidence: tuple[str, ...] = ()
    attempts: tuple[Attempt, ...] = ()
    reason: str = ""

    @property
    def text(self) -> str:
        """The rows on one line, or why there are none."""

        if self.status != "answered":
            return self.reason
        return "; ".join(", ".join(map(_written, row)) for row in self.rows) or "none"


def _written(value: Any) -> str:
    """A sum of prices is 2328.6, not 2328.6000000000026."""

    return f"{value:.12g}" if isinstance(value, float) else str(value)


@runtime_checkable
class QuestionAnswerer(Protocol):
    """Answers questions from one graph."""

    name: str

    def answer(self, question: str) -> Answer:
        """The answer, or a status that says there is none. A question is never a reason to raise."""


__all__ = ["Answer", "Attempt", "QuestionAnswerer", "Status"]
