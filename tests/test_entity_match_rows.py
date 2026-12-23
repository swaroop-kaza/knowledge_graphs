"""The per-entity rows of a resolver add up to the B³ and pairwise scores worked out record by record."""

from __future__ import annotations

import random
from itertools import combinations

import numpy as np
import pytest

from knowledge_graphs.capabilities.evaluation_metrics.entity_resolution_metrics import (
    MATCH_MEASURE,
    entity_match_rows,
)


def _by_hand(predicted: dict[str, str], gold: dict[str, str]) -> dict[str, float]:
    def together(clusters: dict[str, str], record: str) -> set[str]:
        return {other for other in clusters if clusters[other] == clusters[record]}

    precision = np.mean([len(together(predicted, r) & together(gold, r)) / len(together(predicted, r)) for r in gold])
    recall = np.mean([len(together(predicted, r) & together(gold, r)) / len(together(gold, r)) for r in gold])
    said = {pair for pair in combinations(sorted(gold), 2) if predicted[pair[0]] == predicted[pair[1]]}
    true = {pair for pair in combinations(sorted(gold), 2) if gold[pair[0]] == gold[pair[1]]}
    mixed = {gold[r] for r in gold if {gold[other] for other in together(predicted, r)} != {gold[r]}}
    return {
        "b3_precision": float(precision), "b3_recall": float(recall),
        "b3_f1": float(2 * precision * recall / (precision + recall)),
        "pairwise_precision": len(said & true) / len(said), "pairwise_recall": len(said & true) / len(true),
        "over_merge_rate": len(mixed) / len(set(gold.values())),
    }


@pytest.mark.parametrize("seed", range(5))
def test_the_rows_give_the_scores_worked_out_record_by_record(seed: int):
    draw = random.Random(seed)
    gold = {f"r{n}": f"e{draw.randrange(12)}" for n in range(30)}
    predicted = {record: draw.choice([gold[record], f"c{draw.randrange(12)}"]) for record in gold}
    rows = entity_match_rows(predicted, gold)
    assert set(rows) == set(gold.values())
    scores = MATCH_MEASURE.estimates(list(rows.values()))
    for name, value in _by_hand(predicted, gold).items():
        assert scores[name] == pytest.approx(value), name


def test_joining_nothing_is_precise_and_every_record_needs_a_cluster():
    gold = {"a1": "a", "a2": "a", "b1": "b"}
    scores = MATCH_MEASURE.estimates(list(entity_match_rows({record: record for record in gold}, gold).values()))
    assert scores["b3_precision"] == 1.0 and scores["b3_recall"] == pytest.approx(2 / 3)
    assert scores["over_merge_rate"] == 0.0 and scores["pairwise_f1"] == 0.0
    with pytest.raises(ValueError, match="every record"):
        entity_match_rows({"a1": "x"}, gold)
