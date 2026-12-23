"""Confidence intervals and significance tests for evaluation metrics — the one place they are computed.

Benchmarks score every technique on the same items, so comparisons are paired:
:func:`paired_comparison` resamples items, never techniques, and reports the
difference with its bootstrap interval and a paired permutation test. Many
planned comparisons are corrected together with :func:`holm_adjust`, and
:func:`equivalent` says whether a difference is too small to matter.

A *statistic* here is any function of the per-item rows (an ``items x columns``
array) that returns one number: a mean for per-item scores, or a micro F1 from
per-item counts. Resampling rows keeps each item's values together.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from knowledge_graphs.capabilities.evaluation_metrics.port import MetricValue

Statistic = Callable[[np.ndarray], float]

BOOTSTRAP_RESAMPLES = 10_000
"""Resamples for benchmark intervals and tests (docs/benchmarks.md, Statistics)."""


def wilson_score_interval(successes: int, total: int, *, z: float = 1.96) -> tuple[float, float]:
    """Compute a Wilson score confidence interval for a binomial proportion."""

    if total <= 0:
        return 0.0, 0.0
    phat = successes / total
    denominator = 1 + z**2 / total
    center = (phat + z**2 / (2 * total)) / denominator
    margin = (
        z
        * math.sqrt((phat * (1 - phat) + z**2 / (4 * total)) / total)
        / denominator
    )
    return max(0.0, center - margin), min(1.0, center + margin)


def _rows(items: Any) -> np.ndarray:
    rows = np.asarray(items, dtype=float)
    if rows.ndim == 1:
        rows = rows[:, None]
    if rows.ndim != 2 or rows.shape[0] == 0:
        raise ValueError("statistics need at least one item, given as a sequence of rows")
    return rows


def _percentile_interval(estimates: np.ndarray, confidence: float) -> tuple[float, float]:
    tail = (1 - confidence) / 2
    low, high = np.quantile(estimates, [tail, 1 - tail])
    return float(low), float(high)


def mean_statistic(rows: np.ndarray) -> float:
    """The mean of the first column: the statistic for per-item scores."""

    return float(rows[:, 0].mean())


def bootstrap_interval(
    items: Any,
    statistic: Statistic = mean_statistic,
    *,
    iterations: int = BOOTSTRAP_RESAMPLES,
    confidence: float = 0.95,
    seed: int = 13,
) -> tuple[float, float]:
    """Percentile bootstrap interval of ``statistic``, resampling items with replacement."""

    rows = _rows(items)
    rng = np.random.default_rng(seed)
    n = rows.shape[0]
    estimates = np.fromiter(
        (statistic(rows[rng.integers(0, n, n)]) for _ in range(iterations)), dtype=float, count=iterations
    )
    return _percentile_interval(estimates, confidence)


def bootstrap_mean_interval(
    values: Sequence[float],
    *,
    iterations: int = 1000,
    confidence: float = 0.95,
    seed: int = 13,
) -> tuple[float, float]:
    """Bootstrap a confidence interval around the sample mean."""

    if not values:
        return 0.0, 0.0
    return bootstrap_interval(values, iterations=iterations, confidence=confidence, seed=seed)


def mean_with_ci(
    name: str, values: Sequence[float], *, lower: float | None = None, upper: float | None = None
) -> MetricValue:
    """Mean with a normal-approximation 95% interval, clipped to the metric's range."""
    n = len(values)
    if n == 0:
        raise ValueError(f"{name}: no observations")
    mean = math.fsum(values) / n
    ci = None
    if n > 1:
        sd = math.sqrt(math.fsum((v - mean) ** 2 for v in values) / (n - 1))
        half = 1.96 * sd / math.sqrt(n)
        lo, hi = mean - half, mean + half
        if lower is not None:
            lo = max(lo, lower)
        if upper is not None:
            hi = min(hi, upper)
        ci = (lo, hi)
    return MetricValue(name, mean, n, ci)


@dataclass(frozen=True)
class PairedComparison:
    """Technique A against technique B on the same items: ``difference`` is A minus B."""

    a: str
    b: str
    estimate_a: float
    estimate_b: float
    difference: float
    ci95: tuple[float, float]
    p_value: float
    n: int
    iterations: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "a": self.a,
            "b": self.b,
            "estimate_a": self.estimate_a,
            "estimate_b": self.estimate_b,
            "difference": self.difference,
            "ci95": list(self.ci95),
            "p_value": self.p_value,
            "n": self.n,
            "iterations": self.iterations,
        }


def paired_comparison(
    a_items: Any,
    b_items: Any,
    statistic: Statistic = mean_statistic,
    *,
    names: tuple[str, str] = ("a", "b"),
    iterations: int = BOOTSTRAP_RESAMPLES,
    confidence: float = 0.95,
    seed: int = 13,
) -> PairedComparison:
    """Compare two techniques scored on the same items, in the same order.

    The interval is a paired bootstrap: each resample draws items with replacement
    and recomputes both statistics on the same draw. The p-value is a two-sided
    paired permutation test: each permutation swaps A's and B's rows for a random
    half of the items, which for a mean is the sign-flip test on the per-item
    differences. ``p = (1 + extreme permutations) / (1 + iterations)``, so it is
    never zero.
    """

    a_rows, b_rows = _rows(a_items), _rows(b_items)
    if a_rows.shape != b_rows.shape:
        raise ValueError(f"paired items must align: {a_rows.shape} != {b_rows.shape}")
    n = a_rows.shape[0]
    estimate_a, estimate_b = statistic(a_rows), statistic(b_rows)
    observed = estimate_a - estimate_b

    rng = np.random.default_rng(seed)
    differences = np.empty(iterations)
    for index in range(iterations):
        draw = rng.integers(0, n, n)
        differences[index] = statistic(a_rows[draw]) - statistic(b_rows[draw])

    extreme = 0
    for _ in range(iterations):
        swap = rng.random(n) < 0.5
        permuted_a = np.where(swap[:, None], b_rows, a_rows)
        permuted_b = np.where(swap[:, None], a_rows, b_rows)
        if abs(statistic(permuted_a) - statistic(permuted_b)) >= abs(observed) - 1e-12:
            extreme += 1

    return PairedComparison(
        a=names[0],
        b=names[1],
        estimate_a=estimate_a,
        estimate_b=estimate_b,
        difference=observed,
        ci95=_percentile_interval(differences, confidence),
        p_value=(1 + extreme) / (1 + iterations),
        n=n,
        iterations=iterations,
    )


def holm_adjust(p_values: Mapping[str, float]) -> dict[str, float]:
    """Holm's step-down adjustment of a family of p-values, returned in the input's order.

    The planned comparisons of one benchmark are one family. An adjusted value
    below the significance level means the comparison holds with the family-wise
    error rate kept at that level.
    """

    ordered = sorted(p_values.items(), key=lambda item: (item[1], item[0]))
    m = len(ordered)
    adjusted: dict[str, float] = {}
    running = 0.0
    for rank, (key, p_value) in enumerate(ordered):
        running = max(running, min(1.0, (m - rank) * p_value))
        adjusted[key] = running
    return {key: adjusted[key] for key in p_values}


@dataclass(frozen=True)
class Measure:
    """What the row of numbers scored for one item means, and the statistics a benchmark may take of such rows.

    ``proportions`` names the statistics that are the share of items whose column is 1; they
    get a Wilson interval, which stays honest at 0% and 100%, and every other statistic a
    bootstrap. ``units`` says how a statistic is written: ``points`` (a share, times 100),
    ``ms`` or ``log10 ms`` (a mean of logarithms, so that a difference is a ratio).
    """

    columns: tuple[str, ...]
    statistics: Mapping[str, Statistic]
    proportions: Mapping[str, str] = field(default_factory=dict)
    lower_is_better: frozenset[str] = frozenset()
    units: Mapping[str, str] = field(default_factory=dict)

    def estimates(self, rows: Any) -> dict[str, float]:
        table = _rows(rows)
        return {name: statistic(table) for name, statistic in self.statistics.items()}

    def interval(self, name: str, rows: Any, *, iterations: int = BOOTSTRAP_RESAMPLES, seed: int = 13) -> tuple[float, float]:
        table = _rows(rows)
        if name in self.proportions:
            hits = table[:, self.columns.index(self.proportions[name])]
            return wilson_score_interval(int(hits.sum()), len(hits))
        return bootstrap_interval(table, self.statistics[name], iterations=iterations, seed=seed)

    def unit(self, name: str) -> str:
        return self.units.get(name, "points")


def column_mean(index: int) -> Statistic:
    """The mean of one column of the rows."""

    return lambda rows: float(rows[:, index].mean())


def column_quantile(index: int, share: float) -> Statistic:
    """A quantile of one column of the rows: 0.5 is the median."""

    return lambda rows: float(np.quantile(rows[:, index], share))


def share_of_sums(part: int, whole: int) -> Statistic:
    """The sum of one column divided by the sum of another; 0 when the second is 0."""

    def share(rows: np.ndarray) -> float:
        total = float(rows[:, whole].sum())
        return float(rows[:, part].sum()) / total if total else 0.0

    return share


def harmonic_mean(first: Statistic, second: Statistic) -> Statistic:
    """F1 of two statistics, such as a precision and a recall."""

    def mean(rows: np.ndarray) -> float:
        a, b = first(rows), second(rows)
        return 2 * a * b / (a + b) if a + b else 0.0

    return mean


def equivalent(interval: tuple[float, float], margin: float) -> bool:
    """True when the whole interval of a difference lies inside ``(-margin, margin)``."""

    if margin <= 0:
        raise ValueError("an equivalence margin must be positive")
    low, high = interval
    return -margin < low and high < margin


__all__ = [
    "BOOTSTRAP_RESAMPLES",
    "Measure",
    "PairedComparison",
    "Statistic",
    "bootstrap_interval",
    "bootstrap_mean_interval",
    "column_mean",
    "column_quantile",
    "equivalent",
    "harmonic_mean",
    "holm_adjust",
    "mean_statistic",
    "mean_with_ci",
    "paired_comparison",
    "share_of_sums",
    "wilson_score_interval",
]
