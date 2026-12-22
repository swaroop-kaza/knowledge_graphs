"""Contract tier: when a fact was true and when it was known are kept apart, and nothing known is ever lost."""

from __future__ import annotations

import random
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from knowledge_graphs.capabilities.graphrag.index import KnowledgeIndex
from knowledge_graphs.capabilities.provenance_versioning.bitemporal import (
    BitemporalFactStore,
    as_time,
)
from knowledge_graphs.domain.graph_objects import PropertyNode


def store(*stated: tuple[Any, ...], single: bool = True) -> BitemporalFactStore:
    """Where Ada works, as (employer, from, to), each stated a day after the one before."""

    made = BitemporalFactStore(single_valued=["works_at"] if single else [])
    for day, (employer, start, end) in enumerate(stated, start=1):
        made.record("Ada", "works_at", employer, valid_from=start, valid_to=end, sources=[f"s{day}"], at=f"2026-01-{day:02}")
    return made


def timeline(made: BitemporalFactStore) -> list[tuple[str, str, str]]:
    return [(item.object, item.valid_from.strftime("%Y") if item.valid_from else "", item.valid_to.strftime("%Y") if item.valid_to else "")
            for item in sorted(made.history("Ada", "works_at"), key=lambda item: item.valid_from or datetime.min.replace(tzinfo=UTC))]


@pytest.mark.parametrize(("stated", "expected"), [
    # a later value ends the older one
    ([("Acme", "2019", None), ("Beta", "2021", None)], [("Acme", "2019", "2021"), ("Beta", "2021", "")]),
    ([("Acme", None, None), ("Beta", "2021", None)], [("Acme", "", "2021"), ("Beta", "2021", "")]),
    # an older one that arrives late takes the time before
    ([("Beta", "2021", None), ("Acme", "2019", None)], [("Acme", "2019", "2021"), ("Beta", "2021", "")]),
    ([("Beta", "2021", None), ("Acme", None, None)], [("Acme", "", "2021"), ("Beta", "2021", "")]),
    ([("Acme", "2015", None), ("Core", "2021", None), ("Beta", "2018", None)],
     [("Acme", "2015", "2018"), ("Beta", "2018", "2021"), ("Core", "2021", "")]),
    # the same start twice is a correction
    ([("Acme", "2019", None), ("Beta", "2019", None)], [("Beta", "2019", "")]),
    # a stated end counts; what was only thought to last does not come back
    ([("Acme", "2019", None), ("Beta", "2020", "2021")], [("Acme", "2019", "2020"), ("Beta", "2020", "2021")]),
    ([("Acme", "2019", "2025"), ("Beta", "2020", "2021")], [("Acme", "2019", "2020"), ("Beta", "2020", "2021"), ("Acme", "2021", "2025")]),
    ([("Acme", "2019", None), ("Beta", "2017", "2020")], [("Beta", "2017", "2020"), ("Acme", "2020", "")]),
    ([("Acme", "2019", "2021"), ("Beta", "2018", "2023")], [("Beta", "2018", "2023")]),
    # the same value again
    ([("Acme", "2019", None), ("Acme", "2022", None)], [("Acme", "2019", "")]),
    ([("Acme", "2019", None), ("Acme", "2017", None)], [("Acme", "2017", "")]),
    ([("Acme", "2019", None), ("Acme", "2019", "2021")], [("Acme", "2019", "2021")]),
    ([("Acme", "2019", "2021"), ("Acme", "2021", None)], [("Acme", "2019", "")]),
    ([("Acme", "2019", None), ("Acme", "2015", "2019")], [("Acme", "2015", "")]),
    ([("Acme", "2015", "2016"), ("Acme", "2019", None)], [("Acme", "2015", "2016"), ("Acme", "2019", "")]),
    ([("Acme", "2015", "2016"), ("Beta", "2016", None), ("Acme", "2019", None)],
     [("Acme", "2015", "2016"), ("Beta", "2016", "2019"), ("Acme", "2019", "")]),
])
def test_statements_settle_into_one_timeline(stated: list[Any], expected: list[Any]) -> None:
    assert timeline(store(*stated)) == expected


def test_relations_that_can_hold_several_values_keep_them_all() -> None:
    both = store(("Acme", "2019", None), ("Beta", "2021", None), single=False)
    assert timeline(both) == [("Acme", "2019", ""), ("Beta", "2021", "")]


def test_what_was_true_and_what_was_known_are_two_questions() -> None:
    made = store(("Acme", "2019", None), ("Beta", "2021", None))

    def employer(valid: str, known: str | None = None) -> list[str]:
        return [item.object for item in made.as_of(valid, known=known)]

    assert employer("2020") == ["Acme"] and employer("2022") == ["Beta"] and employer("2018") == []
    assert employer("2022", "2026-01-01") == ["Acme"], "on the first day nobody had heard of Beta"
    assert employer("2022", "2025-12-31") == []
    assert employer("2021") == ["Beta"], "a fact ends just before its end"
    assert [item.object for item in made.as_of()] == ["Beta"]


def test_an_end_and_a_retraction_differ() -> None:
    made = store(("Acme", "2019", None))
    ended = made.end("Ada", "works_at", "Acme", valid_to="2020-06-30", at="2026-02-01")
    assert ended.valid_to == datetime(2020, 6, 30, tzinfo=UTC) and ended.sources == ("s1",)
    assert made.as_of("2020") and not made.as_of("2021") and made.as_of("2021", known="2026-01-15")
    made.retract(ended.version_id, at="2026-03-01")
    made.retract(ended.version_id, at="2026-04-01")
    assert not made.as_of("2020") and made.as_of("2020", known="2026-02-15"), "it was believed then"
    assert len(made.versions) == 2, "nothing is ever deleted"
    with pytest.raises(KeyError, match="no fact 'Ada works_at Acme' holds just before 2020-01-01"):
        made.end("Ada", "works_at", "Acme", valid_to="2020")


def test_repeating_a_fact_adds_its_source_and_no_version() -> None:
    made = store(("Acme", "2019", None))
    assert made.record("Ada", "works_at", "Acme", valid_from="2020", sources=["s1", "s9"]) == ()
    assert [item.sources for item in made.versions.values()] == [("s1", "s9")]


def test_the_past_of_the_record_cannot_be_rewritten() -> None:
    made = store(("Acme", "2019", None), ("Beta", "2021", None))
    with pytest.raises(ValueError, match="cannot record something as known at 2025"):
        made.record("Ada", "works_at", "Core", at="2025-01-01")
    with pytest.raises(ValueError, match="cannot end"):
        made.record("Ada", "works_at", "Core", valid_from="2021", valid_to="2021")


def test_any_order_of_statements_gives_one_employer_at_a_time_and_keeps_every_former_belief(tmp_path: Path) -> None:
    chance = random.Random(7)
    for _ in range(150):
        made, seen = BitemporalFactStore(single_valued=["works_at"]), []
        for day in range(1, 9):
            start = chance.choice([None, *range(2010, 2020)])
            end = chance.choice([None, None, (start or 2009) + chance.randint(1, 5)])
            employer = chance.choice("ABC")
            made.record("Ada", "works_at", employer, valid_from=str(start) if start else None,
                        valid_to=str(end) if end else None, at=f"2026-01-{day:02}")
            seen.append((f"2026-01-{day:02}", _believed(made, None)))
            assert start is None or [item.object for item in made.as_of(str(start))] == [employer], "the last word counts"
        assert all(len(held) <= 1 for held in _believed(made, None).values())
        for day_, belief in seen:
            assert _believed(made, day_) == belief, "what was known on a day never changes afterwards"
    made.save(tmp_path / "facts.json")
    again = BitemporalFactStore.load(tmp_path / "facts.json")
    assert (again.versions, again.single_valued) == (made.versions, made.single_valued)


def _believed(made: BitemporalFactStore, known: str | None) -> dict[int, list[str]]:
    return {year: sorted(item.object for item in made.as_of(f"{year}-06", known=known)) for year in range(2008, 2027)}


def test_a_moment_of_the_record_is_a_graph_that_retrieval_can_read() -> None:
    made = store(("acme", "2019", None), ("beta", "2021", None))
    for language in ("French", "Dutch", "Greek"):
        made.record("Ada", "speaks", language, is_value=True, valid_from="2022")
    names = {"acme": PropertyNode(node_id="acme", labels=["Entity", "Company"], properties={"name": "Acme Ltd"})}
    index = KnowledgeIndex(made.graph("2020", names=names))
    assert [index.facts[item].sentence() for item in index.facts_of["Ada"]] == ["Ada works at Acme Ltd"]
    now = made.graph(names=names)
    assert [node.properties for node in now.nodes if node.node_id == "Ada"] == [{"name": "Ada", "speaks": ["French", "Dutch", "Greek"]}]
    (edge,) = now.edges
    assert (edge.target_id, edge.properties) == ("beta", {"valid_from": "2021-01-01T00:00:00+00:00", "source_ids": ["s2"]})


def test_times_are_read_as_people_write_them() -> None:
    assert as_time("2021") == as_time("2021-1") == as_time(date(2021, 1, 1)) == datetime(2021, 1, 1, tzinfo=UTC)
    assert as_time("2021-05-04T10:00:00+02:00") == datetime(2021, 5, 4, 8, tzinfo=UTC) and as_time(None) is None
    assert as_time(datetime(2021, 1, 1)) == datetime(2021, 1, 1, tzinfo=UTC)
    assert as_time(datetime(2021, 1, 1, tzinfo=UTC) + timedelta(days=1)) == as_time("2021-01-02")
    with pytest.raises(ValueError):
        as_time("last spring")
