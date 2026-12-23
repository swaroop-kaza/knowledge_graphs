"""What every pair-scoring resolver shares: which pairs to look at, and which never to join.

A similarity score alone joins things that merely look alike. Three rules guard against
it, whatever computed the score: records that contradict each other stay apart; so do two
records of a source that lists each thing once (``sources.py``); and two groups become one
only when enough of their members match, so likeness is not passed on.
"""

from __future__ import annotations

import logging
import math
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from typing import Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from knowledge_graphs.capabilities.entity_resolution.common import (
    MergeDecision,
    current_canonical_name,
    resolution_key,
)
from knowledge_graphs.capabilities.entity_resolution.questions import (
    OpenQuestion,
    PairAnswer,
    answered,
    in_order,
    open_questions,
)
from knowledge_graphs.capabilities.entity_resolution.sources import (
    Listed,
    Pair,
    known_different,
    listed_once,
    unrivalled,
)
from knowledge_graphs.domain.models import EntityCandidate

log = logging.getLogger(__name__)

_DIGITS = re.compile(r"\d+")
_ANSWERED = 2.0
"""The score of a pair that was answered yes: above every rival, and enough for two groups of any size."""


class JoiningRules(BaseModel):
    """Settings that keep look-alikes apart; every pair-scoring resolver's config has them."""

    model_config = ConfigDict(extra="forbid")

    numbers_agree: bool = Field(
        default=True, description="Names whose numbers contradict each other, such as Office 2003 and Office 2007, stay apart."
    )
    agree_on: list[str] = Field(
        default_factory=list, description="Properties, such as a year, that must be equal when both records have them."
    )
    grouping: Literal["complete", "half", "connected"] = Field(
        default="half",
        description="How many of the pairs between two groups must match before they become one: all, half, or a single one.",
    )
    one_per_source: bool | None = Field(
        default=None,
        description="Whether a source lists each thing once, so that two of its records are never joined unless they say exactly "
        "the same. Unset: read from the records, when two tables or more hold the same type.",
    )
    margin: float = Field(
        default=0.02, ge=0.0, le=1.0,
        description="How much better than the next best a match with a source that lists each thing once must be, on a scale of 0 to 1. "
        "Two that are about equally good are both left alone.",
    )
    answers: list[PairAnswer] = Field(
        default_factory=list,
        description="What is known about single pairs. A yes joins two records whatever their score, a no keeps them apart; "
        "see questions.py for how to ask.",
    )


def numbers_in(entity: EntityCandidate) -> set[str]:
    """The runs of digits in an entity's name, such as a year or a model number."""

    return set(_DIGITS.findall(current_canonical_name(entity)))


def by_type(entities: Sequence[EntityCandidate], *, block_by_type: bool) -> list[list[EntityCandidate]]:
    """The entities to compare with each other: those of one type, or all of them."""

    groups: dict[str, list[EntityCandidate]] = {}
    for entity in entities:
        groups.setdefault(entity.entity_type if block_by_type else "", []).append(entity)
    return list(groups.values())


def contradict(left: EntityCandidate, right: EntityCandidate, rules: JoiningRules) -> bool:
    """Whether something both records state rules out that they are the same thing."""

    if rules.numbers_agree:
        ours, theirs = numbers_in(left), numbers_in(right)
        # One may say more than the other ("Office" and "Office 2007"), but each having its own is a contradiction.
        if ours - theirs and theirs - ours:
            return True
    for name in rules.agree_on:
        ours_, theirs_ = (resolution_key(str(entity.properties.get(name) or "")) for entity in (left, right))
        if ours_ and theirs_ and ours_ != theirs_:
            return True
    return False


def group_by_pairs(ids: Iterable[str], accepted: Mapping[Pair, float], *, share: float, listed: Listed | None = None) -> list[list[str]]:
    """Turn accepted pairs into groups, best pair first; every id is in exactly one group.

    Two groups become one when at least ``share`` of the pairs between their members were
    accepted. With 1, A≈B and B≈C do not make A the same as C; with 0, they do. No group
    gets two different records of a source in ``listed``, which lists each thing once.
    A score above 1 is an answer: it joins two groups without a look at their other pairs, and
    what is like one of them need not be like the other one too.
    """

    matches: dict[str, set[str]] = defaultdict(set)
    for left, right in accepted:
        matches[left].add(right)
        matches[right].add(left)
    group_of = {item: [item] for item in ids}
    alike = {item: [item] for item in group_of}  # the part of its group that a record is in by likeness, not by an answer
    said = {item: dict(says) for item, says in (listed or {}).items()}  # a group is known by its first member, which stays
    for (left, right), score in sorted(accepted.items(), key=lambda item: (-item[1], item[0])):
        ours, theirs = group_of[left], group_of[right]
        if ours is theirs or known_different(ours[0], theirs[0], said):
            continue
        if score <= 1:
            part, other = alike[left], alike[right]
            if sum(len(matches[one].intersection(other)) for one in part) < share * len(part) * len(other):
                continue
            part.extend(other)
            for member in other:
                alike[member] = part
        said[ours[0]] = {**said.get(theirs[0], {}), **said.get(ours[0], {})}
        ours.extend(theirs)
        for member in theirs:
            group_of[member] = ours
    return list({id(group): group for group in group_of.values()}.values())


def decisions_from_pair_scores(
    entities: Sequence[EntityCandidate],
    pair_scores: Mapping[Pair, float],
    *,
    threshold: float,
    review_threshold: float,
    reason: str,
    rules: JoiningRules,
    listed_threshold: float | None = None,
    include_singletons: bool = False,
    questions: list[OpenQuestion] | None = None,
) -> dict[str, MergeDecision]:
    """Join the entities whose pair scores, in [0, 1], reach ``threshold``, as far as ``rules`` allow.

    ``listed_threshold`` is enough for a pair with a record of a source that lists each thing
    once, as that record's rivals were ruled out. ``pair_scores`` should reach down to
    ``rules.margin`` below the threshold: a rival that just misses it is still a rival.

    A group's canonical member has the longest current name (ties broken alphabetically),
    and each member's confidence is its weakest accepted pair within the group (1.0 with
    none). ``include_singletons`` also emits a decision for an entity that joined no other.
    The pairs of ``pair_scores`` that were left open are added to ``questions``.
    """

    by_id = {entity.candidate_id: entity for entity in entities}
    listed = listed_once(entities, rules.one_per_source)

    def enough(pair: Pair) -> float:
        return threshold if listed_threshold is None or not any(item in listed for item in pair) else min(threshold, listed_threshold)

    settled = {pair: same for pair, same in answered(rules.answers).items() if pair[0] in by_id and pair[1] in by_id}
    open_pairs = {pair: score for pair, score in pair_scores.items()
                  if in_order(*pair) not in settled and not known_different(*pair, listed)
                  and not contradict(by_id[pair[0]], by_id[pair[1]], rules)}
    possible = {pair: score for pair, score in open_pairs.items() if score >= enough(pair) - (rules.margin if listed else 0.0)}
    possible |= {pair: _ANSWERED for pair, same in settled.items() if same}
    accepted = {pair: score for pair, score in unrivalled(possible, listed, rules.margin).items() if score >= enough(pair)}
    groups = group_by_pairs(by_id, accepted, share={"complete": 1.0, "half": 0.5, "connected": 0.0}[rules.grouping],
                            listed=_kept_apart(listed, settled))
    if questions is not None:
        questions += open_questions(entities, open_pairs, groups, listed=listed, settled=settled)
    group_of = {member: number for number, group in enumerate(groups) for member in group}
    ignored = [pair for pair, same in settled.items() if (group_of[pair[0]] == group_of[pair[1]]) != same]
    if ignored or len(settled) < len(rules.answers):
        log.warning("%d of %d answers were not followed: %d contradict another answer or a source that lists each thing once (first: %s), "
                    "the others are repeated or about records that are not here", len(ignored) + len(rules.answers) - len(settled),
                    len(rules.answers), len(ignored), ignored[0] if ignored else "none")
    weakest: dict[str, float] = {}
    for (left, right), score in accepted.items():
        if group_of[left] == group_of[right]:
            for member in (left, right):
                weakest[member] = min(score, weakest.get(member, 1.0))

    decisions: dict[str, MergeDecision] = {}
    taken: set[str] = set()
    for group in sorted(groups, key=min):
        if len(group) == 1 and not include_singletons:
            continue
        names = {current_canonical_name(by_id[member]) for member in group}
        canonical_name = min(names, key=lambda name: (-len(name), name.casefold(), name))
        key = resolution_key(canonical_name)
        if key in taken:  # another group has this name and was kept apart, so the name alone cannot identify this one
            key = f"{key}#{min(group)}"
        taken.add(key)
        for member in group:
            confidence = weakest.get(member, 1.0)
            decisions[member] = MergeDecision(
                candidate_id=member,
                canonical_key=f"{by_id[member].entity_type}:{key}",
                canonical_name=canonical_name,
                confidence=confidence,
                review_required=confidence < review_threshold,
                reason=reason,
            )
    return decisions


def _kept_apart(listed: Listed, settled: Mapping[Pair, bool]) -> Listed:
    """``listed``, with each pair that was answered no as one more source that lists both records."""

    known = {item: dict(says) for item, says in listed.items()}
    for number, pair in enumerate(pair for pair, same in settled.items() if not same):
        for item in pair:
            known.setdefault(item, {})[f"answer {number}"] = item
    return known


def likely_pairs(texts: Sequence[str], neighbours: int) -> dict[tuple[int, int], float]:
    """Each text with the ``neighbours`` that share most of its rare words, and how much they share, in [0, 1].

    Scoring every pair with a model grows with the square of the records; this picks the
    few that could match. A pair that shares no word is never picked.
    """

    words = [Counter(resolution_key(text).split()) for text in texts]
    where: dict[str, list[int]] = defaultdict(list)
    for index, counted in enumerate(words):
        for word in counted:
            where[word].append(index)
    weight = {word: math.log(1 + len(texts) / len(found)) for word, found in where.items()}
    places = {word: np.asarray(found) for word, found in where.items()}
    length = np.asarray([math.sqrt(sum(weight[word] ** 2 for word in counted)) or 1.0 for counted in words])
    best: dict[tuple[int, int], float] = {}
    for index, counted in enumerate(words):
        shared = np.zeros(len(texts))
        for word in counted:
            shared[places[word]] += weight[word] ** 2
        shared /= length * length[index]
        shared[index] = 0.0
        near = np.flatnonzero(shared)
        for other in near[np.argsort(-shared[near], kind="stable")][:neighbours].tolist():
            best[min(index, other), max(index, other)] = float(shared[other])
    return best


def similar_vectors(vectors: Sequence[Sequence[float]], threshold: float, *, at_once: int = 1024) -> dict[tuple[int, int], float]:
    """Every pair of vectors whose cosine similarity, clipped to [0, 1], is at least ``threshold``.

    Vectors that cannot be compared (empty, all zero, or of different lengths) score 0.
    """

    by_length: dict[int, list[int]] = defaultdict(list)
    for index, vector in enumerate(vectors):
        by_length[len(vector)].append(index)
    found: dict[tuple[int, int], float] = {}
    for size, members in by_length.items():
        if not size:
            continue
        matrix = np.asarray([vectors[index] for index in members], dtype=np.float64)
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        unit = np.divide(matrix, norms, out=np.zeros_like(matrix), where=norms > 0)
        for start in range(0, len(members), at_once):
            scores = np.clip(unit[start:start + at_once] @ unit[start:].T, 0.0, 1.0)
            rows, columns = np.nonzero(np.triu(scores >= max(threshold, 1e-12), k=1))
            for row, column in zip(rows.tolist(), columns.tolist(), strict=True):
                found[members[start + row], members[start + column]] = float(scores[row, column])
    return found


__all__ = [
    "JoiningRules", "Pair", "by_type", "contradict", "decisions_from_pair_scores", "group_by_pairs", "likely_pairs", "numbers_in",
    "similar_vectors",
]
