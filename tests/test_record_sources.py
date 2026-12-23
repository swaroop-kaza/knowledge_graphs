"""What a record's source says: a source that lists each thing once never holds two records of one thing."""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest

from knowledge_graphs.capabilities.entity_resolution.matchers import (
    RapidFuzzResolver,
    RapidFuzzResolverConfig,
)
from knowledge_graphs.capabilities.entity_resolution.neural_matching import (
    CrossEncoderResolver,
    CrossEncoderResolverConfig,
    EmbeddingResolver,
    EmbeddingResolverConfig,
)
from knowledge_graphs.capabilities.entity_resolution.pairs import (
    JoiningRules,
    decisions_from_pair_scores,
)
from knowledge_graphs.capabilities.entity_resolution.probabilistic import match_probabilities
from knowledge_graphs.capabilities.entity_resolution.sources import (
    ENOUGH_RECORDS,
    known_different,
    listed_once,
    unrivalled,
)
from knowledge_graphs.domain.models import (
    ConstructionBatch,
    EntityCandidate,
    EvidenceRef,
    SourceRecord,
)

SHOPS = {name: SourceRecord.from_text(name, source_name=name) for name in ("north", "south", "east")}
ONCE = JoiningRules(one_per_source=True)


def record(shop: str, number: int | str, name: str, *, kind: str = "row", **fields: Any) -> EntityCandidate:
    return EntityCandidate(candidate_id=f"{shop}{number}", name=name, entity_type="Product", properties=fields,
                           evidence=[EvidenceRef.build(SHOPS[shop], location={"kind": kind, "row_index": number}, text=name)],
                           extractor_name="test", technique="given")


def table(shop: str, count: int = ENOUGH_RECORDS, *, repeats: int = 0, **options: Any) -> list[EntityCandidate]:
    """So many products, the last ``repeats`` of them under the name of the first."""

    return [record(shop, n, f"item {'zero' if n >= count - repeats else n}", price=n, **options) for n in range(count)]


def joined(entities: list[EntityCandidate], scores: dict[tuple[str, str], float], rules: JoiningRules, **options: Any) -> list[str]:
    made = decisions_from_pair_scores(entities, scores, threshold=0.8, review_threshold=0.9, reason="alike", rules=rules, **options)
    groups: dict[str, list[str]] = {}
    for member, decision in made.items():
        groups.setdefault(decision.canonical_key, []).append(member)
    return sorted(" ".join(sorted(group)) for group in groups.values())


def test_a_source_lists_each_thing_once_when_its_names_rarely_repeat() -> None:
    north, south = table("north"), table("south", repeats=ENOUGH_RECORDS // 5)
    assert listed_once(north + south).keys() == {item.candidate_id for item in north}
    assert listed_once(north + south, True).keys() == {item.candidate_id for item in north + south}
    assert listed_once(north + south, False) == {}


@pytest.mark.parametrize("other", [
    [],  # one table alone is searched for its own duplicates
    table("south", ENOUGH_RECORDS - 1),
    table("south", kind="span"),  # a text names the same thing many times
])
def test_nothing_is_assumed_without_two_tables_of_enough_records(other: list[EntityCandidate]) -> None:
    assert not any(item.candidate_id in listed_once(table("north") + other) for item in other)
    if len(other) != ENOUGH_RECORDS - 1:
        assert listed_once(table("north") + other) == {}


def test_two_records_of_one_source_are_one_thing_only_when_they_say_exactly_the_same() -> None:
    items = [record("north", 1, "Lamp", price=5), record("north", 2, "LAMP", price=5, _row_index=2),
             record("north", 3, "Lamp", price=6), record("south", 1, "Lamp", price=6)]
    listed = listed_once(items, True)
    assert not known_different("north1", "north2", listed)
    assert known_different("north1", "north3", listed) and not known_different("north3", "south1", listed)
    everything = {("north1", "north2"): 1.0, ("north1", "north3"): 1.0, ("north2", "north3"): 1.0}
    assert joined(items, everything, ONCE) == ["north1 north2"]
    assert joined(items, everything, JoiningRules(one_per_source=False)) == ["north1 north2 north3"]


def test_a_group_never_gets_two_records_of_one_source_through_a_third() -> None:
    items = [record("north", 1, "Lamp A"), record("north", 2, "Lamp B"), record("south", 1, "Lamp"), record("east", 1, "Lamp")]
    chain = {("north1", "south1"): 0.95, ("east1", "south1"): 0.9, ("east1", "north2"): 0.85}
    assert joined(items, chain, JoiningRules(one_per_source=True, grouping="connected")) == ["east1 north1 south1"]
    assert joined(items, chain, JoiningRules(one_per_source=False, grouping="connected")) == ["east1 north1 north2 south1"]


def test_two_that_are_about_equally_like_a_third_are_both_left_alone() -> None:
    items = [record("north", 1, "Lamp"), record("south", 1, "Lamp A"), record("south", 2, "Lamp B")]
    assert joined(items, {("north1", "south1"): 0.95, ("north1", "south2"): 0.90}, ONCE) == ["north1 south1"]
    assert joined(items, {("north1", "south1"): 0.95, ("north1", "south2"): 0.94}, ONCE) == []
    assert joined(items, {("north1", "south1"): 0.81, ("north1", "south2"): 0.79}, JoiningRules(one_per_source=True, margin=0.03)) == [], \
        "a rival that just misses the threshold is still a rival"
    twins = [items[0], record("south", 1, "Lamp A"), record("south", 2, "Lamp A")]
    assert joined(twins, {("north1", "south1"): 0.95, ("north1", "south2"): 0.95, ("south1", "south2"): 1.0}, ONCE) == ["north1 south1 south2"]


def test_a_source_that_repeats_things_has_no_rivals() -> None:
    listed = {"north1": {"north": "a"}, "north2": {"north": "b"}}  # south is missing: it may list a thing twice
    pairs = {("north1", "south1"): 0.95, ("north1", "south2"): 0.95, ("north2", "south2"): 0.9}
    assert unrivalled(pairs, listed, 0.02) == {("north1", "south1"): 0.95, ("north1", "south2"): 0.95}


def test_the_lower_threshold_holds_only_where_a_source_lists_each_thing_once() -> None:
    items = table("north") + table("south", repeats=ENOUGH_RECORDS // 5)
    scores = {("north1", "south1"): 0.7, ("south2", "south3"): 0.7, ("south4", "south5"): 0.85}
    rules = JoiningRules(numbers_agree=False)
    assert joined(items, scores, rules, listed_threshold=0.6) == ["north1 south1", "south4 south5"]
    assert joined(items, scores, rules) == ["south4 south5"]


class _Asked:
    """A model that finds every pair and every text alike, and remembers the pairs."""

    def __init__(self) -> None:
        self.pairs: list[tuple[str, str]] = []

    def predict(self, pairs: list[tuple[str, str]]) -> list[float]:
        self.pairs += pairs
        return [0.95] * len(pairs)

    def encode(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0]] * len(texts)


def test_every_resolver_follows_the_rule_and_the_cross_encoder_does_not_score_what_it_rules_out() -> None:
    batch = ConstructionBatch(source_records=list(SHOPS.values()),
                              entities=[record("north", 1, "red lamp"), record("north", 2, "red lamps"), record("south", 1, "red lamp")])
    model = _Asked()
    for one_per_source, groups in ((True, 2), (False, 1)):
        rules = {"one_per_source": one_per_source, "margin": 0.0}
        fuzzy = RapidFuzzResolver(RapidFuzzResolverConfig(threshold=70, **rules)).resolve(batch)
        assert len({item.properties.get("canonical_entity_id", item.candidate_id) for item in fuzzy.entities}) == groups
    CrossEncoderResolver(CrossEncoderResolverConfig(one_per_source=True), model=model).resolve(batch)
    assert sorted(model.pairs) == [("red lamp", "red lamp"), ("red lamps", "red lamp")], "never the two lamps of the north"
    alike = EmbeddingResolver(EmbeddingResolverConfig(one_per_source=True), model=model).resolve(batch)
    assert all("canonical_entity_id" not in item.properties for item in alike.entities), "all alike, so any choice would be a guess"


def test_pairs_known_to_differ_teach_what_a_look_alike_is_like() -> None:
    levels = np.array([[4, 3]] * 10 + [[4, 1]] * 30 + [[0, 0]] * 60)  # true pairs, look-alikes, and pairs nothing speaks for
    known = np.zeros(100, dtype=bool)
    unaided, _ = match_probabilities(levels, [6, 4], known)
    known[10:25] = True
    aided, _ = match_probabilities(levels, [6, 4], known)
    assert unaided[0] > 0.95 and unaided[30] > 0.95, "without them every look-alike passes for a match"
    assert aided[0] > 0.95 and aided[30] < 0.7 and not aided[10:25].any()
