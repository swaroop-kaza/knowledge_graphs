"""From per-item counts to estimates, intervals, paired comparisons and the spec's decision.

Every number comes from ``evaluation_metrics``: the statistic by the name the
spec gives, the intervals and tests from ``statistics``. This module decides
which comparisons to make and applies the decision rule as written.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from itertools import combinations
from typing import Any, Literal

from knowledge_graphs.benchmarks.spec import BenchmarkSpec
from knowledge_graphs.capabilities.evaluation_metrics.accuracy_metrics import (
    SPAN_STATISTICS,
    span_scores,
)
from knowledge_graphs.capabilities.evaluation_metrics.statistics import (
    BOOTSTRAP_RESAMPLES,
    PairedComparison,
    bootstrap_interval,
    equivalent,
    holm_adjust,
    paired_comparison,
)

SEED = 13
Outcome = Literal["best", "equivalent", "no_difference_detected"]


@dataclass(frozen=True)
class TechniqueResult:
    name: str
    estimate: float
    ci95: tuple[float, float]
    scores: dict[str, float]
    n: int


@dataclass(frozen=True)
class Comparison:
    """``a`` minus ``b`` on the spec's metric, with the Holm-adjusted p-value over all planned comparisons."""

    paired: PairedComparison
    p_holm: float
    significant: bool
    equivalent: bool

    def as_dict(self) -> dict[str, Any]:
        return {**self.paired.as_dict(), "p_holm": self.p_holm, "significant": self.significant,
                "equivalent": self.equivalent}


@dataclass(frozen=True)
class Decision:
    outcome: Outcome
    named: str | None
    statement: str


@dataclass(frozen=True)
class Analysis:
    metric: str
    techniques: list[TechniqueResult]
    comparisons: list[Comparison]
    decision: Decision
    iterations: int
    seed: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "metric": self.metric,
            "iterations": self.iterations,
            "seed": self.seed,
            "techniques": [asdict(result) for result in self.techniques],
            "comparisons": [comparison.as_dict() for comparison in self.comparisons],
            "decision": asdict(self.decision),
        }


def analyse(spec: BenchmarkSpec, rows: dict[str, Any], *, iterations: int = BOOTSTRAP_RESAMPLES) -> Analysis:
    """Analyse per-item count rows, one array per technique in spec order, all on the same items."""

    if spec.metric not in SPAN_STATISTICS:
        raise ValueError(f"{spec.id}: unknown metric {spec.metric!r}; one of {sorted(SPAN_STATISTICS)}")
    statistic = SPAN_STATISTICS[spec.metric]
    names = [entry.name for entry in spec.techniques]
    techniques = [
        TechniqueResult(
            name=name,
            estimate=statistic(rows[name]),
            ci95=bootstrap_interval(rows[name], statistic, iterations=iterations, seed=SEED),
            scores=span_scores(rows[name]),
            n=len(rows[name]),
        )
        for name in names
    ]
    paired = {
        f"{a} vs {b}": paired_comparison(
            rows[a], rows[b], statistic, names=(a, b), iterations=iterations, seed=SEED
        )
        for a, b in combinations(names, 2)
    }
    adjusted = holm_adjust({key: result.p_value for key, result in paired.items()})
    comparisons = [
        Comparison(
            paired=result,
            p_holm=adjusted[key],
            significant=adjusted[key] < spec.alpha,
            equivalent=equivalent(result.ci95, spec.margin),
        )
        for key, result in paired.items()
    ]
    return Analysis(spec.metric, techniques, comparisons, decide(spec, techniques, comparisons), iterations, SEED)


def decide(spec: BenchmarkSpec, techniques: list[TechniqueResult], comparisons: list[Comparison]) -> Decision:
    """The rule shared by the C benchmarks, applied as written.

    The leader is named best if its difference to every other technique is
    significant after Holm. If every technique it does not beat is equivalent
    to it, the simplest of those (first in the spec) is named. Otherwise no
    difference was detected at this sample size, and nothing is named.
    """

    leader = max(techniques, key=lambda result: result.estimate)
    order = [entry.name for entry in spec.techniques]
    against = [c for c in comparisons if leader.name in (c.paired.a, c.paired.b)]
    unbeaten = [c for c in against if not (c.significant and _leader_ahead(c, leader.name))]
    rival = {c.paired.b if c.paired.a == leader.name else c.paired.a for c in unbeaten}
    if not unbeaten:
        return Decision("best", leader.name, f"{leader.name} is ahead of every other technique after Holm correction")
    if all(c.equivalent for c in unbeaten):
        simplest = min({leader.name, *rival}, key=order.index)
        tied = ", ".join(sorted({leader.name, *rival}, key=order.index))
        return Decision(
            "equivalent",
            simplest,
            f"{tied} are equivalent within ±{spec.margin:g}; the simplest, {simplest}, is named",
        )
    return Decision(
        "no_difference_detected",
        None,
        f"{leader.name} leads, but its difference to {', '.join(sorted(rival, key=order.index))} is neither "
        f"significant nor inside ±{spec.margin:g}: no difference detected at this sample size",
    )


def _leader_ahead(comparison: Comparison, leader: str) -> bool:
    return (comparison.paired.difference > 0) == (comparison.paired.a == leader)


__all__ = ["Analysis", "Comparison", "Decision", "TechniqueResult", "analyse", "decide"]
