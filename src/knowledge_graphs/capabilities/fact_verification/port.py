"""The fact verification port: a claim in, a verdict with its evidence out."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol, runtime_checkable

Outcome = Literal["supported", "refuted", "unknown"]


@dataclass(frozen=True, slots=True)
class Claim:
    """A statement about one thing. ``text`` is the sentence it was made in, if there was one."""

    subject: str
    predicate: str
    object: str
    negated: bool = False
    text: str = ""

    def sentence(self) -> str:
        said = f"{self.subject} {self.predicate} {self.object}"
        return self.text or (f"It is not true that {said}" if self.negated else said)


@dataclass(frozen=True, slots=True)
class Verdict:
    """What a graph says about a claim. ``evidence`` holds the ids of the facts and passages it rests on.

    ``unknown`` means that the graph does not settle it, which is not a sign that the claim
    is false: most of what is true is in no graph.
    """

    claim: Claim
    outcome: Outcome
    reason: str
    evidence: tuple[str, ...] = ()


@runtime_checkable
class FactVerifier(Protocol):
    """Checks claims against a graph. A claim it cannot read or settle is ``unknown``, never an error."""

    @property
    def name(self) -> str:
        """The name it is registered under."""

    def verify(self, claim: Claim) -> Verdict:
        """What the graph says about ``claim``, and the facts it says it with."""


__all__ = ["Claim", "FactVerifier", "Outcome", "Verdict"]
