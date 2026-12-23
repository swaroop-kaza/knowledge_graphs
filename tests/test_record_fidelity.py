"""Record fidelity: a changed notation is the same value, a changed value is a lost one."""

from __future__ import annotations

import pytest

from knowledge_graphs.capabilities.evaluation_metrics.record_fidelity import (
    FIDELITY_MEASURE,
    comparable,
    fidelity_row,
)


@pytest.mark.parametrize(("left", "right"), [
    ("10040", 10040), ("1.50", 1.5), ("1e3", "1e3"), (True, "true"), ("two  words", "two words"),
    ("2026-12-15T00:58:49.000", "2026-12-15T00:58:49+00:00"), ("2026-12-15T01:00:00+01:00", "2026-12-15T00:00:00Z"),
])
def test_another_notation_is_the_same_value(left: object, right: object):
    assert comparable(left) == comparable(right)


@pytest.mark.parametrize(("left", "right"), [("07030", 7030), ("NYPD", "nypd"), ("2026-12-15T00:58:49", "2026-12-15T00:58:00")])
def test_a_changed_value_is_another_value(left: object, right: object):
    assert comparable(left) != comparable(right)


def test_a_row_counts_what_was_kept_and_what_was_added():
    # "USD" occurs twice in the source and once in the graph; the graph also states an id of its own.
    assert fidelity_row(["USD", "USD", "5", ""], [{"unit": "USD", "all": [5, None]}, "row_1"]) == (2, 3, 2, 3)
    assert fidelity_row(["a"], []) == (0, 1, 0, 0)


def test_f1_falls_for_a_lost_value_and_for_an_added_one():
    whole = FIDELITY_MEASURE.estimates([(2, 2, 2, 2)])
    lost, added = FIDELITY_MEASURE.estimates([(1, 2, 1, 1)]), FIDELITY_MEASURE.estimates([(2, 2, 2, 4)])
    assert whole["value_f1"] == 1.0
    assert lost["source_values_kept"] == 0.5 and lost["graph_values_from_source"] == 1.0
    assert added["source_values_kept"] == 1.0 and added["graph_values_from_source"] == 0.5
    assert lost["value_f1"] == added["value_f1"] == pytest.approx(2 / 3)
