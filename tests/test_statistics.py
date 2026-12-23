"""Paired comparisons, Holm's correction, equivalence and per-item span scores.

These are the statistics every benchmark decision rests on, so each is checked
against a value worked out independently (exact enumeration or a textbook example).
"""

from __future__ import annotations

import itertools

import numpy as np
import pytest

from knowledge_graphs.capabilities.evaluation_metrics.accuracy_metrics import (
    span_match_counts,
    span_scores,
    strict_span_f1,
)
from knowledge_graphs.capabilities.evaluation_metrics.statistics import (
    Measure,
    bootstrap_interval,
    bootstrap_mean_interval,
    column_mean,
    column_quantile,
    equivalent,
    harmonic_mean,
    holm_adjust,
    paired_comparison,
    share_of_sums,
    wilson_score_interval,
)


def test_the_permutation_p_value_matches_exact_enumeration_of_sign_flips():
    differences = np.array([0.9, 0.4, -0.2, 0.7, 0.3, 0.8, -0.1, 0.5, 0.6, 0.2])
    a, b = differences, np.zeros_like(differences)
    observed = abs(differences.mean())
    flips = itertools.product((1, -1), repeat=len(differences))
    exact = sum(abs((differences * np.array(signs)).mean()) >= observed - 1e-12 for signs in flips) / 2 ** len(
        differences
    )

    result = paired_comparison(a, b, iterations=20_000, seed=7)

    assert result.difference == pytest.approx(differences.mean())
    assert result.p_value == pytest.approx(exact, abs=0.004)


def test_identical_techniques_differ_by_nothing():
    scores = np.random.default_rng(1).random(50)
    result = paired_comparison(scores, scores, iterations=500)
    assert result.difference == 0.0
    assert result.ci95 == (0.0, 0.0)
    assert result.p_value == 1.0


def test_a_consistent_difference_is_detected_and_its_interval_excludes_zero():
    rng = np.random.default_rng(3)
    b = rng.random(200)
    a = b + 0.1 + rng.normal(0, 0.02, 200)
    result = paired_comparison(a, b, names=("new", "control"), iterations=2_000)
    assert (result.a, result.b, result.n) == ("new", "control", 200)
    assert result.ci95[0] > 0.08 and result.ci95[1] < 0.12
    assert result.p_value == pytest.approx(1 / 2_001)


def test_comparisons_resample_items_so_a_ratio_statistic_keeps_each_items_counts_together():
    # Per-item (true positives, predicted, gold): micro F1 is not a mean of per-item F1.
    a = [(2, 2, 2), (0, 1, 3), (5, 5, 5)]
    b = [(1, 2, 2), (0, 0, 3), (5, 6, 5)]

    def micro_f1(rows: np.ndarray) -> float:
        tp, predicted, gold = rows.sum(axis=0)
        return float(2 * tp / (predicted + gold))

    result = paired_comparison(a, b, micro_f1, iterations=300)
    assert result.estimate_a == pytest.approx(14 / 18)
    assert result.estimate_b == pytest.approx(12 / 18)


def test_items_must_line_up():
    with pytest.raises(ValueError, match="align"):
        paired_comparison([1.0, 2.0], [1.0], iterations=10)
    with pytest.raises(ValueError, match="at least one item"):
        bootstrap_interval([], iterations=10)


def test_holm_matches_the_textbook_step_down_values_and_keeps_input_order():
    adjusted = holm_adjust({"w": 0.01, "x": 0.04, "y": 0.03, "z": 0.005})
    assert list(adjusted) == ["w", "x", "y", "z"]
    assert adjusted == pytest.approx({"z": 0.02, "w": 0.03, "y": 0.06, "x": 0.06})
    assert holm_adjust({"only": 0.7}) == {"only": 0.7}
    assert holm_adjust({"a": 0.6, "b": 0.9}) == {"a": 1.0, "b": 1.0}


def test_equivalence_needs_the_whole_interval_inside_the_margin():
    assert equivalent((-0.01, 0.015), 0.02)
    assert not equivalent((-0.01, 0.03), 0.02)
    with pytest.raises(ValueError):
        equivalent((0.0, 0.0), 0.0)


def test_bootstrap_intervals_are_reproducible_and_contain_the_estimate():
    values = list(np.random.default_rng(5).random(80))
    first = bootstrap_mean_interval(values, iterations=2_000)
    assert first == bootstrap_mean_interval(values, iterations=2_000)
    assert first[0] < float(np.mean(values)) < first[1]
    assert bootstrap_mean_interval([]) == (0.0, 0.0)


def test_span_counts_separate_strict_and_partial_matches():
    gold = [(0, 5, "PER"), (10, 20, "ORG"), (30, 35, "LOC")]
    predicted = [(0, 5, "PER"), (10, 15, "ORG"), (30, 35, "PER"), (0, 5, "PER")]
    assert span_match_counts(predicted, gold) == (1, 2, 3, 3)


def test_a_partial_match_claims_each_gold_span_once():
    assert span_match_counts([(0, 3, "PER"), (2, 6, "PER")], [(0, 6, "PER")]) == (0, 1, 2, 1)


def test_span_scores_are_micro_averaged_over_items():
    rows = [(1, 2, 3, 3), (0, 0, 0, 2)]
    scores = span_scores(rows)
    assert scores["span_precision"] == pytest.approx(1 / 3)
    assert scores["span_recall"] == pytest.approx(1 / 5)
    assert scores["span_f1"] == pytest.approx(2 * (1 / 3) * (1 / 5) / (1 / 3 + 1 / 5))
    assert scores["partial_span_f1"] == pytest.approx(2 * (2 / 3) * (2 / 5) / (2 / 3 + 2 / 5))
    assert strict_span_f1(np.array(rows)) == scores["span_f1"]
    assert span_scores([(0, 0, 0, 0)])["span_f1"] == 0.0


def test_a_measure_gives_a_share_a_wilson_interval_and_every_other_statistic_a_bootstrap():
    measure = Measure(columns=("right", "ms"), statistics={"accuracy": column_mean(0), "median_ms": column_quantile(1, 0.5)},
                      proportions={"accuracy": "right"}, units={"median_ms": "ms"})
    rows = [[1.0, 5.0]] * 50
    assert measure.estimates(rows) == {"accuracy": 1.0, "median_ms": 5.0}
    assert measure.interval("accuracy", rows) == wilson_score_interval(50, 50)  # not the bootstrap's [1, 1]
    assert measure.interval("median_ms", rows, iterations=50) == (5.0, 5.0)
    assert (measure.unit("accuracy"), measure.unit("median_ms")) == ("points", "ms")


def test_a_share_of_nothing_is_zero_and_f1_is_the_harmonic_mean():
    rows = np.array([[1.0, 0.0, 4.0]])
    assert share_of_sums(0, 1)(rows) == 0.0
    assert harmonic_mean(share_of_sums(0, 2), column_mean(0))(rows) == pytest.approx(0.4)
    assert harmonic_mean(share_of_sums(0, 1), share_of_sums(0, 1))(rows) == 0.0
