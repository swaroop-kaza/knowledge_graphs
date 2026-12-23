"""Retrieval and GraphRAG metrics."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable

from knowledge_graphs.capabilities.evaluation_metrics.statistics import (
    Measure,
    column_mean,
    column_quantile,
)
from knowledge_graphs.common.text import words

_ARTICLES = frozenset({"a", "an", "the"})


def answer_words(answer: str) -> list[str]:
    """The words an answer is compared on: without letter case, punctuation and articles, as SQuAD scores them."""

    return [word for word in (word.casefold() for word in words(answer)) if word not in _ARTICLES]


def answer_scores(said: str, gold: str) -> tuple[float, float]:
    """Whether a short answer is the gold one word for word, and the F1 of the words they share.

    The F1 gives "July 6, 1870" full marks for "6 July 1870", and part of them for a name without its middle name.
    """

    mine, right = answer_words(said), answer_words(gold)
    shared = sum((Counter(mine) & Counter(right)).values())
    return float(bool(right) and mine == right), 2 * shared / (len(mine) + len(right)) if shared else 0.0


def evidence_found(
    needed: Iterable[tuple[str, str, str]], *, titles: Iterable[str], facts: Iterable[tuple[str, str]]
) -> float:
    """The share of the facts an answer needs that could be read: stated outright, or in the text about their subject.

    ``titles`` name the texts that were read, and ``facts`` the two ends of every statement that was.
    """

    read = {tuple(answer_words(title)) for title in titles}
    stated = {frozenset((tuple(answer_words(subject)), tuple(answer_words(object_)))) for subject, object_ in facts}
    there = [tuple(answer_words(subject)) in read
             or frozenset((tuple(answer_words(subject)), tuple(answer_words(object_)))) in stated for subject, _, object_ in needed]
    return sum(there) / len(there) if there else 0.0


QUESTION_MEASURE = Measure(
    columns=("f1", "exact", "evidence", "answered", "tokens", "ms"),
    statistics={
        "answer_f1": column_mean(0),
        "exact_match": column_mean(1),
        "evidence_found": column_mean(2),
        "answered": column_mean(3),
        "prompt_tokens": column_mean(4),
        "median_ms": column_quantile(5, 0.5),
    },
    proportions={"exact_match": "exact", "answered": "answered"},
    lower_is_better=frozenset({"prompt_tokens", "median_ms"}),
    units={"prompt_tokens": "tokens", "median_ms": "ms"},
)
"""Questions with a short answer: how close the answer is, how much of its evidence was retrieved, and the text read for it."""


class RetrievalMetrics:
    """Compute retrieval and GraphRAG quality metrics from optional judgments."""

    name = "retrieval_metrics"

    def evaluate(
        self,
        *,
        retrieved: list[str] | None = None,
        relevant: set[str] | None = None,
        useful_paths: int = 0,
        retrieved_paths: int = 0,
        correct_multi_hop_answers: int = 0,
        total_multi_hop_questions: int = 0,
        correct_citations: int = 0,
        total_answers: int = 0,
        faithful_answers: int = 0,
    ) -> dict[str, float]:
        retrieved = retrieved or []
        relevant = relevant or set()
        recall_at_k = (
            len(set(retrieved) & relevant) / len(relevant)
            if relevant
            else 0.0
        )
        return {
            "retrieval_recall_at_k": recall_at_k,
            "path_relevance": useful_paths / retrieved_paths if retrieved_paths else 0.0,
            "multi_hop_success_rate": (
                correct_multi_hop_answers / total_multi_hop_questions
                if total_multi_hop_questions
                else 0.0
            ),
            "citation_accuracy": correct_citations / total_answers if total_answers else 0.0,
            "answer_faithfulness": faithful_answers / total_answers if total_answers else 0.0,
        }


__all__ = ["QUESTION_MEASURE", "RetrievalMetrics", "answer_scores", "answer_words", "evidence_found"]
