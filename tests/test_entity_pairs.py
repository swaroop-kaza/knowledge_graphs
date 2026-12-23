"""What every pair-scoring resolver shares: which pairs are looked at, and which are never joined."""

from __future__ import annotations

import logging
import random
from itertools import combinations
from typing import Any

import pytest

from knowledge_graphs.capabilities.entity_resolution.matchers import (
    RapidFuzzResolver,
    RapidFuzzResolverConfig,
)
from knowledge_graphs.capabilities.entity_resolution.neural_matching import (
    CrossEncoderResolver,
    CrossEncoderResolverConfig,
    unit_cosine,
)
from knowledge_graphs.capabilities.entity_resolution.pairs import (
    JoiningRules,
    contradict,
    decisions_from_pair_scores,
    group_by_pairs,
    likely_pairs,
    similar_vectors,
)
from knowledge_graphs.capabilities.entity_resolution.probabilistic import (
    ProbabilisticResolver,
    ProbabilisticResolverConfig,
    agreement,
    comparable_fields,
)
from knowledge_graphs.domain.models import (
    ConstructionBatch,
    EntityCandidate,
    EvidenceRef,
    SourceRecord,
)

SOURCE = SourceRecord.from_text("text", source_name="text")
EVIDENCE = EvidenceRef.build(SOURCE, location={"kind": "row", "row_index": 0}, text="text")


def entity(candidate_id: str, name: str, **properties: Any) -> EntityCandidate:
    return EntityCandidate(candidate_id=candidate_id, name=name, entity_type="Thing", properties=properties,
                           evidence=[EVIDENCE], extractor_name="test", technique="given")


def batch(*entities: EntityCandidate) -> ConstructionBatch:
    return ConstructionBatch(source_records=[SOURCE], entities=list(entities))


@pytest.mark.parametrize(("left", "right", "apart"), [
    ("Office 2003", "Office 2007", True),
    ("Office", "Office 2007", False),
    ("Sony DSC-W120", "sony dscw120 camera", False),
    ("Sony DSC-W120", "Sony DSC-W130", True),
    ("TV 40 inch KDL-40V3000", "Sony KDL40V3000", False),
    ("Ada Lovelace", "A. Lovelace", False),
])
def test_names_whose_numbers_contradict_each_other_stay_apart(left: str, right: str, apart: bool) -> None:
    pair = entity("a", left), entity("b", right)
    assert contradict(*pair, JoiningRules()) is apart
    assert not contradict(*pair, JoiningRules(numbers_agree=False))


@pytest.mark.parametrize(("left", "right", "apart"), [
    ({"year": "1999"}, {"year": 1999}, False), ({"year": "1999"}, {"year": "2001"}, True),
    ({"year": "1999"}, {"year": ""}, False), ({"year": "1999"}, {}, False),
])
def test_a_field_that_must_agree_keeps_two_records_apart_only_when_both_have_it(left: Any, right: Any, apart: bool) -> None:
    pair = entity("a", "Editor's notes", **left), entity("b", "Editor's notes", **right)
    assert contradict(*pair, JoiningRules(agree_on=["year"])) is apart
    assert not contradict(*pair, JoiningRules())


def test_a_chain_of_likenesses_does_not_make_one_group() -> None:
    chain = {("a", "b"): 0.95, ("b", "c"): 0.9}
    assert sorted(map(sorted, group_by_pairs("abcd", chain, share=1))) == [["a", "b"], ["c"], ["d"]]
    assert sorted(map(sorted, group_by_pairs("abcd", chain, share=0))) == [["a", "b", "c"], ["d"]]
    assert sorted(map(sorted, group_by_pairs("abc", {**chain, ("a", "c"): 0.8}, share=1))) == [["a", "b", "c"]]


def test_two_groups_that_share_one_likeness_stay_two_when_half_must_match() -> None:
    pairs = {("a", "b"): 0.99, ("c", "d"): 0.98, ("b", "c"): 0.9}
    assert sorted(map(sorted, group_by_pairs("abcd", pairs, share=0.5))) == [["a", "b"], ["c", "d"]]
    assert sorted(map(sorted, group_by_pairs("abcd", {**pairs, ("a", "d"): 0.9}, share=0.5))) == [["a", "b", "c", "d"]]
    assert len(group_by_pairs("abcd", pairs, share=0)) == 1


@pytest.mark.parametrize("seed", range(4))
def test_in_a_complete_group_everyone_matches_everyone_whatever_the_order_of_the_pairs(seed: int) -> None:
    draw = random.Random(seed)
    pairs = {pair: draw.random() for pair in combinations("abcdefghij", 2) if draw.random() < 0.5}
    groups = group_by_pairs("abcdefghij", pairs, share=1)
    assert sorted(member for group in groups for member in group) == list("abcdefghij")
    assert all(pair in pairs for group in groups for pair in combinations(sorted(group), 2))
    shuffled = dict(draw.sample(list(pairs.items()), len(pairs)))
    assert {frozenset(group) for group in group_by_pairs("jihgfedcba", shuffled, share=1)} == {frozenset(group) for group in groups}


def test_two_groups_with_one_name_keep_their_own_identity() -> None:
    papers = [entity("a", "Editor's notes", year="1999"), entity("b", "Editor's notes", year="1999"),
              entity("c", "Editor's notes", year="2001"), entity("d", "Editor's notes", year="2001")]
    scores = {(left.candidate_id, right.candidate_id): 1.0 for left, right in combinations(papers, 2)}
    made = decisions_from_pair_scores(papers, scores, threshold=0.9, review_threshold=0.95, reason="same name",
                                      rules=JoiningRules(agree_on=["year"]))
    keys = {member: decision.canonical_key for member, decision in made.items()}
    assert keys["a"] == keys["b"] != keys["c"] == keys["d"]
    assert keys["a"] == "Thing:editor s notes", "the first group keeps the key it always had"


def test_a_members_confidence_is_its_weakest_pair_inside_the_group() -> None:
    names = [entity(letter, "Acme") for letter in "abcd"]
    made = decisions_from_pair_scores(names, {("a", "b"): 0.99, ("a", "c"): 0.9, ("b", "c"): 0.92, ("c", "d"): 0.8}, threshold=0.8,
                                      review_threshold=0.95, reason="alike", rules=JoiningRules(), include_singletons=True)
    assert {member: decision.confidence for member, decision in made.items()} == {"a": 0.9, "b": 0.92, "c": 0.9, "d": 1.0}
    assert [made[letter].review_required for letter in "abcd"] == [True, True, True, False]


def test_likely_pairs_are_those_with_rare_words_in_common() -> None:
    texts = ["the red canon camera", "the blue canon printer", "the red canon camera case", "the green sofa", "zebra"]
    pairs = likely_pairs(texts, 1)
    assert max(pairs, key=pairs.__getitem__) == (0, 2)
    assert not any(4 in pair for pair in pairs), "a text that shares no word has no likely pair"
    assert likely_pairs(texts, 10).keys() == {pair for pair in combinations(range(4), 2)}
    assert likely_pairs([], 3) == {} and likely_pairs(["", ""], 3) == {}


@pytest.mark.parametrize("at_once", [1, 3, 100])
def test_similar_vectors_finds_what_comparing_each_pair_finds(at_once: int) -> None:
    draw = random.Random(7)
    vectors: list[list[float]] = [[draw.gauss(0, 1) for _ in range(3)] for _ in range(12)]
    vectors += [[], [0.0, 0.0, 0.0], [1.0, 2.0]]
    wanted = {(i, j): unit_cosine(vectors[i], vectors[j]) for i, j in combinations(range(len(vectors)), 2)}
    found = similar_vectors(vectors, 0.4, at_once=at_once)
    assert found.keys() == {pair for pair, score in wanted.items() if score >= 0.4} and found
    assert all(score == pytest.approx(wanted[pair]) for pair, score in found.items())


PAPERS = [(f"{topic} of {thing}", author, str(year)) for (topic, author), (thing, year) in zip(
    [(t, a) for t in ("indexing", "caching", "joining", "sampling") for a in ("Codd", "Gray", "Stone", "Ullman", "Widom")],
    [(f"{w} data", 1990 + n) for n, w in enumerate(("spatial", "temporal", "streaming", "sparse", "graph") * 4)], strict=True)]


def papers() -> list[EntityCandidate]:
    """Twenty papers, each known to two sources, and four editorials of one title by one author in different years."""

    twice = [entity(f"{source}{n:02}", title if source == "l" else title.upper(), author=author, year=year, shelf=f"{source}{n}")
             for source in "lr" for n, (title, author, year) in enumerate(PAPERS)]
    return twice + [entity(f"e{n}", "Editor's notes", author="Snodgrass", year=str(2000 + n), shelf=f"e{n}") for n in range(4)]


def test_records_are_matched_by_all_their_fields_with_weights_learned_from_them() -> None:
    resolved = ProbabilisticResolver(ProbabilisticResolverConfig(threshold=0.99)).resolve(batch(*papers()))
    together = {}
    for item in resolved.entities:
        together.setdefault(item.properties.get("canonical_entity_id", item.candidate_id), set()).add(item.candidate_id)
    assert sorted(map(sorted, together.values())) == sorted([[f"l{n:02}", f"r{n:02}"] for n in range(20)] + [[f"e{n}"] for n in range(4)])
    weights = resolved.metadata["match_weights"]["Thing"]
    assert weights["year"][-1] > 1 > 0 > weights["year"][0], "an equal year speaks for a match and another one against it"
    assert abs(weights["shelf"][0]) < 1, "a field that never agrees says nothing"


def test_a_name_alone_is_not_enough_for_the_matcher_of_fields() -> None:
    for copies in (2, 6):  # one pair to learn from, or fifteen that all look the same
        same = batch(*(entity(f"j{n}", "John Smith") for n in range(copies)), entity("a", "Ada Lovelace"))
        assert all("canonical_entity_id" not in item.properties for item in ProbabilisticResolver().resolve(same).entities)
    assert ProbabilisticResolver().resolve(batch()).entities == []


@pytest.mark.parametrize(("left", "right", "level"), [
    ("1999", 1999, 3), ("$39.98", "39.98", 3), ("100", "95", 2), ("100", "10", 0), ("", "x", -1), (None, "x", -1),
    ("Sony", "SONY", 3), ("Sony Corp", "Canon", 0),
])
def test_how_far_two_values_agree(left: Any, right: Any, level: int) -> None:
    assert agreement(entity("a", "x", field=left), entity("b", "x", field=right), ["field"])[2] == level


def test_the_pipelines_own_fields_and_nested_values_are_not_compared() -> None:
    assert comparable_fields([entity("a", "x", year="1999", canonical_id="z", description="d", tags=["t"], price=3)]) == ["price", "year"]


def test_the_fuzzy_resolver_scores_as_if_it_compared_each_pair() -> None:
    fuzz = pytest.importorskip("rapidfuzz").fuzz
    names = ["Acme Corporation", "ACME Corp", "Acme Corporaton", "Apex Corporation", "Bolt", "Bolt & Co", "Bolt Company"]
    resolver = RapidFuzzResolver(RapidFuzzResolverConfig(threshold=80))
    entities = [entity(str(n), name) for n, name in enumerate(names)]
    wanted = {(str(i), str(j)): fuzz.WRatio(*(names[n].lower().replace("&", " ").replace("  ", " ").replace("  ", " ") for n in (i, j))) / 100
              for i, j in combinations(range(len(names)), 2)}
    for at_once in (2, 100):
        assert resolver._pair_scores(entities, lowest=80, at_once=at_once) == pytest.approx({pair: s for pair, s in wanted.items() if s >= 0.8})


class _Counting:
    def __init__(self) -> None:
        self.asked: list[tuple[str, str]] = []

    def predict(self, pairs: list[tuple[str, str]]) -> list[float]:
        self.asked += pairs
        return [0.99 if left.split()[0] == right.split()[0] else 0.0 for left, right in pairs]


def test_the_cross_encoder_finds_a_match_far_down_the_list_and_says_when_it_leaves_pairs_out(caplog: pytest.LogCaptureFixture) -> None:
    others = [entity(f"o{n:03}", f"filler{n} thing") for n in range(150)]
    twins = [entity("x", "zanzibar airport"), entity("y", "zanzibar airfield")]
    model = _Counting()
    resolved = CrossEncoderResolver(model=model).resolve(batch(*others, *twins))
    ids = {item.candidate_id: item.properties.get("canonical_entity_id") for item in resolved.entities}
    assert ids["x"] is not None and ids["x"] == ids["y"]
    assert len(model.asked) < 2000, "far fewer than the 11,476 pairs that 152 records make"
    assert not caplog.records
    with caplog.at_level(logging.WARNING):
        CrossEncoderResolver(CrossEncoderResolverConfig(max_pairs=3), model=(few := _Counting())).resolve(batch(*others, *twins))
    assert len(few.asked) == 3 and any("zanzibar" in left and "zanzibar" in right for left, right in few.asked), "the likeliest first"
    assert "likely pairs were not scored" in caplog.text


def test_a_batch_with_nothing_to_compare_is_left_as_it_is() -> None:
    model = _Counting()
    assert CrossEncoderResolver(model=model).resolve(batch(entity("a", "Ada"))).entities[0].candidate_id == "a" and not model.asked
