"""Numbers from model output and JSON payloads."""

from __future__ import annotations

from typing import SupportsFloat


def as_float(value: object, default: float | None = None) -> float:
    """``float(value)`` for numbers, numeric strings and NumPy scalars.

    Models return ``numpy.float32`` scores, which are not ``float`` instances, so an
    ``isinstance(value, int | float)`` check silently drops them. Without ``default``,
    a value that is not numeric raises ``TypeError``.
    """
    if isinstance(value, SupportsFloat | str) and not isinstance(value, bool):
        try:
            return float(value)
        except ValueError:
            pass
    if default is None:
        raise TypeError(f"not a number: {value!r}")
    return default


def unit_score(value: object) -> float:
    """A score in [0, 1]: 0-100 scales are divided down, negatives and non-numbers become 0."""

    score = as_float(value, 0.0)
    if score > 1.0:
        return min(score / 100.0, 1.0)
    return max(score, 0.0)
