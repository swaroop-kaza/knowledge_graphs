"""The retrieval port: a question in, the facts and passages that bear on it out, each traceable to its source."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from knowledge_graphs.domain.models import SourceRecord


@dataclass(frozen=True, slots=True)
class Passage:
    """A piece of a document. ``start`` and ``end`` are its place in the document ``source_id`` names."""

    passage_id: str
    text: str
    source_id: str
    start: int = 0
    end: int = 0

    @classmethod
    def from_source(cls, source: SourceRecord) -> Passage:
        """A document, or one of the pieces ``sentence_chunker`` cuts it into."""

        text = source.content or ""
        start = int(source.metadata.get("chunk_start", 0))
        return cls(source.source_id, text, str(source.metadata.get("chunk_of", source.source_id)), start, start + len(text))


@dataclass(frozen=True, slots=True)
class Fact:
    """One statement of the graph. ``object_id`` is ``None`` when the object is a value, not an entity.

    ``passages`` are the passages the statement was read from, where the graph recorded them.
    """

    fact_id: str
    subject_id: str
    subject: str
    predicate: str
    object: str
    object_id: str | None = None
    passages: tuple[str, ...] = ()

    def sentence(self) -> str:
        return f"{self.subject} {self.predicate} {self.object}"


@dataclass(frozen=True, slots=True)
class Summary:
    """What a group of closely linked entities is about, and the facts it was written from.

    ``written_by`` is ``facts`` when it only lists them, else the model that wrote the text.
    """

    summary_id: str
    text: str
    entity_ids: tuple[str, ...]
    fact_ids: tuple[str, ...]
    written_by: str = "facts"


@dataclass(frozen=True, slots=True)
class Context:
    """What was retrieved for a question, each list best first.

    ``seeds`` are the entities the search started from. ``scores`` holds the score of every
    returned item by its id; scores order one retriever's items and mean nothing across retrievers.
    Everything returned exists in the index: a retriever selects, it never writes.
    """

    question: str
    retriever: str
    seeds: tuple[str, ...] = ()
    facts: tuple[Fact, ...] = ()
    passages: tuple[Passage, ...] = ()
    summaries: tuple[Summary, ...] = ()
    scores: Mapping[str, float] = field(default_factory=dict)


@runtime_checkable
class GraphRetriever(Protocol):
    """Finds what an index holds about a question."""

    name: str

    def retrieve(self, question: str) -> Context:
        """The same question over the same index always gives the same context."""


__all__ = ["Context", "Fact", "GraphRetriever", "Passage", "Summary"]
