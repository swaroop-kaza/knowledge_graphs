"""From per-item rows to estimates, intervals, paired comparisons and the spec's decision.

Every number comes from ``evaluation_metrics``: the task's :class:`Measure` has the
statistic by the name the spec gives, and ``statistics`` the intervals and tests. This
module decides which comparisons to make and applies the decision rule as written. Each
group of items is analysed on its own, with its own correction and its own decision.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from itertools import combinations
from typing import Any, Literal

from knowledge_graphs.benchmarks.spec import BenchmarkSpec
from knowledge_graphs.capabilities.evaluation_metrics.statistics import (
    BOOTSTRAP_RESAMPLES,
    Measure,
    PairedComparison,
    equivalent,
    holm_adjust,
    paired_comparison,
)

SEED = 13
Outcome = Literal["best", "equivalent", "no_difference_detected", "only_one", "none_within_limit", "better_than_control",
                  "none_better_than_control"]


@dataclass(frozen=True)
class TechniqueResult:
    name: str
    estimate: float
    ci95: tuple[float, float]
    scores: dict[str, float]
    n: int
    limit_ci95: tuple[float, float] | None = None
    within_limit: bool = True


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
    group: str
    metric: str
    unit: str
    lower_is_better: bool
    techniques: list[TechniqueResult]
    comparisons: list[Comparison]
    decision: Decision
    iterations: int
    seed: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "group": self.group,
            "metric": self.metric,
            "unit": self.unit,
            "lower_is_better": self.lower_is_better,
            "iterations": self.iterations,
            "seed": self.seed,
            "techniques": [asdict(result) for result in self.techniques],
            "comparisons": [comparison.as_dict() for comparison in self.comparisons],
            "decision": asdict(self.decision),
        }


def analyse(
    spec: BenchmarkSpec,
    measure: Measure,
    rows: Mapping[str, Any],
    *,
    group: str = "",
    iterations: int = BOOTSTRAP_RESAMPLES,
) -> Analysis:
    """Analyse one group's per-item rows: one array per technique that ran on it, all on the same items."""

    statistic = measure.statistics[spec.metric]
    names = [entry.name for entry in spec.techniques if entry.name in rows]
    techniques = []
    for name in names:
        limit_ci95 = measure.interval(spec.limit.statistic, rows[name], iterations=iterations, seed=SEED) if spec.limit else None
        techniques.append(TechniqueResult(
            name=name,
            estimate=measure.estimates(rows[name])[spec.metric],
            ci95=measure.interval(spec.metric, rows[name], iterations=iterations, seed=SEED),
            scores=measure.estimates(rows[name]),
            n=len(rows[name]),
            limit_ci95=limit_ci95,
            within_limit=spec.limit is None or limit_ci95 is None or limit_ci95[1] < spec.limit.below,
        ))
    pairs = list(combinations(names, 2))
    if spec.comparisons == "with_control":
        pairs = [(name, spec.control) for name in names if name != spec.control and spec.control in names]
    paired = {
        f"{a} vs {b}": paired_comparison(
            rows[a], rows[b], statistic, names=(a, b), iterations=iterations, seed=SEED
        )
        for a, b in pairs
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
    lower_is_better = spec.metric in measure.lower_is_better
    rule = decide_against_control if spec.comparisons == "with_control" else decide
    decision = rule(spec, techniques, comparisons, lower_is_better=lower_is_better)
    return Analysis(group, spec.metric, measure.unit(spec.metric), lower_is_better, techniques, comparisons, decision,
                    iterations, SEED)


def decide(
    spec: BenchmarkSpec,
    techniques: Sequence[TechniqueResult],
    comparisons: Sequence[Comparison],
    *,
    lower_is_better: bool = False,
) -> Decision:
    """The rule shared by the benchmarks, applied as written.

    Techniques outside the spec's limit cannot be named and are left out. Of the others,
    the leader is named best if its difference to every other one is significant after
    Holm. If every technique it does not beat is equivalent to it, the simplest of those
    (first in the spec) is named. Otherwise no difference was detected at this sample
    size, and nothing is named.
    """

    order = [entry.name for entry in spec.techniques]
    allowed = [result for result in techniques if result.within_limit]
    left_out = [result.name for result in techniques if not result.within_limit]
    outside = (f"; {', '.join(left_out)} could not be named, because {spec.limit.statistic} is not surely "
               f"below {spec.limit.below:g}") if left_out and spec.limit else ""
    if not allowed:
        return Decision("none_within_limit", None, "no technique may be named" + outside)
    leader = (min if lower_is_better else max)(allowed, key=lambda result: result.estimate)
    others = {result.name for result in allowed} - {leader.name}
    if not others:
        return Decision("only_one", leader.name, f"{leader.name} is the only technique that can be named{outside}")
    unbeaten = [c for c in comparisons if {c.paired.a, c.paired.b} <= {leader.name, *others}
                and leader.name in (c.paired.a, c.paired.b)
                and not (c.significant and _leader_ahead(c, leader.name, lower_is_better))]
    rival = {c.paired.b if c.paired.a == leader.name else c.paired.a for c in unbeaten}
    if not unbeaten:
        every = "every other technique" + (" within the limit" if outside else "")
        return Decision("best", leader.name, f"{leader.name} is ahead of {every} after Holm correction{outside}")
    if all(c.equivalent for c in unbeaten):
        simplest = min({leader.name, *rival}, key=order.index)
        tied = ", ".join(sorted({leader.name, *rival}, key=order.index))
        return Decision(
            "equivalent",
            simplest,
            f"{tied} are equivalent within ±{spec.margin:g}; the simplest, {simplest}, is named{outside}",
        )
    return Decision(
        "no_difference_detected",
        None,
        f"{leader.name} leads, but its difference to {', '.join(sorted(rival, key=order.index))} is neither "
        f"significant nor inside ±{spec.margin:g}: no difference detected at this sample size{outside}",
    )


def decide_against_control(
    spec: BenchmarkSpec,
    techniques: Sequence[TechniqueResult],
    comparisons: Sequence[Comparison],
    *,
    lower_is_better: bool = False,
) -> Decision:
    """Which techniques beat the control, which lose to it, and which do neither.

    Of those significantly better after Holm, the one with the best estimate is named. That
    does not make it better than the others that beat the control: they were not compared.
    """

    allowed = {result.name: result.estimate for result in techniques if result.within_limit}
    kinds: dict[str, list[str]] = {"better": [], "worse": [], "equivalent": [], "undecided": []}
    for comparison in comparisons:
        name = comparison.paired.a
        ahead = _leader_ahead(comparison, name, lower_is_better)
        kind = ("better" if ahead else "worse") if comparison.significant else "equivalent" if comparison.equivalent else "undecided"
        kinds[kind].append(name if name in allowed else f"{name} (outside the limit)")
    said = "; ".join(f"{words}: {', '.join(kinds[kind])}" for kind, words in (
        ("better", f"better than {spec.control}"), ("worse", f"worse than {spec.control}"),
        ("equivalent", f"no real difference to {spec.control} (inside ±{spec.margin:g})"),
        ("undecided", "too close to call")) if kinds[kind])
    better = [name for name in kinds["better"] if name in allowed]
    if not better:
        return Decision("none_better_than_control", None, f"nothing is shown to be better than {spec.control}" + (f" ({said})" if said else ""))
    return Decision("better_than_control", (min if lower_is_better else max)(better, key=allowed.__getitem__), said)


def _leader_ahead(comparison: Comparison, leader: str, lower_is_better: bool) -> bool:
    ahead = comparison.paired.difference < 0 if lower_is_better else comparison.paired.difference > 0
    return ahead == (comparison.paired.a == leader)


__all__ = ["Analysis", "Comparison", "Decision", "TechniqueResult", "analyse", "decide", "decide_against_control"]
