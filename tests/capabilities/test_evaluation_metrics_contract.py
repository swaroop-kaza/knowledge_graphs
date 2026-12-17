"""Contract tier for ``evaluation_metrics``: one suite, run against every registered variant.

Adding a variant means registering it and adding its inputs to CONTRACT_INPUTS;
the invariants below then apply to it automatically.
"""

import math

import pytest

from knowledge_graphs.capabilities.evaluation_metrics import MetricSuite, MetricValue
from knowledge_graphs.core import discover

VARIANTS = [v for v in discover().variants("evaluation_metrics") if v.role == "metric"]

# technique -> (predictions, gold) small enough to reason about, large enough to give intervals.
CONTRACT_INPUTS = {
    "ranking_metrics": (
        {"q1": {"a": 0.9, "b": 0.5, "c": 0.1}, "q2": {"a": 0.2, "b": 0.8, "c": 0.8}, "q3": {"a": 0.3, "b": 0.1}},
        {"q1": ["a"], "q2": ["c", "a"], "q3": ["b"]},
    ),
}


def test_every_variant_has_contract_inputs():
    assert {v.technique for v in VARIANTS} <= set(CONTRACT_INPUTS)


@pytest.fixture(params=VARIANTS, ids=lambda v: v.technique)
def case(request):
    spec = request.param
    return spec.factory(), *CONTRACT_INPUTS[spec.technique]


def test_implements_the_port(case):
    suite, _, _ = case
    assert isinstance(suite, MetricSuite)
    assert suite.metric_names and len(set(suite.metric_names)) == len(suite.metric_names)


def test_returns_one_well_formed_value_per_declared_metric(case):
    suite, predictions, gold = case
    out = suite.compute(predictions, gold)
    assert tuple(out) == suite.metric_names
    for name, value in out.items():
        assert isinstance(value, MetricValue) and value.name == name
        assert value.n > 0 and math.isfinite(value.value)
        if value.ci95 is not None:
            lo, hi = value.ci95
            assert lo <= value.value <= hi


def test_deterministic_and_independent_of_input_order(case):
    suite, predictions, gold = case
    reordered_predictions = {q: dict(reversed(list(s.items()))) for q, s in reversed(list(predictions.items()))}
    reordered_gold = {q: list(reversed(a)) for q, a in reversed(list(gold.items()))}
    assert suite.compute(predictions, gold) == suite.compute(predictions, gold)
    assert suite.compute(reordered_predictions, reordered_gold) == suite.compute(predictions, gold)


def test_refuses_empty_input(case):
    suite, predictions, _ = case
    with pytest.raises(ValueError):
        suite.compute(predictions, {})
