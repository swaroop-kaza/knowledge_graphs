"""Did converting a record to a graph keep what the record says, and add nothing?

Both sides are values without their field names, because mappers rightly rename fields.
A value counts as the same when only its notation changed: ``10040`` and ``"10040"``,
or one moment written with and without a time zone. A changed value does not: ``07030``
read as the number 7030 is lost.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from knowledge_graphs.capabilities.evaluation_metrics.statistics import (
    Measure,
    harmonic_mean,
    share_of_sums,
)

_NUMBER = re.compile(r"-?(0|[1-9]\d*)(\.\d+)?")
_MOMENT = re.compile(r"\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}.*)?")

FIDELITY_COLUMNS = ("kept", "in_source", "supported", "stated")


def leaves(value: Any) -> Iterator[Any]:
    """The single values inside ``value``: a list's items and a mapping's values, to any depth."""

    if isinstance(value, Mapping):
        value = value.values()
    elif not isinstance(value, list | tuple | set | frozenset):
        if value is not None and value != "":
            yield value
        return
    for item in value:
        yield from leaves(item)


def comparable(value: Any) -> str:
    """One spelling for every notation of the same value."""

    if isinstance(value, bool):
        return str(value).lower()
    text = " ".join(str(value).split())
    if _NUMBER.fullmatch(text):
        return format(Decimal(text).normalize(), "f")
    if _MOMENT.fullmatch(text):
        try:
            moment = datetime.fromisoformat(text)
        except ValueError:
            return text
        return (moment.replace(tzinfo=UTC) if moment.tzinfo is None else moment.astimezone(UTC)).isoformat()
    return text


def fidelity_row(source: Iterable[Any], graph: Iterable[Any]) -> tuple[int, int, int, int]:
    """One record's counts, in :data:`FIDELITY_COLUMNS` order.

    Each value of the source counts as often as it occurs there. The graph may say a thing
    twice, so its side counts distinct values: how many it states, and how many the source has.
    """

    wanted = Counter(comparable(value) for value in leaves(list(source)))
    stated = Counter(comparable(value) for value in leaves(list(graph)))
    kept = sum(min(count, stated[value]) for value, count in wanted.items())
    return kept, wanted.total(), sum(1 for value in stated if value in wanted), len(stated)


_recall, _precision = share_of_sums(0, 1), share_of_sums(2, 3)
FIDELITY_MEASURE = Measure(
    columns=FIDELITY_COLUMNS,
    statistics={
        "value_f1": harmonic_mean(_precision, _recall),
        "source_values_kept": _recall,
        "graph_values_from_source": _precision,
    },
)
"""``source_values_kept`` falls when a value is lost or changed, ``graph_values_from_source`` when one is added."""


__all__ = ["FIDELITY_COLUMNS", "FIDELITY_MEASURE", "comparable", "fidelity_row", "leaves"]
