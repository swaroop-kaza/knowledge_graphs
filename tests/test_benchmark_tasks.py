"""Each kind of benchmark, on small data with a known answer: what it asks, scores and counts as a failure."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

from knowledge_graphs.benchmarks.spec import BenchmarkSpec, TechniqueEntry
from knowledge_graphs.benchmarks.tasks import Group
from knowledge_graphs.benchmarks.tasks import stores as stores_module
from knowledge_graphs.benchmarks.tasks.matching import LEFT_ALONE, EntityMatching, as_batch
from knowledge_graphs.benchmarks.tasks.prompts import EntityType, TypeQuestion
from knowledge_graphs.benchmarks.tasks.records import RecordToGraph, one_file
from knowledge_graphs.benchmarks.tasks.stores import (
    READS,
    STORES,
    WRITES,
    StoreRequests,
    requests_for,
)
from knowledge_graphs.capabilities.benchmark_datasets import MatchedEntity, RecordItem, SpanItem
from knowledge_graphs.capabilities.benchmark_datasets.readers import SourceRow
from knowledge_graphs.capabilities.graph_storage.synthetic_graph import synthetic_property_graph
from knowledge_graphs.core import discover
from knowledge_graphs.llm import OutputError


def _spec(task: str, **changes: object) -> BenchmarkSpec:
    return BenchmarkSpec.model_validate({
        "id": "tiny", "version": "1", "question": "?", "hypotheses": [{"id": "H1", "statement": "s"}], "task": task,
        "unit": "item", "techniques": [{"name": "a"}, {"name": "b"}], "control": "a", "metric": "m", "margin": 0.1, "decision_rule": "r",
        **changes})


# ---------------------------------------------------------------- records


CSV = [RecordItem(f"row-{n}", "csv", f"code,city\n{code},{city}\n", {"code": code, "city": city})
       for n, (code, city) in enumerate([("07030", "Hoboken"), ("10001", "New York")])]
JSON = [RecordItem("a", "json", '{"unit": "USD", "val": 5}', {"unit": "USD", "val": "5"}),
        RecordItem("b", "json", '{"unit": "EUR", "val": 7}', {"unit": "EUR", "val": "7"})]


def test_records_become_one_file_of_their_format():
    assert one_file(CSV) == ("code,city\n07030,Hoboken\n10001,New York\n", "csv")
    assert one_file(JSON)[0] == '[{"unit": "USD", "val": 5},\n{"unit": "EUR", "val": 7}]'


@pytest.mark.parametrize(("mapper", "items"), [("direct_table_mapper", CSV), ("jsonpath_mapper", JSON), ("dotted_path_json_mapper", JSON)])
def test_a_mapper_that_keeps_every_value_gets_each_record_credited_with_its_own(mapper: str, items: list[RecordItem]):
    task = RecordToGraph()
    with task.open(TechniqueEntry(name=mapper), _spec(task.name)) as answer:
        scored = answer(Group("tiny", items, "tiny v1"))
    assert [item.row[:2] for item in scored] == [(2, 2), (2, 2)]  # kept, in the source
    assert not any(item.error for item in scored)


def test_a_mapper_that_fails_loses_every_record_of_the_file():
    task = RecordToGraph()
    entry = TechniqueEntry(name="direct_table_mapper", config={"tiny": {"no_such_setting": 1}})
    with task.open(entry, _spec(task.name)) as answer:
        scored = answer(Group("tiny", CSV, "tiny v1"))
    assert [item.row for item in scored] == [(0, 2, 0, 0)] * 2 and all(item.error for item in scored)


# ---------------------------------------------------------------- matching


def _entity(number: int, *names: str) -> MatchedEntity:
    return MatchedEntity(f"left:{number}", tuple(
        SourceRow(f"{'left' if n == 0 else 'right'}:{number}{n}", "left" if n == 0 else "right", name, {"price": "1"})
        for n, name in enumerate(names)))


def test_a_resolver_sees_records_without_a_hint_of_which_belong_together():
    batch = as_batch([_entity(2, "beta", "Beta"), _entity(1, "alpha")])
    assert [entity.candidate_id for entity in batch.entities] == ["left:10", "left:20", "right:21"]
    assert "left:2" not in str([entity.properties for entity in batch.entities])


def test_a_resolver_is_scored_per_true_entity():
    task = EntityMatching()
    items = [_entity(1, "Sony PS-LX350H", "sony ps lx350h"), _entity(2, "Canon A1", "Canon camera A1"), _entity(3, "canon a1")]
    with task.open(TechniqueEntry(name="normalized_string_resolver"), _spec(task.name)) as answer:
        scored = answer(Group("tiny", items, "tiny v1"))
    joined = [item.row[3] for item in scored]
    assert joined == [0.0, 1.0, 1.0]  # "Canon A1" and "canon a1" are two different things
    assert scored[0].row == (2.0, 2.0, 2.0, 0.0, 1.0, 1.0, 1.0)


def test_joining_nothing_can_be_entered_as_a_technique():
    task, entry = EntityMatching(), TechniqueEntry(name=LEFT_ALONE)
    assert not task.check(entry).problems and task.check(TechniqueEntry(name="no_such_resolver")).problems
    with task.open(entry, _spec(task.name)) as answer:
        (scored,) = answer(Group("tiny", [_entity(1, "same", "same")], "tiny v1"))
    assert scored.row == (2.0, 1.0, 2.0, 0.0, 0.0, 0.0, 1.0) and scored.error is None


def test_the_labels_can_answer_the_first_questions_of_a_resolver():
    """Three things under two names each, too few to learn from: every pair stays open, however unlikely it is found."""
    names = ["canon powershot a1 kit", "nikon coolpix b2 set", "sony cybershot c3 bag"]
    items = [_entity(n, name, f"{name.split()[0]} {name.split()[2]} camera") for n, name in enumerate(names)]
    task, found = EntityMatching(), {}
    for questions in (0, 1, 3):
        entry = TechniqueEntry(name="asked", variant="probabilistic_resolver", config={"answered_questions": questions, "ask_from": 0.0})
        with task.open(entry, _spec(task.name)) as answer:
            scored = answer(Group("tiny", items, "tiny v1"))
        assert not any(item.error for item in scored)
        found[questions] = sum(item.row[2] == 2.0 and item.row[1] == 2.0 for item in scored)
    assert found == {0: 0, 1: 1, 3: 3}


def test_a_resolver_that_fails_leaves_every_record_alone_and_is_counted():
    task = EntityMatching()

    class Broken:
        def resolve(self, batch):
            if batch.entities:
                raise MemoryError("too many pairs")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("knowledge_graphs.benchmarks.tasks.matching.variant_for", lambda *_: SimpleNamespace(factory=Broken))
        with task.open(TechniqueEntry(name="broken"), _spec(task.name)) as answer:
            (scored,) = answer(Group("tiny", [_entity(1, "a", "b")], "tiny v1"))
    assert scored.row == (2.0, 1.0, 2.0, 0.0, 0.0, 0.0, 1.0) and scored.error == "MemoryError: too many pairs"


# ---------------------------------------------------------------- prompts


class _Model:
    """Says the first choice, and nothing usable about Paris."""

    def __init__(self, **config: object) -> None:
        self.config = config

    def ask(self, task: str, *, text: str, mention: str, entity_types: list[str]) -> SimpleNamespace:
        if mention == "Paris":
            raise OutputError("two answers")
        if mention == "Oslo":
            return SimpleNamespace(value=None, unlisted="City")
        return SimpleNamespace(value=entity_types[0], unlisted=None)


def test_a_mention_is_asked_about_with_and_without_its_type_among_the_choices(monkeypatch: pytest.MonkeyPatch):
    texts = [SpanItem("t1", "Ada met Bob", ((0, 3, "PER"),)), SpanItem("t2", "nothing here", ()),
             SpanItem("t3", "Paris grew", ((0, 5, "LOC"),))]
    monkeypatch.setattr("knowledge_graphs.benchmarks.tasks.prompts.card_groups", lambda *_: [Group("w", texts, "w v2")])
    task = EntityType(_Model)
    spec = _spec(task.name, items={"dev": 2})
    listed, missing = task.groups(spec, "dev", Path())
    assert [(q.mention, q.right) for q in listed.items] == [("Ada", "Person"), ("Paris", "Location")]
    assert [(q.choices, q.right) for q in missing.items] == [
        (("Organization", "Location"), None), (("Person", "Organization"), None)]

    with task.open(TechniqueEntry(name="m", config={"provider": "ollama", "model": "m"}), spec) as answer:
        (right, unusable), (picked, _) = answer(listed), answer(missing)
    assert right.row[:2] == (1.0, 0.0) and unusable.row[:2] == (0.0, 1.0) and "two answers" in str(unusable.error)
    assert picked.row[:2] == (0.0, 0.0)  # it had to say that none fits


def test_an_unusable_answer_is_never_right_even_when_none_fits():
    task = EntityType(_Model)
    question = TypeQuestion("q", "Paris grew", "Paris", ("Person",), None)
    with task.open(TechniqueEntry(name="m", config={"provider": "ollama", "model": "m"}), _spec(task.name)) as answer:
        (scored,) = answer(Group("g", [question], "w v2"))
    assert scored.row[:2] == (0.0, 1.0)


def test_a_type_that_is_not_on_the_list_counts_as_none_and_is_kept():
    task = EntityType(_Model)
    questions = [TypeQuestion("q", "Oslo grew", "Oslo", ("Person",), None), TypeQuestion("r", "Oslo grew", "Oslo", ("Location",), "Location")]
    with task.open(TechniqueEntry(name="m", config={"provider": "ollama", "model": "m"}), _spec(task.name)) as answer:
        fits_nothing, fits = answer(Group("g", questions, "w v2"))
    assert fits_nothing.row[:2] == (1.0, 0.0) and fits.row[:2] == (0.0, 0.0)
    assert fits_nothing.record == fits.record == {"said": None, "unlisted": "City"}


def test_a_spec_can_leave_out_the_items_that_earlier_versions_used():
    spec = _spec("entity_type", items={"dev": 2, "test": 3}, skip={"test": 4})
    assert spec.chosen(range(10), "dev") == [0, 1] and spec.chosen(range(10), "test") == [4, 5, 6]
    assert _spec("entity_type").chosen(range(3), "test") == [0, 1, 2]


# ---------------------------------------------------------------- stores


@pytest.mark.parametrize("name", ["networkx_exporter", "rdflib_sparql_engine", "ladybug_cypher_engine", "ladybug_ingestion_adapter"])
def test_every_store_in_this_process_gives_the_right_answer_to_every_request(name: str):
    if name.startswith("ladybug"):
        pytest.importorskip("ladybug")
    task = StoreRequests()
    with task.open(TechniqueEntry(name="s", variant=name), _spec(task.name)) as answer:
        for kind, requests in requests_for(600, 3, 1, "dev").items():
            if (name, kind) == ("rdflib_sparql_engine", "shortest_path"):
                continue
            assert [(item.error, item.row[2]) for item in answer(Group(kind, requests, "synthetic"))] == [(None, 0.0)] * len(requests), kind


def test_a_wrong_answer_counts_as_a_failure_at_the_time_limit(monkeypatch: pytest.MonkeyPatch):
    class Forgetful(stores_module.NetworkXStore):
        def ask(self, request):
            return "wrong"

    monkeypatch.setitem(STORES, "networkx_exporter", Forgetful)
    task = StoreRequests()
    with task.open(TechniqueEntry(name="s", variant="networkx_exporter"), _spec(task.name)) as answer:
        (scored, *_) = answer(Group("look_up", requests_for(600, 1, 1, "dev")["look_up"], "synthetic"))
    assert scored.row[2] == 1.0 and scored.row[1] == 1000 * stores_module.LIMITS.timeout_seconds
    assert "wrong answer" in str(scored.error)


def test_the_two_splits_ask_about_other_nodes_and_every_store_is_registered():
    dev, test = (requests_for(600, 20, 1, split) for split in ("dev", "test"))
    assert set(dev) == {*WRITES, *READS}
    assert [r.arguments for r in dev["look_up"]] != [r.arguments for r in test["look_up"]]
    assert all(discover().get(name) for name in STORES)


def test_a_seeded_graph_repeats_itself_has_hubs_and_links_no_two_nodes_twice():
    graph, again = (synthetic_property_graph(node_count=300, edge_factor=3, seed=4) for _ in range(2))
    pairs = [(edge.source_id, edge.target_id) for edge in graph.edges]
    assert pairs == [(edge.source_id, edge.target_id) for edge in again.edges]
    assert len(set(pairs)) == len(pairs) == 900 and all(source != target for source, target in pairs)
    linked = Counter(target for _, target in pairs)
    assert linked.most_common(1)[0][1] > 10  # the average is 3
    with pytest.raises(ValueError, match="cannot each link"):
        synthetic_property_graph(node_count=3, edge_factor=3, seed=4)
