"""Contract tier: what changes is ended and not lost, sessions share one memory, and what is forgotten is gone."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from knowledge_graphs.capabilities.agent_memory.memory import (
    MEMORY_RELATIONS,
    WRITTEN_NAMES,
    TemporalAgentMemory,
    in_third_person,
)
from knowledge_graphs.capabilities.agent_memory.periods import (
    PLAINLY_OVER,
    Period,
    is_date,
    stated_period,
)
from knowledge_graphs.capabilities.agent_memory.port import Memory
from knowledge_graphs.capabilities.entity_resolution.matchers import RapidFuzzResolver
from knowledge_graphs.core import discover
from knowledge_graphs.domain.models import (
    ConstructionBatch,
    EntityCandidate,
    RelationCandidate,
    SourceRecord,
)
from knowledge_graphs.llm.testing import by_task, question, scripted_llm
from tests.capabilities.test_graphrag_contract import WordCounts

_PATTERNS = {  # what stands for a language model here: a few verbs between two names
    "WORKS_AT": r"(?:works? (?:at|for)|worked at|joined|left)", "LIVES_IN": r"(?:lives? in|lived in|live in|moved to)",
    "LIKES": r"(?:likes?|liked)", "KNOWS": r"(?:knows|met)"}
_NAME = r"[A-Z][\w']*(?: [A-Z][\w']*)*"
_TYPES = {"WORKS_AT": "Organization", "LIVES_IN": "Place", "LIKES": "Topic", "KNOWS": "Person"}


class VerbExtractor:
    name = technique = "verb_extractor"

    def extract(self, source: SourceRecord) -> ConstructionBatch:
        text, entities, relations = source.content or "", {}, []
        for relation, verbs in _PATTERNS.items():
            for found in re.finditer(rf"({_NAME}) (?:has |no longer |used to )?{verbs} ({_NAME})", text):
                if relation == "WORKS_AT" and " left " in found[0]:
                    continue  # an extractor of facts says nothing of a fact that ends
                ends = []
                for name, kind in ((found[1], "Person"), (found[2], _TYPES[relation])):
                    entities.setdefault(name, EntityCandidate.build(
                        entity_type=kind, name=name, evidence=[], extractor_name=self.name, technique=self.technique))
                    ends.append(entities[name].candidate_id)
                relations.append(RelationCandidate.build(source=ends[0], relation_type=relation, target=ends[1], evidence=[],
                                                         extractor_name=self.name, technique=self.technique))
        return ConstructionBatch(entities=list(entities.values()), relations=relations)


def memory(*episodes: tuple[str, str], **options: Any) -> TemporalAgentMemory:
    made = TemporalAgentMemory(VerbExtractor(), encoder=WordCounts(), relations=MEMORY_RELATIONS, **options)
    for time, text in episodes:
        made.add_episode(text, time=time, actor="Ada")
    return made


def timeline(made: TemporalAgentMemory, relation: str = "WORKS_AT", who: str = "Ada") -> list[tuple[str, str, str]]:
    (person,) = [entity for entity, node in made.entities.items() if node.properties["name"] == who]
    return [(made.entities[item.object].properties["name"], str(item.valid_from)[:10], str(item.valid_to)[:10])
            for item in made.facts.history(person, relation)]


def told(made: TemporalAgentMemory, query: str, as_of: str | None = None) -> list[str]:
    return [fact.sentence() for fact in made.search(query, as_of=as_of).facts]


LIFE = (("2024-01-10", "I work at Acme. I live in Porto."), ("2024-06-01", "I moved to Oslo in May 2024."),
        ("2024-09-15", "I left Acme last month. I joined Beta Labs on 1 September 2024."))


# --------------------------------------------------------------------------- facts over time
def test_a_later_fact_ends_the_one_it_contradicts_and_the_past_can_still_be_asked_about() -> None:
    made = memory(*LIFE)
    assert timeline(made) == [("Acme", "2024-01-10", "2024-08-01"), ("Beta Labs", "2024-09-01", "None")]
    assert timeline(made, "LIVES_IN") == [("Porto", "2024-01-10", "2024-05-01"), ("Oslo", "2024-05-01", "None")]
    assert "Ada works at Beta Labs (since 2024-09-01)" in told(made, "Where does Ada work?")
    assert not any("Acme" in fact for fact in told(made, "Where does Ada work?"))
    assert "Ada works at Acme (since 2024-01-10 until 2024-08-01)" in told(made, "Where does Ada work?", "2024-02-01")
    assert not any("works at" in fact for fact in told(made, "Where does Ada work?", "2024-08-15")), "between two jobs"
    assert told(made, "Where does Ada work?", "2023-01-01") == [] and not made.search("Ada", as_of="2023-01-01").passages


def test_what_is_found_leads_back_to_what_was_said() -> None:
    made = memory(*LIFE)
    found = made.search("Where does Ada live?")
    (fact,) = [item for item in found.facts if "lives in" in item.predicate]
    assert [made.episodes[item].text for item in fact.passages] == ["I moved to Oslo in May 2024."]
    assert found.passages[0].text == "Ada, 2024-06-01: I moved to Oslo in May 2024."


@pytest.mark.parametrize(("episodes", "expected"), [
    # told again, in another session and another spelling
    ([("2024-01-10", "I work at Acme."), ("2024-03-01", "I work at ACME Ltd.")], [("Acme", "2024-01-10", "None")]),
    ([("2024-01-10", "I work at Acme."), ("2024-03-01", "I work at Acme since 2019.")], [("Acme", "2019-01-01", "None")]),
    # an end with nothing known before it
    ([("2024-01-10", "I no longer work at Acme.")], [("Acme", "None", "2024-01-10")]),
    ([("2024-01-10", "I worked at Acme in 2019.")], [("Acme", "2019-01-01", "2020-01-01")]),
    ([("2024-01-10", "I worked at Acme from 2015 to 2019.")], [("Acme", "2015-01-01", "2019-01-01")]),
    # a former job says nothing against a present one
    ([("2024-01-10", "I work at Beta Labs."), ("2024-02-01", "I used to work at Acme.")],
     [("Acme", "None", "2024-01-10"), ("Beta Labs", "2024-01-10", "None")]),
    ([("2024-01-10", "I used to work at Acme."), ("2024-01-11", "I used to work at Core.")], [("Acme", "None", "2024-01-10")]),
    # over before it was first told
    ([("2024-01-10", "I work at Acme."), ("2024-02-01", "I left Acme in 2020.")], [("Acme", "None", "2020-01-01")]),
    ([("2024-01-10", "I work at Acme."), ("2024-02-01", "I left Acme."), ("2024-03-01", "I no longer work at Acme.")],
     [("Acme", "2024-01-10", "2024-02-01")]),
    # not yet
    ([("2024-01-10", "I work at Acme."), ("2024-02-10", "I joined Beta Labs next month.")],
     [("Acme", "2024-01-10", "2024-03-01"), ("Beta Labs", "2024-03-01", "None")]),
])
def test_episodes_settle_into_one_timeline(episodes: list[Any], expected: list[Any]) -> None:
    assert timeline(memory(*episodes)) == expected


def test_a_model_says_whether_a_past_tense_ends_or_begins_a_fact() -> None:
    def judged(messages: Any) -> str:
        return "no" if "lives in Porto" in question(messages) else "yes"

    llm = scripted_llm(by_task({"fact_still_true": judged}))
    made = memory(("2024-01-10", "I live in Porto."), ("2024-03-01", "I sold the flat in Porto and moved to Oslo."), llm=llm)
    assert timeline(made, "LIVES_IN") == [("Porto", "2024-01-10", "2024-03-01")] and len(llm.implementation.calls) == 1
    unsure = memory(("2024-01-10", "I work at Acme."), ("2024-03-01", "I left Acme."), llm=scripted_llm(lambda _: "perhaps"))
    assert timeline(unsure) == [("Acme", "2024-01-10", "2024-03-01")], "without a usable answer the words decide"


def test_names_are_resolved_against_what_is_known() -> None:
    made = memory(("2024-01-10", "Ben works at Acme Corporation."), ("2024-01-11", "Cleo works at Acme."), ("2024-01-12", "Dan works at Acme Corporaton."))
    assert len({node.properties["name"] for node in made.entities.values() if node.labels[-1] == "Organization"}) == 2
    fuzzy = memory(("2024-01-10", "Ben works at Acme Corporation."), ("2024-01-12", "Dan works at Acme Corporaton."), resolver=RapidFuzzResolver())
    (company,) = [node for node in fuzzy.entities.values() if node.labels[-1] == "Organization"]
    assert company.properties == {"name": "Acme Corporation", "aliases": ["Acme Corporaton"]}


def test_what_cannot_be_is_not_believed_but_the_episode_is_kept() -> None:
    class Confused(VerbExtractor):
        def extract(self, source: SourceRecord) -> ConstructionBatch:
            batch = super().extract(source)
            turned = [item.model_copy(update={"source": item.target, "target": item.source}) for item in batch.relations]
            return batch.model_copy(update={"relations": turned})

    made = TemporalAgentMemory(Confused(), encoder=WordCounts(), relations=MEMORY_RELATIONS)
    assert made.add_episode("I work at Acme.", actor="Ada").facts == ()
    dated = memory(("2024-01-10", "I joined Monday."), ("2024-01-10", "I joined September."))
    assert timeline(dated) == [("Monday", "2024-01-10", "None")], "a date is nobody's employer"
    assert [item.text for item in made.search("Where does Ada work?").passages][0].endswith("I work at Acme.")


def test_the_same_episode_counts_once() -> None:
    made = memory(LIFE[0], LIFE[0])
    assert len(made.episodes) == 1 and made.add_episode("  ").facts == ()
    empty = memory()
    assert empty.search("Anything?").passages == () and not empty.episodes


# --------------------------------------------------------------------------- forgetting
def test_forgetting_an_episode_undoes_all_it_caused_and_leaves_no_trace_of_it(tmp_path: Path) -> None:
    made = memory(*LIFE, path=tmp_path / "memory.json")
    assert made.forget(about="Beta Labs") == 1
    assert timeline(made) == [("Acme", "2024-01-10", "None")], "the end of Acme was told in the same episode"
    assert not made.search("Beta Labs").passages or all("Beta" not in item.text for item in made.search("Beta Labs").passages)
    text = (tmp_path / "memory.json").read_text(encoding="utf-8")
    assert "Beta" not in text and json.loads(text)["forgotten"][0]["episodes"] == 1
    assert not any("Beta" in str(node.properties) for node in made.entities.values()) and not any("Beta" in key for key in made.encoder.vectors)


def test_what_two_episodes_tell_survives_forgetting_one() -> None:
    made = memory(("2024-01-10", "I work at Acme."), ("2024-03-01", "I work at Acme."))
    assert made.forget(before="2024-02-01") == 1 and timeline(made) == [("Acme", "2024-03-01", "None")]
    assert made.forget(about="Acme", before="2024-02-01") == 0
    assert made.forget(about="Ada") == 1 and not made.episodes and not made.entities, "she said all of it"
    with pytest.raises(ValueError, match="say what to forget"):
        made.forget()


def test_a_memory_reads_the_same_after_a_restart(tmp_path: Path) -> None:
    made = memory(*LIFE, path=tmp_path / "deep" / "memory.json")
    again = memory(path=tmp_path / "deep" / "memory.json")
    assert (again.episodes, again.entities, again.facts.versions) == (made.episodes, made.entities, made.facts.versions)
    assert told(again, "Where does Ada work?") == told(made, "Where does Ada work?")
    assert again.add_episode("I joined Core in 2025.", time="2025-02-01", actor="Ada").facts and len(timeline(again)) == 3
    assert [item.name for item in (tmp_path / "deep").iterdir()] == ["memory.json"]


# --------------------------------------------------------------------------- reading times and speakers
SAID = datetime(2024, 9, 18, 15, 30, tzinfo=UTC)  # a Wednesday


def day(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


@pytest.mark.parametrize(("sentence", "period"), [
    ("Ada works at Acme.", Period()),
    ("Ada works at Acme since 2019.", Period(day("2019-01-01"))),
    ("Ada works at Acme since March.", Period(day("2024-03-01"))),
    ("Ada works at Acme since November.", Period(day("2023-11-01"))),
    ("Since 3 March 2022, Ada works at Acme.", Period(day("2022-03-03"))),
    ("Ada worked at Acme from 2015 to 2019.", Period(day("2015-01-01"), day("2019-01-01"))),
    ("Ada worked there between May 2015 and 2 June 2019.", Period(day("2015-05-01"), day("2019-06-02"))),
    ("Ada worked at Acme until last year.", Period(None, day("2023-01-01"))),
    ("Ada joined on March 3, 2022.", Period(on=(day("2022-03-03"), day("2022-03-04")))),
    ("Ada joined on 2022-03-03.", Period(on=(day("2022-03-03"), day("2022-03-04")))),
    ("Ada joined in December 2022.", Period(on=(day("2022-12-01"), day("2023-01-01")))),
    ("Ada joined yesterday.", Period(on=(day("2024-09-17"), day("2024-09-18")))),
    ("Ada joined last week.", Period(on=(day("2024-09-09"), day("2024-09-16")))),
    ("Ada joined two months ago.", Period(on=(day("2024-07-01"), day("2024-08-01")))),
    ("Ada joined 10 days ago.", Period(on=(day("2024-09-08"), day("2024-09-09")))),
    ("Ada may know May.", Period()),
    ("Ada lives at number 1200.", Period()),
])
def test_the_time_a_sentence_states_is_read(sentence: str, period: Period) -> None:
    assert stated_period(sentence, SAID) == period


def test_a_date_is_told_from_a_name() -> None:
    assert is_date("1 September 2025") and is_date("2019") and is_date("yesterday")
    assert not is_date("May") and not is_date("Area 51") and not is_date("Acme")


def test_names_are_found_by_how_they_are_written() -> None:
    def names(text: str) -> list[str]:
        batch = WRITTEN_NAMES.extract(SourceRecord(source_id="s", source_type="text", source_name="s", content=text))
        return [item.name for item in batch.entities]

    assert names("In May Ben met Ada's boss Zoë O'Brien at the Bank of Oslo") == ["In", "Ben", "Ada", "Zoë O'Brien", "Bank of Oslo"]
    assert names("On Monday Émile left Beta Labs, and May stayed.") == ["On", "Émile", "Beta Labs", "May"]


@pytest.mark.parametrize(("sentence", "over"), [
    ("Ada used to live in Rome.", True), ("Ada no longer works at Acme.", True),
    ("Ada used to hate it, but lives in Rome.", False), ("Ada no longer works at Acme and lives in Rome.", False), ("Ada left Acme.", False)])
def test_a_sentence_that_only_says_something_is_over_needs_no_model(sentence: str, over: bool) -> None:
    assert (PLAINLY_OVER.search(sentence) is not None) is over


def test_a_speaker_is_named_in_their_own_statements() -> None:
    assert in_third_person("I'm Ada and I've met my boss; he likes me. It is mine, I think.", "Ada") == (
        "Ada is Ada and Ada has met Ada's boss; he likes Ada. It is Ada's, Ada think.")
    assert in_third_person("In Iceland I sing.", "Mia") == "In Iceland Mia sing."


def test_the_memory_is_registered_behind_its_port() -> None:
    assert [spec.name for spec in discover().by_role("memory")] == [memory().name] and isinstance(memory(), Memory)
