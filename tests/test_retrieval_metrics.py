"""Scores of short answers and of what was retrieved for them."""

from __future__ import annotations

import pytest

from knowledge_graphs.capabilities.evaluation_metrics.retrieval_metrics import (
    QUESTION_MEASURE,
    answer_scores,
    evidence_found,
)


@pytest.mark.parametrize(("said", "gold", "exact", "f1"), [
    ("The Little Shop Of Horrors", "little shop of horrors", 1.0, 1.0),  # letter case and articles do not count
    ("July 6, 1870", "6 July 1870", 0.0, 1.0),  # the same date, written another way
    ("Arthur Rosson", "Arthur H. Rosson", 0.0, 0.8),
    ("Ona Munson; Ona Munson", "Ona Munson", 0.0, 2 / 3),  # saying it twice does not help
    ("", "Ona Munson", 0.0, 0.0),
    ("the", "the", 0.0, 0.0),  # nothing is left to compare
])
def test_a_short_answer_is_compared_word_by_word(said: str, gold: str, exact: float, f1: float):
    assert answer_scores(said, gold) == (exact, pytest.approx(f1))


def test_evidence_counts_as_found_when_it_is_stated_or_in_the_text_about_its_subject():
    needed = [("Low Tide (film)", "director", "Mira Voss"), ("Mira Voss", "spouse", "Tomas Reyes")]
    assert evidence_found(needed, titles=["low tide (Film)"], facts=[]) == 0.5
    assert evidence_found(needed, titles=[], facts=[("Tomas Reyes", "Mira Voss")]) == 0.5  # whichever way round
    assert evidence_found(needed, titles=["Low Tide (film)"], facts=[("Mira Voss", "Tomas Reyes")]) == 1.0
    assert evidence_found(needed, titles=["Tomas Reyes"], facts=[("Mira Voss", "Ann Lee")]) == 0.0
    assert evidence_found([], titles=["Low Tide"], facts=[]) == 0.0


def test_a_questions_row_gives_every_statistic_of_the_measure():
    rows = [[1.0, 1.0, 1.0, 1.0, 400.0, 900.0], [0.5, 0.0, 0.5, 1.0, 200.0, 1100.0], [0.0, 0.0, 0.0, 0.0, 300.0, 1000.0]]
    assert QUESTION_MEASURE.estimates(rows) == pytest.approx({
        "answer_f1": 0.5, "exact_match": 1 / 3, "evidence_found": 0.5, "answered": 2 / 3, "prompt_tokens": 300.0, "median_ms": 1000.0})
