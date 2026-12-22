"""The query port: read-only questions to a graph, and the one shape every engine answers in.

An engine speaks one language and never changes the graph, writes a file or
leaves the machine. Bounds are part of the port (:class:`QueryLimits`) because the
callers this serves next, language models and agents, send queries nobody has read.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, time
from decimal import Decimal
from math import isnan
from typing import Any, Literal, Protocol, runtime_checkable

QueryLanguage = Literal["sparql", "cypher"]


class QueryError(ValueError):
    """The query was not answered; the message says why and what to change."""


class QueryRefused(QueryError):
    """The query would write, or reach outside the graph. Nothing was run."""


class QueryInvalid(QueryError):
    """The engine could not parse the query, or it names something the engine does not have."""


class QueryTimeout(QueryError):
    """The query ran longer than :attr:`QueryLimits.timeout_seconds`."""


@dataclass(frozen=True, slots=True)
class QueryLimits:
    """How many rows an answer may have, and how long the engine may take."""

    max_rows: int = 1000
    timeout_seconds: float = 30.0

    def __post_init__(self) -> None:
        if self.max_rows < 1 or self.timeout_seconds <= 0:
            raise ValueError("max_rows must be at least 1 and timeout_seconds more than 0")


@dataclass(frozen=True, slots=True)
class ResultSet:
    """Rows of plain values: text, numbers, booleans, ``None``, lists and dictionaries.

    An IRI is its text, a date is ISO 8601 text, and a node or relationship is a
    dictionary of its ``id``, ``labels`` or ``type``, and ``properties``.
    ``truncated`` means the graph holds more rows than ``QueryLimits.max_rows``.
    """

    columns: tuple[str, ...]
    rows: tuple[tuple[Any, ...], ...]
    truncated: bool = False

    def records(self) -> list[dict[str, Any]]:
        return [dict(zip(self.columns, row, strict=True)) for row in self.rows]

    def same_rows(self, other: ResultSet, *, ordered: bool = False) -> bool:
        """Whether both hold the same rows, counting repeats; column names are not compared.

        Row order counts only when ``ordered``: without ORDER BY, no engine promises one.
        """

        if self.truncated or other.truncated:
            raise ValueError("a truncated result cannot be compared; raise QueryLimits.max_rows")
        mine, theirs = ([_comparable(row) for row in result.rows] for result in (self, other))
        return mine == theirs if ordered else Counter(mine) == Counter(theirs)


@dataclass(frozen=True, slots=True)
class QueryPlan:
    """How an engine would run a query.

    ``cartesian`` marks a plan that pairs every row of one part with every row of
    another because nothing connects them, the usual cause of a query that never ends.
    """

    text: str
    cartesian: bool


@runtime_checkable
class QueryEngine(Protocol):
    """Answers read-only queries in one language over one graph."""

    name: str
    language: QueryLanguage
    limits: QueryLimits

    def execute(self, query: str, parameters: Mapping[str, Any] | None = None) -> ResultSet:
        """The rows of ``query``. Values belong in ``parameters``, never in the query's text."""

    def explain(self, query: str) -> QueryPlan:
        """The plan of ``query``, without running it."""


def plain_scalar(value: Any) -> Any:
    """A scalar as every engine returns it: exact numbers as ``int`` or ``float``, dates as ISO 8601 text."""

    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, datetime | date | time):
        return value.isoformat()
    if value is None or isinstance(value, bool | int | float):
        return value
    return str(value)


def _comparable(value: Any) -> tuple[Any, ...]:
    """A hashable form in which 1 equals 1.0, but neither equals "1" nor ``True``."""

    if isinstance(value, bool) or value is None:
        return (type(value).__name__, value)
    if isinstance(value, int | float):
        return ("number", "nan" if isnan(value) else value)
    if isinstance(value, Mapping):
        return ("map", frozenset((str(key), _comparable(item)) for key, item in value.items()))
    if isinstance(value, list | tuple):
        return ("list", tuple(_comparable(item) for item in value))
    return ("text", str(value))


__all__ = [
    "QueryEngine",
    "QueryError",
    "QueryInvalid",
    "QueryLanguage",
    "QueryLimits",
    "QueryPlan",
    "QueryRefused",
    "QueryTimeout",
    "ResultSet",
    "plain_scalar",
]
