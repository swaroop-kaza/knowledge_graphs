"""The agent memory port: what was said goes in, what is known at a given time comes out."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable

from knowledge_graphs.capabilities.graphrag.port import Context
from knowledge_graphs.capabilities.provenance_versioning.bitemporal import FactVersion, Time


@dataclass(frozen=True, slots=True)
class Episode:
    """Something ``actor`` said or wrote at ``time``."""

    episode_id: str
    text: str
    time: datetime
    actor: str


@dataclass(frozen=True, slots=True)
class Remembered:
    """An episode and the versions of facts it added, which include older facts that it ended."""

    episode: Episode
    facts: tuple[FactVersion, ...]


@runtime_checkable
class Memory(Protocol):
    """Remembers across conversations. A fact that changes is ended, not overwritten, so the past can still be asked about."""

    @property
    def name(self) -> str:
        """The name it is registered under."""

    def add_episode(self, text: str, *, time: Time | None = None, actor: str = "user") -> Remembered:
        """Remember what was said. ``time`` is when, now unless given."""

    def search(self, query: str, *, as_of: Time | None = None) -> Context:
        """The facts that held at ``as_of``, now unless given, and the episodes that bear on ``query``."""

    def forget(self, *, about: str = "", before: Time | None = None) -> int:
        """Erase episodes that name ``about`` or are older than ``before``, and every fact that rests on them alone.

        Returns how many episodes went. Unlike a fact that ends, what is forgotten cannot be asked for again.
        """


__all__ = ["Episode", "Memory", "Remembered"]
