"""Keys inferred from column values: the one implementation every profiler uses."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any


def column_values(records: Sequence[Mapping[str, Any]], column: str) -> set[str]:
    """The distinct non-empty values of ``column``, as strings (``None`` and ``""`` are empty)."""

    return {str(row.get(column)) for row in records if row.get(column) not in (None, "")}


def infer_foreign_keys(
    records: Sequence[Mapping[str, Any]],
    primary_keys: Sequence[str],
) -> list[tuple[str, str]]:
    """``(column, primary_key)`` for every ``*_id`` column whose values all occur in that primary key.

    Columns are visited in sorted order, so the result is deterministic; a column
    that fits several primary keys is paired with each of them.
    """

    if not records or not primary_keys:
        return []
    values_by_key = {key: column_values(records, key) for key in primary_keys}
    foreign_keys: list[tuple[str, str]] = []
    for column in sorted({key for row in records for key in row}):
        if not column.endswith("_id") or column in primary_keys:
            continue
        values = column_values(records, column)
        for primary_key, primary_values in values_by_key.items():
            if values and values <= primary_values:
                foreign_keys.append((column, primary_key))
    return foreign_keys


__all__ = ["column_values", "infer_foreign_keys"]
