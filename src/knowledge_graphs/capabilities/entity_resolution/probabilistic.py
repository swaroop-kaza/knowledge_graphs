"""Record linkage that learns, without labels, how much each field says about a match.

Fellegi and Sunter (1969): a field on which two records agree is evidence for a match
to the extent that matching records agree on it more often than others do. An equal
year says a lot where the sources copy it faithfully and little where they do not.
Expectation-maximisation finds those rates in the records themselves. Two records of a
source that lists each thing once are known to differ, which keeps it from taking every
look-alike for a match and lets the share of matches fall as the number of records grows.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any, Literal

import numpy as np
from pydantic import Field
from rapidfuzz import fuzz

from knowledge_graphs.capabilities.entity_resolution.common import (
    apply_merge_decisions,
    current_canonical_name,
    resolution_key,
)
from knowledge_graphs.capabilities.entity_resolution.pairs import (
    JoiningRules,
    Pair,
    by_type,
    decisions_from_pair_scores,
    likely_pairs,
    numbers_in,
)
from knowledge_graphs.capabilities.entity_resolution.questions import OpenQuestion
from knowledge_graphs.capabilities.entity_resolution.sources import known_different, listed_once
from knowledge_graphs.capabilities.graph_data_model.knowledge_view import RECORD_PROPERTIES
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.models import ConstructionBatch, EntityCandidate

NAME_STEPS = (60, 75, 85, 93, 98)
"""Likeness of two names, in percent, at which the next of six levels of agreement begins."""
FIELD_STEPS = (60, 80, 95)
ASSUMED_PAIRS = 5.0
"""How many pairs the starting assumptions count for: that matching records tend to agree, and that few pairs match."""
ASSUMED_MATCHES = 0.1

_NUMBER = re.compile(r"\s*[-+]?[$€£]?\s*\d[\d,]*(?:\.\d+)?\s*")


class ProbabilisticResolverConfig(JoiningRules):
    """Config for record linkage with learned field weights."""

    threshold: float = Field(default=0.999, ge=0.0, le=1.0, description="High, because fields that go together, such as "
                             "a title and its authors, count as separate evidence and make the probability too sure of itself.")
    listed_threshold: float = Field(default=0.95, ge=0.0, le=1.0, description="Enough for a pair with a record of a source that lists "
                                    "each thing once: the records of that source show what a pair that only looks alike is like.")
    review_threshold: float = Field(default=0.9999, ge=0.0, le=1.0)
    fields: list[str] | None = Field(default=None, description="The properties to compare; unset means every one that both records can have.")
    grouping: Literal["complete", "half", "connected"] = Field(default="connected", description="Every pair this resolver "
                               "accepts is close to certain, so one is enough; many true pairs of a large group are never compared.")
    margin: float = Field(default=0.0, ge=0.0, le=1.0, description="Two rivals with the same probability are both left alone; "
                          "a gap between two probabilities close to 1 says little.")
    neighbours: int = Field(default=10, ge=1, description="How many records with the most rare words in common each one is compared with.")
    ask_from: float = Field(default=0.005, ge=0.0, le=1.0, description="A pair that was left open is listed as a question from this probability on.")
    block_by_type: bool = True
    schema_version: str = "v1"


@variant(
    "entity_resolution",
    "probabilistic_matching",
    name="probabilistic_resolver",
    role="resolver",
    kind="ml",
    sources=[
        "s7cb099e091a",  # moj-analytical-services/splink
        "sc068cbdc507",  # embersilk-labs/splink-field-guide
    ],
)
class ProbabilisticResolver:
    """Resolve records by all the fields they share, each weighted by what the records themselves show.

    The pairs it could not decide are in the batch's metadata under ``open_questions``, the likeliest
    first. ``answers`` in the settings takes the replies (``questions.py`` writes and reads a table).

    Made for records with several fields. With a name and nothing else, it joins almost nothing.
    """

    name = "probabilistic_resolver"
    technique = "fellegi_sunter_em"

    def __init__(self, config: ProbabilisticResolverConfig | None = None) -> None:
        self.config = config or ProbabilisticResolverConfig()

    def resolve(self, batch: ConstructionBatch) -> ConstructionBatch:
        pair_scores: dict[Pair, float] = {}
        weights: dict[str, dict[str, list[float]]] = {}
        listed = listed_once(batch.entities, self.config.one_per_source)
        for entities in by_type(batch.entities, block_by_type=self.config.block_by_type):
            pairs = list(likely_pairs([current_canonical_name(entity) for entity in entities], self.config.neighbours))
            if not pairs:
                continue
            fields = self.config.fields if self.config.fields is not None else comparable_fields(entities)
            levels = np.array([agreement(entities[left], entities[right], fields) for left, right in pairs])
            different = np.array([known_different(entities[left].candidate_id, entities[right].candidate_id, listed) for left, right in pairs])
            matched, learned = match_probabilities(levels, [len(NAME_STEPS) + 1, 3, *[len(FIELD_STEPS) + 1] * len(fields)], different)
            weights[entities[0].entity_type] = dict(zip(["name", "numbers in the name", *fields], learned, strict=True))
            pair_scores |= {(entities[left].candidate_id, entities[right].candidate_id): float(chance)
                            for (left, right), chance in zip(pairs, matched, strict=True)}
        questions: list[OpenQuestion] = []
        decisions = decisions_from_pair_scores(
            batch.entities,
            pair_scores,
            threshold=self.config.threshold,
            review_threshold=self.config.review_threshold,
            reason="probability_of_a_match_over_all_fields",
            rules=self.config,
            listed_threshold=self.config.listed_threshold,
            questions=questions,
        )
        resolved = apply_merge_decisions(batch, decisions, resolver_name=self.name, resolver_technique=self.technique)
        return resolved.model_copy(update={"metadata": {
            **resolved.metadata, "match_weights": weights,
            "open_questions": [question.model_dump() for question in questions if question.probability >= self.config.ask_from]}})


def comparable_fields(entities: Sequence[EntityCandidate]) -> list[str]:
    """The plain properties of these records, without the pipeline's own and without a description, which repeats the others."""

    return sorted({name for entity in entities for name, value in entity.properties.items()
                   if name not in RECORD_PROPERTIES and name not in ("name", "description") and isinstance(value, str | int | float)})


def agreement(left: EntityCandidate, right: EntityCandidate, fields: Sequence[str]) -> list[int]:
    """How far two records agree on their names, the numbers in them and each field; -1 where one of them is silent."""

    ours, theirs = resolution_key(current_canonical_name(left)), resolution_key(current_canonical_name(right))
    alike = max(fuzz.token_sort_ratio(ours, theirs), 0.95 * fuzz.token_set_ratio(ours, theirs))
    return [_step(alike, NAME_STEPS), _numbers(left, right),
            *(_field(left.properties.get(name), right.properties.get(name)) for name in fields)]


def match_probabilities(levels: np.ndarray, sizes: Sequence[int], different: np.ndarray, *, rounds: int = 100) -> tuple[np.ndarray, list[list[float]]]:
    """For each compared pair the probability that it is a match, and for each column the weight of each level.

    A weight is the logarithm of how much likelier that level is among matches than among
    the other pairs. The first column, the likeness of the names, is where learning starts.
    Pairs marked in ``different`` are known not to match: they get 0, and show what such pairs are like.
    """

    unknown = ~different
    matched = np.array([0.01, 0.02, 0.05, 0.3, 0.7, 0.9])[levels[:, 0]] * unknown
    weights: list[np.ndarray] = []
    for _ in range(rounds):
        share_matched = (matched.sum() + ASSUMED_PAIRS * ASSUMED_MATCHES) / (unknown.sum() + ASSUMED_PAIRS)
        evidence = np.full(len(levels), np.log(share_matched / (1 - share_matched)))
        weights = []
        for column, size in enumerate(sizes):
            seen = levels[:, column] >= 0
            assumed = 2.0 ** np.arange(size)
            among = [np.bincount(levels[seen, column], share[seen], size) + ASSUMED_PAIRS * prior / prior.sum()
                     for share, prior in ((matched, assumed), (1 - matched, assumed[::-1]))]
            weight = np.log(among[0] / among[0].sum()) - np.log(among[1] / among[1].sum())
            evidence[seen] += weight[levels[seen, column]]
            weights.append(weight)
        before, matched = matched, np.clip(1 / (1 + np.exp(-evidence)), 1e-9, 1 - 1e-9) * unknown
        if np.abs(matched - before).max() < 1e-6:
            break
    return matched, [[round(float(value), 2) for value in weight] for weight in weights]


def _step(alike: float, steps: Sequence[int]) -> int:
    return sum(alike >= step for step in steps)


def _numbers(left: EntityCandidate, right: EntityCandidate) -> int:
    ours, theirs = numbers_in(left), numbers_in(right)
    if not ours and not theirs:
        return -1
    return 2 if ours == theirs else 0 if ours - theirs and theirs - ours else 1


def _field(left: Any, right: Any) -> int:
    ours, theirs = (str(value).strip() if value is not None else "" for value in (left, right))
    if not ours or not theirs:
        return -1
    if _NUMBER.fullmatch(ours) and _NUMBER.fullmatch(theirs):
        a, b = (float(re.sub(r"[^\d.+-]", "", text)) for text in (ours, theirs))
        return 3 if a == b else 2 if abs(a - b) <= 0.1 * max(abs(a), abs(b)) else 0
    return _step(fuzz.token_set_ratio(resolution_key(ours), resolution_key(theirs)), FIELD_STEPS)


__all__ = ["ProbabilisticResolver", "ProbabilisticResolverConfig", "agreement", "comparable_fields", "match_probabilities"]
