"""Rank-based link-prediction metrics: MRR, mean rank and Hits@k, filtered, with explicit tie handling.

Every embedding, GNN and link-prediction variant in this repository is scored
with this one implementation, so their numbers are comparable.

Why ties matter: a model that gives many candidates the same score can look
perfect if the true answer is ranked first among its ties (the "optimistic"
rank). The re-evaluation studies cited below found published results inflated
exactly this way, so the default here is the *realistic* rank — the expected
rank under random tie-breaking.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Collection, Hashable, Mapping, Sequence
from typing import Literal

from ...core import variant
from .port import MetricValue
from .statistics import mean_with_ci

TiePolicy = Literal["optimistic", "realistic", "pessimistic"]

Scores = Mapping[Hashable, Mapping[Hashable, float]]  # query -> candidate -> score (higher is better)
Gold = Mapping[Hashable, Collection[Hashable]]  # query -> every known true answer


def reciprocal_rank(rank: float | None) -> float:
    """1/rank, or 0.0 when the answer was not ranked at all."""
    return 1.0 / rank if rank else 0.0


def hit_at(rank: float | None, k: int) -> float:
    """1.0 when the answer is ranked within the top ``k``, else 0.0."""
    return 1.0 if rank is not None and rank <= k else 0.0


def rank_in_list(ranking: Sequence[Hashable], is_relevant: Callable[[Hashable], bool]) -> int | None:
    """1-based position of the first relevant item in an already-ranked list (None if absent)."""
    return next((index for index, item in enumerate(ranking, start=1) if is_relevant(item)), None)


def filtered_ranking(
    ranking: Sequence[Hashable], *, target: Hashable, known_true: Collection[Hashable]
) -> list[Hashable]:
    """The filtered setting for ranked lists: drop repeats and every *other* known true answer."""
    others = set(known_true) - {target}
    return [item for item in dict.fromkeys(ranking) if item not in others]


def rank_of(
    scores: Mapping[Hashable, float],
    target: Hashable,
    *,
    exclude: Collection[Hashable] = (),
    tie_policy: TiePolicy = "realistic",
) -> float:
    """1-based rank of ``target`` among ``scores``, ignoring ``exclude`` (the filtered setting).

    A target the model did not score ranks last: one past every scored candidate.
    """
    if tie_policy not in ("optimistic", "realistic", "pessimistic"):
        raise ValueError(f"unknown tie policy {tie_policy!r}")
    others = [s for c, s in scores.items() if c != target and c not in exclude]
    if any(math.isnan(s) for s in others):
        raise ValueError("scores contain NaN")
    if target not in scores:
        return float(len(others) + 1)
    own = scores[target]
    if math.isnan(own):
        raise ValueError(f"score for {target!r} is NaN")
    higher = sum(1 for s in others if s > own)
    tied = sum(1 for s in others if s == own)
    if tie_policy == "optimistic":
        return float(1 + higher)
    if tie_policy == "pessimistic":
        return float(1 + higher + tied)
    return 1 + higher + tied / 2


@variant(
    "evaluation_metrics",
    "ranking_metrics",
    role="metric",
    kind="deterministic",
    backend="native",
    sources=[
        "sd5bba07e592",  # On the Ambiguity of Rank-Based Evaluation of Entity Alignment or Link Prediction Methods (2020)
        "s1d85e0dd251",  # A Unified Framework for Rank-based Evaluation Metrics for Link Prediction in KGs (2022)
        "s4a7403dcac9",  # A Re-evaluation of Knowledge Graph Completion Methods (2019) — score ties inflate results
        "se927864ed1c",  # Realistic Re-evaluation of Knowledge Graph Completion Methods (2020)
        "seff8e1bf1d5",  # pykeen/ranking-metrics-manuscript
    ],
)
class RankingMetrics:
    """MRR, mean rank and Hits@k over every (query, true answer) pair.

    ``predictions`` maps each query to candidate scores; ``gold`` maps each query
    to all of its true answers. In the filtered setting (default) the other true
    answers of a query are removed before ranking each one.
    """

    def __init__(self, ks: Collection[int] = (1, 3, 10), *, filtered: bool = True,
                 tie_policy: TiePolicy = "realistic") -> None:
        if not ks or any(int(k) < 1 for k in ks):
            raise ValueError("ks must be positive integers")
        self.ks = tuple(sorted({int(k) for k in ks}))
        self.filtered = filtered
        self.tie_policy: TiePolicy = tie_policy

    @property
    def metric_names(self) -> tuple[str, ...]:
        return ("mrr", "mean_rank", *(f"hits@{k}" for k in self.ks))

    def ranks(self, predictions: Scores, gold: Gold) -> list[float]:
        if not gold:
            raise ValueError("gold is empty")
        missing = [q for q in gold if q not in predictions]
        if missing:
            raise ValueError(f"no predictions for {len(missing)} gold queries, e.g. {missing[0]!r}")
        ranks: list[float] = []
        for query in sorted(gold, key=repr):
            answers = set(gold[query])
            for answer in sorted(answers, key=repr):
                exclude = answers - {answer} if self.filtered else ()
                ranks.append(rank_of(predictions[query], answer, exclude=exclude, tie_policy=self.tie_policy))
        if not ranks:
            raise ValueError("gold has queries but no true answers")
        return ranks

    def compute(self, predictions: Scores, gold: Gold) -> dict[str, MetricValue]:
        ranks = self.ranks(predictions, gold)
        out = {
            "mrr": mean_with_ci("mrr", [reciprocal_rank(r) for r in ranks], lower=0.0, upper=1.0),
            "mean_rank": mean_with_ci("mean_rank", ranks, lower=1.0),
        }
        for k in self.ks:
            name = f"hits@{k}"
            out[name] = mean_with_ci(name, [hit_at(r, k) for r in ranks], lower=0.0, upper=1.0)
        return out
