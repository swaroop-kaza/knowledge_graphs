"""Fixed-size batches."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import TypeVar

T = TypeVar("T")


def chunks(items: Sequence[T], batch_size: int) -> Iterator[list[T]]:
    """Consecutive slices of at most ``batch_size`` items."""
    if batch_size < 1:
        raise ValueError("batch_size must be at least 1.")
    for start in range(0, len(items), batch_size):
        yield list(items[start : start + batch_size])
