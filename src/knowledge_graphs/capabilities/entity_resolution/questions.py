"""The pairs a resolver could not decide, as questions, and the answers it gets back.

A score cannot settle every pair, but whoever knows the records can, and a yes or a no about
the right pair is worth more than any threshold. A resolver lists the pairs it left open, the
likeliest first; the answers go into its settings, and the next run follows them.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from collections.abc import Mapping, Sequence
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from knowledge_graphs.capabilities.entity_resolution.common import current_canonical_name
from knowledge_graphs.capabilities.entity_resolution.sources import Listed, Pair, known_different
from knowledge_graphs.capabilities.graph_data_model.knowledge_view import RECORD_PROPERTIES
from knowledge_graphs.domain.models import ConstructionBatch, EntityCandidate

BEST = 2
"""A pair is asked about when each record is among this many best matches of the other one."""
_YES, _NO = frozenset({"yes", "y", "true", "1"}), frozenset({"no", "n", "false", "0"})


class PairAnswer(BaseModel):
    """Whether two records, named by their candidate ids, are the same thing."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    left: str = Field(min_length=1)
    right: str = Field(min_length=1)
    same: bool


class OpenQuestion(BaseModel):
    """Two records that may be the same thing, and how likely the resolver finds it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    left: str
    right: str
    left_name: str
    right_name: str
    probability: float


def answered(answers: Sequence[PairAnswer]) -> dict[Pair, bool]:
    """Each answered pair, its ids in alphabetical order; a pair answered both yes and no is an error."""

    given: dict[Pair, bool] = {}
    for answer in answers:
        pair = in_order(answer.left, answer.right)
        if given.setdefault(pair, answer.same) != answer.same:
            raise ValueError(f"{pair[0]} and {pair[1]} are answered both yes and no. Fix: keep one of the two answers")
    return given


def in_order(left: str, right: str) -> Pair:
    """The pair of two ids, whichever way round they came."""

    return (left, right) if left <= right else (right, left)


def open_questions(
    entities: Sequence[EntityCandidate],
    possible: Mapping[Pair, float],
    groups: Sequence[Sequence[str]],
    *,
    listed: Listed,
    settled: Mapping[Pair, bool],
) -> list[OpenQuestion]:
    """The pairs of ``possible`` whose records ended up in two groups, the likeliest first.

    Left out are the pairs in ``settled``, those that are not among the best of both records,
    and those that cannot be joined, because one source lists something in each of the groups.
    """

    by_id = {entity.candidate_id: entity for entity in entities}
    group_of = {member: group for group in groups for member in group}
    scores: dict[str, list[tuple[float, str]]] = defaultdict(list)
    for (left, right), score in possible.items():
        scores[left].append((-score, right))
        scores[right].append((-score, left))
    near = {record: {other for _, other in sorted(found)[:BEST]} for record, found in scores.items()}
    questions = []
    for (left, right), score in possible.items():
        ours, theirs = group_of[left], group_of[right]
        if (ours is theirs or in_order(left, right) in settled or right not in near[left] or left not in near[right]
                or any(known_different(one, other, listed) for one in ours for other in theirs)):
            continue
        questions.append(OpenQuestion(left=left, right=right, left_name=current_canonical_name(by_id[left]),
                                      right_name=current_canonical_name(by_id[right]), probability=round(score, 4)))
    return sorted(questions, key=lambda question: (-question.probability, question.left, question.right))


def write_questions(path: Path, batch: ConstructionBatch) -> int:
    """Write the open questions of a resolved batch as a table with an empty ``same`` column; returns how many."""

    by_id = {entity.candidate_id: entity for entity in batch.entities}
    questions = [OpenQuestion.model_validate(item) for item in batch.metadata.get("open_questions", [])]
    with path.open("w", newline="", encoding="utf-8") as file:
        table = csv.writer(file)
        table.writerow(["same", "left_name", "right_name", "left_fields", "right_fields", "probability", "left", "right"])
        for item in questions:
            table.writerow(["", item.left_name, item.right_name, _fields(by_id[item.left]), _fields(by_id[item.right]),
                            item.probability, item.left, item.right])
    return len(questions)


def read_answers(path: Path) -> list[PairAnswer]:
    """The rows of a table from ``write_questions`` whose ``same`` column says yes or no; empty ones stay open."""

    answers = []
    with path.open(newline="", encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            said = (row.get("same") or "").strip().casefold()
            if not said:
                continue
            if said not in _YES | _NO:
                raise ValueError(f"{path}: {row['same']!r} for {row['left_name']!r} is neither yes nor no. Fix: write yes, no or nothing")
            answers.append(PairAnswer(left=row["left"], right=row["right"], same=said in _YES))
    return answers


def _fields(entity: EntityCandidate) -> str:
    return "; ".join(f"{name}: {value}" for name, value in sorted(entity.properties.items())
                     if name not in RECORD_PROPERTIES and name not in ("name", "description") and value not in (None, ""))


__all__ = ["BEST", "OpenQuestion", "PairAnswer", "answered", "in_order", "open_questions", "read_answers", "write_questions"]
