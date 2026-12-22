"""The reference-graph port: look names up in a public graph, and read what it says about them."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, Protocol, runtime_checkable

from knowledge_graphs.domain.graph_objects import PropertyGraph

ValueType = Literal["entity", "text", "number", "time", "coordinate"]


@dataclass(frozen=True, slots=True)
class ReferenceEntity:
    """What the graph calls one thing.

    ``complete`` is false for a thing the copy knows only by name, because an entity it
    holds points to it. Its facts are unknown, which is not the same as having none.
    ``popularity`` only orders candidates (for Wikidata, the number of Wikipedia and
    sister-project pages); it says nothing about which one a text means.
    """

    entity_id: str
    label: str
    iri: str
    description: str = ""
    aliases: tuple[str, ...] = ()
    popularity: int = 0
    revision: str = ""
    complete: bool = True


@dataclass(frozen=True, slots=True)
class ReferenceFact:
    """One statement. ``value`` is an entity id when ``value_type`` is ``entity``.

    ``qualifiers`` narrow it (from when, until when, in what role) as
    ``(property name, value as text)``. A fact with an end date was true, and is not now.
    """

    subject: str
    property_id: str
    property_label: str
    value: str | int | float
    value_type: ValueType
    unit: str = ""
    qualifiers: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True, slots=True)
class ReferenceMatch:
    """An entity a name may mean, the name that matched, and whether that is its label or an alias."""

    entity: ReferenceEntity
    matched: str
    kind: Literal["label", "alias"]
    exact: bool


@dataclass(frozen=True, slots=True)
class SnapshotVersion:
    """Which copy answered. A result that used the graph records this."""

    source: str
    version: str
    retrieved_at: str
    sha256: str
    entities: int


@runtime_checkable
class ReferenceKG(Protocol):
    """A public knowledge graph behind one interface, answering only from its local copy."""

    name: str

    def lookup(self, text: str, *, limit: int = 10) -> tuple[ReferenceMatch, ...]:
        """The entities ``text`` may name, best first; empty when the copy has none."""

    def entity(self, entity_id: str) -> ReferenceEntity:
        """One entity; ``KeyError`` when the copy does not know the id."""

    def facts(self, entity_id: str) -> tuple[ReferenceFact, ...]:
        """What the graph holds to be true of an entity, without statements it marks as outdated or wrong."""

    def subgraph(self, entity_ids: Sequence[str], *, depth: int = 1) -> PropertyGraph:
        """Everything within ``depth`` steps of the entities, following facts in either direction."""

    def version(self) -> SnapshotVersion:
        """The copy that answers."""


__all__ = [
    "ReferenceEntity",
    "ReferenceFact",
    "ReferenceKG",
    "ReferenceMatch",
    "SnapshotVersion",
    "ValueType",
]
