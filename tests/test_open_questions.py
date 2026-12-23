"""Pairs a resolver could not decide: which it asks about, and that it follows the answers."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import pytest

from knowledge_graphs.capabilities.entity_resolution.matchers import (
    RapidFuzzResolver,
    RapidFuzzResolverConfig,
)
from knowledge_graphs.capabilities.entity_resolution.pairs import (
    JoiningRules,
    decisions_from_pair_scores,
)
from knowledge_graphs.capabilities.entity_resolution.probabilistic import (
    ProbabilisticResolver,
    ProbabilisticResolverConfig,
)
from knowledge_graphs.capabilities.entity_resolution.questions import (
    OpenQuestion,
    PairAnswer,
    answered,
    read_answers,
    write_questions,
)
from knowledge_graphs.domain.models import (
    ConstructionBatch,
    EntityCandidate,
    EvidenceRef,
    SourceRecord,
)

SHOPS = {name: SourceRecord.from_text(name, source_name=name) for name in ("north", "south")}
CAMERAS = ("canon powershot", "nikon coolpix", "sony cybershot", "kodak easyshare", "olympus stylus", "fuji finepix")


def record(shop: str, number: int | str, name: str, **fields: Any) -> EntityCandidate:
    return EntityCandidate(candidate_id=f"{shop}{number}", name=name, entity_type="Product", properties=fields,
                           evidence=[EvidenceRef.build(SHOPS[shop], location={"kind": "row", "row_index": number}, text=name)],
                           extractor_name="test", technique="given")


def yes(left: str, right: str) -> PairAnswer:
    return PairAnswer(left=left, right=right, same=True)


def no(left: str, right: str) -> PairAnswer:
    return PairAnswer(left=left, right=right, same=False)


def resolve(names: dict[str, str], scores: dict[tuple[str, str], float], *answers: PairAnswer, **rules: Any) -> tuple[list[str], list[str]]:
    """The groups that were made and the pairs that were asked about; an id starts with n or s, for its shop."""

    entities = [record({"n": "north", "s": "south"}[key[0]], key, name) for key, name in names.items()]
    ids = {key: entity.candidate_id for key, entity in zip(names, entities, strict=True)}
    short = {value: key for key, value in ids.items()}
    questions: list[OpenQuestion] = []
    made = decisions_from_pair_scores(
        entities, {(ids[a], ids[b]): score for (a, b), score in scores.items()}, threshold=0.8, review_threshold=0.9, reason="alike",
        rules=JoiningRules(answers=[PairAnswer(left=ids.get(a.left, a.left), right=ids.get(a.right, a.right), same=a.same) for a in answers],
                           **rules), questions=questions)
    groups: dict[str, list[str]] = {}
    for member, decision in made.items():
        groups.setdefault(decision.canonical_key, []).append(short[member])
    return sorted(" ".join(sorted(group)) for group in groups.values()), [f"{short[q.left]} {short[q.right]}" for q in questions]


NAMES = {"n1": "lamp", "n2": "desk", "s1": "a lamp", "s2": "a desk"}


def test_a_pair_that_was_left_open_is_asked_about_and_a_joined_one_is_not() -> None:
    assert resolve(NAMES, {("n1", "s1"): 0.9, ("n2", "s2"): 0.6}) == (["n1 s1"], ["n2 s2"])


def test_the_likeliest_question_comes_first() -> None:
    assert resolve(NAMES, {("n1", "s1"): 0.5, ("n2", "s2"): 0.6})[1] == ["n2 s2", "n1 s1"]


def test_only_the_two_best_matches_of_both_records_are_asked_about() -> None:
    names = {"n1": "lamp", "s1": "lamp a", "s2": "lamp b", "s3": "lamp c"}
    assert resolve(names, {("n1", "s1"): 0.5, ("n1", "s2"): 0.4, ("n1", "s3"): 0.3})[1] == ["n1 s1", "n1 s2"]


def test_nothing_is_asked_that_a_rule_already_settles() -> None:
    names = {"n1": "office 2003", "s1": "office 2007", "n2": "desk", "s2": "a desk", "s3": "the desk"}
    scores = {("n1", "s1"): 0.7, ("n2", "s2"): 0.95, ("n2", "s3"): 0.7}
    assert resolve(names, scores)[1] == ["n2 s3"]
    assert resolve(names, scores, one_per_source=True)[1] == [], "n2 has its match in the south, which lists each thing once"


def test_a_yes_joins_whatever_the_score_the_numbers_and_the_rivals_say() -> None:
    assert resolve(NAMES, {}, yes("n1", "s1"))[0] == ["n1 s1"]
    assert resolve({"n1": "office 2003", "s1": "office 2007"}, {("n1", "s1"): 0.7}, yes("s1", "n1")) == (["n1 s1"], [])
    rivals = {("n1", "s1"): 0.95, ("n1", "s2"): 0.95}
    assert resolve(NAMES, rivals, one_per_source=True)[0] == []
    assert resolve(NAMES, rivals, yes("n1", "s2"), one_per_source=True) == (["n1 s2"], [])


def test_a_yes_joins_two_groups_of_any_size() -> None:
    names = {"n1": "lamp", "n2": "lamp", "n3": "lamp", "s1": "light", "s2": "light", "s3": "light"}
    inside = {("n1", "n2"): 0.9, ("n1", "n3"): 0.9, ("n2", "n3"): 0.9, ("s1", "s2"): 0.9, ("s1", "s3"): 0.9, ("s2", "s3"): 0.9}
    assert resolve(names, inside, grouping="complete")[0] == ["n1 n2 n3", "s1 s2 s3"]
    assert resolve(names, inside, yes("n1", "s1"), grouping="complete")[0] == ["n1 n2 n3 s1 s2 s3"]


def test_a_no_keeps_two_records_apart_even_when_a_third_is_like_both() -> None:
    chain = {("n1", "n2"): 0.95, ("n2", "s1"): 0.9, ("n1", "s1"): 0.85}
    assert resolve(NAMES, chain, grouping="connected")[0] == ["n1 n2 s1"]
    assert resolve(NAMES, chain, no("s1", "n1"), grouping="connected") == (["n1 n2"], ["n2 s1"])


def test_a_no_lets_the_next_best_match_win() -> None:
    scores = {("n1", "s1"): 0.95, ("n1", "s2"): 0.9}
    assert resolve(NAMES, scores, one_per_source=True)[0] == ["n1 s1"]
    assert resolve(NAMES, scores, no("n1", "s1"), one_per_source=True)[0] == ["n1 s2"]


def test_answers_that_cannot_be_followed_are_reported(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        assert resolve(NAMES, {}, yes("n1", "n2"), one_per_source=True)[0] == [], "the north lists each thing once"
        assert "1 of 1 answers were not followed: 1 contradict" in caplog.text
        caplog.clear()
        resolve(NAMES, {}, yes("n1", "s1"), yes("s1", "n2"), no("n1", "n2"))
        assert "1 of 3 answers were not followed: 1 contradict" in caplog.text
        caplog.clear()
        assert resolve(NAMES, {}, yes("n1", "s1"), yes("n1", "gone"))[0] == ["n1 s1"]
        assert "1 of 2 answers were not followed: 0 contradict" in caplog.text
        caplog.clear()
        resolve(NAMES, {}, yes("n1", "s1"), no("n1", "s2"))
        assert not caplog.text
    with pytest.raises(ValueError, match="both yes and no"):
        answered([yes("a", "b"), no("b", "a")])


def test_every_pair_scoring_resolver_follows_answers() -> None:
    lamp, light = record("north", 1, "desk lamp"), record("south", 1, "bureau light")
    batch = ConstructionBatch(source_records=list(SHOPS.values()), entities=[lamp, light])
    told = RapidFuzzResolver(RapidFuzzResolverConfig(answers=[yes(lamp.candidate_id, light.candidate_id)])).resolve(batch)
    assert len({entity.properties["canonical_entity_id"] for entity in told.entities}) == 1
    assert {entity.properties["resolution_confidence"] for entity in told.entities} == {1.0}


def shops() -> ConstructionBatch:
    """Sixty cameras in two shops, ten of them worded differently enough to be in doubt."""

    entities = []
    for number in range(60):
        model = f"{CAMERAS[number % 6]} x{number + 100}"
        entities.append(record("north", number, model, price=100 + 7 * number))
        entities.append(record("south", number, f"{model} digital camera kit silver" if number >= 50 else model, price=(100 if number < 50 else 190) + 7 * number))
    return ConstructionBatch(source_records=list(SHOPS.values()), entities=entities)


def test_questions_go_out_as_a_table_and_come_back_as_answers(tmp_path: Path) -> None:
    config = ProbabilisticResolverConfig(threshold=1.0, listed_threshold=1.0)  # joins nothing by itself, so that everything is asked
    resolved, table = ProbabilisticResolver(config).resolve(shops()), tmp_path / "questions.csv"
    count = write_questions(table, resolved)
    assert count == len(resolved.metadata["open_questions"]) > 0
    assert read_answers(table) == [], "an empty answer leaves the question open"

    first = resolved.metadata["open_questions"][0]
    header, row, *others = table.read_text(encoding="utf-8").splitlines()
    assert first["left_name"] in row and "price: " in row and "probability" in header
    table.write_text("\n".join([header, f"Yes{row}", f"no{others[0]}", *others[1:]]), encoding="utf-8")
    answers = read_answers(table)
    assert [answer.same for answer in answers] == [True, False]

    again = ProbabilisticResolver(config.model_copy(update={"answers": answers})).resolve(shops())
    identity = {entity.candidate_id: entity.properties.get("canonical_entity_id") for entity in again.entities}
    assert identity[first["left"]] is not None
    assert identity[first["left"]] == identity[first["right"]]
    asked = {(item["left"], item["right"]) for item in again.metadata["open_questions"]}
    assert not asked & {(answer.left, answer.right) for answer in answers}, "an answered question is not asked again"

    table.write_text("\n".join([header, f"maybe{row}"]), encoding="utf-8")
    with pytest.raises(ValueError, match="neither yes nor no"):
        read_answers(table)


def test_an_answer_wins_over_a_guess_that_would_stand_in_its_way() -> None:
    names = {"n1": "lamp", "s1": "light", "s2": "lamp a"}
    guess = {("n1", "s2"): 0.95}
    assert resolve(names, guess, one_per_source=True)[0] == ["n1 s2"]
    assert resolve(names, guess, yes("n1", "s1"), one_per_source=True)[0] == ["n1 s1"]
