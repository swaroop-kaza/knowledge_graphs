"""Golden and pitfall tiers for the ``ranking_metrics`` variant (hand-computed values)."""

import math

import pytest

from knowledge_graphs.capabilities.evaluation_metrics.ranking import RankingMetrics, rank_of

# q1: true answer b ties with c, one candidate (a) above  -> optimistic 2, realistic 2.5, pessimistic 3
# q2: two true answers; filtered, each ranks 1st once the other is removed; unfiltered, b ranks 2nd behind c
SCORES = {"q1": {"a": 0.9, "b": 0.8, "c": 0.8, "d": 0.1}, "q2": {"a": 0.2, "b": 0.7, "c": 0.9}}
GOLD = {"q1": {"b"}, "q2": {"b", "c"}}


def test_golden_filtered_realistic():
    out = RankingMetrics(ks=(1, 3)).compute(SCORES, GOLD)
    # ranks [2.5, 1, 1]
    assert out["mrr"].value == pytest.approx((1 / 2.5 + 1 + 1) / 3)
    assert out["mean_rank"].value == pytest.approx(4.5 / 3)
    assert out["hits@1"].value == pytest.approx(2 / 3)
    assert out["hits@3"].value == 1.0
    assert out["mrr"].n == 3


def test_golden_unfiltered_counts_other_true_answers_against_you():
    ranks = RankingMetrics(filtered=False).ranks(SCORES, GOLD)
    assert ranks == [2.5, 2.0, 1.0]


@pytest.mark.parametrize(("policy", "rank"), [("optimistic", 2), ("realistic", 2.5), ("pessimistic", 3)])
def test_tie_policies(policy, rank):
    assert rank_of(SCORES["q1"], "b", tie_policy=policy) == rank


def test_pitfall_constant_scorer_is_not_perfect():
    """A Re-evaluation of KG Completion Methods (2019): optimistic tie-breaking made degenerate models look perfect."""
    constant = {"q": {f"e{i}": 0.0 for i in range(100)}}
    gold = {"q": {"e0"}}
    assert RankingMetrics(tie_policy="optimistic").compute(constant, gold)["mrr"].value == 1.0
    realistic = RankingMetrics().compute(constant, gold)["mrr"].value
    assert realistic == pytest.approx(1 / 50.5)


def test_unscored_answer_ranks_last():
    assert rank_of({"a": 1.0, "b": 0.5}, "z") == 3


def test_invalid_inputs_are_errors_not_numbers():
    with pytest.raises(ValueError, match="NaN"):
        rank_of({"a": math.nan, "b": 0.1}, "b")
    with pytest.raises(ValueError, match="no predictions"):
        RankingMetrics().compute({"q1": {"a": 1.0}}, {"q1": {"a"}, "q2": {"a"}})
    with pytest.raises(ValueError, match="no true answers"):
        RankingMetrics().compute({"q1": {"a": 1.0}}, {"q1": set()})
    with pytest.raises(ValueError):
        RankingMetrics(ks=(0,))


def test_confidence_intervals_stay_in_range():
    single = RankingMetrics().compute({"q": {"a": 1.0, "b": 0.0}}, {"q": {"a"}})
    assert single["mrr"].ci95 is None  # one observation: no interval
    out = RankingMetrics(ks=(1,)).compute(SCORES, GOLD)
    lo, hi = out["hits@1"].ci95
    assert 0.0 <= lo <= out["hits@1"].value <= hi <= 1.0
