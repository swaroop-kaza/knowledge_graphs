"""Each kind of benchmark, on small data with a known answer: what it asks, scores and counts as a failure."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

from knowledge_graphs.benchmarks.spec import BenchmarkSpec, TechniqueEntry
from knowledge_graphs.benchmarks.tasks import Group
from knowledge_graphs.benchmarks.tasks import stores as stores_module
from knowledge_graphs.benchmarks.tasks.answers import (
    MODEL_ALONE,
    Pool,
    QuestionAnswering,
    gold_graph,
)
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
from knowledge_graphs.capabilities.benchmark_datasets import (
    MatchedEntity,
    Paragraph,
    QuestionItem,
    RecordItem,
    SpanItem,
)
from knowledge_graphs.capabilities.benchmark_datasets.readers import SourceRow
from knowledge_graphs.capabilities.graph_storage.synthetic_graph import synthetic_property_graph
from knowledge_graphs.capabilities.graphrag.port import Context, Passage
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


# ---------------------------------------------------------------- questions


FILM = Paragraph("Low Tide (film)", "Low Tide is a drama film directed by Mira Voss.")
DIRECTOR = Paragraph("Mira Voss", "Mira Voss is a director. She is married to Tomas Reyes.")
OTHER = Paragraph("Salt", "Salt is a mineral found in the sea.")
SPOUSE = QuestionItem("q1", "compositional", "Who is the spouse of the director of film Low Tide?", "Tomas Reyes", (FILM, DIRECTOR, OTHER),
                      (("Low Tide", "director", "Mira Voss"), ("Mira Voss", "spouse", "Tomas Reyes")), ("Low Tide (film)", "Mira Voss"))
YES = QuestionItem("q2", "comparison", "Are Low Tide and Salt from the same country?", "yes", (FILM, OTHER), (), ())
ELSEWHERE = QuestionItem("q3", "inference", "Whose mother is Ada?", "Bo", (), (("Salt", "found in", "Sea"), ("Bo", "mother", "Ada")), ())


class _Reader:
    """Copies the spouse out of what it is given, and remembers another one."""

    read: list[str] = []

    def __init__(self, **config: object) -> None:
        self.config = config

    def ask(self, task: str, *, question: str, context: str = "") -> SimpleNamespace:
        self.read.append(context)
        return SimpleNamespace(value="Ann Lee" if task == "answer_from_memory" else "Tomas Reyes" if "Tomas Reyes" in context else None)

    def prompt(self, task: str) -> SimpleNamespace:
        return SimpleNamespace(output=SimpleNamespace(none="NONE"))


class _Words:
    """A text as counts of a few words: close in meaning is sharing them."""

    def encode(self, texts: list[str]) -> list[list[float]]:
        return [[float(text.casefold().count(word)) + 0.01 for word in ("low", "tide", "mira", "salt", "spouse")] for text in texts]


def _questions(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> tuple[QuestionAnswering, BenchmarkSpec, list[Group]]:
    monkeypatch.setattr("knowledge_graphs.benchmarks.tasks.answers.card_groups", lambda *_: [Group("w", [SPOUSE, YES], "w v1")])
    monkeypatch.setattr("knowledge_graphs.benchmarks.tasks.answers.load_cards", lambda _: {("w", "1"): None})
    monkeypatch.setattr("knowledge_graphs.benchmarks.tasks.answers.load_items", lambda *_: [SPOUSE, YES, ELSEWHERE])
    task = QuestionAnswering(_Reader, lambda _: _Words())
    spec = _spec(task.name, dataset={"id": "w", "version": "1"})
    return task, spec, task.groups(spec, "dev", tmp_path)


def test_questions_share_one_pool_and_a_yes_or_no_is_left_out(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    task, _, groups = _questions(monkeypatch, tmp_path)
    assert [(group.name, [task.item_record(item) for item in group.items]) for group in groups] == [
        ("several_steps", [{"item_id": "q1", "kind": "compositional"}])]
    pool = task._pool
    assert [source.content for source in pool.sources][0] == "Low Tide (film)\nLow Tide is a drama film directed by Mira Voss."
    assert len(pool.sources) == 3
    # Facts about anything in the pool count, whichever question they were given for; facts about other things do not.
    assert ("Salt", "found in", "Sea") in pool.facts and ("Bo", "mother", "Ada") not in pool.facts


def test_each_technique_reads_what_it_found_and_the_model_alone_reads_nothing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    task, spec, groups = _questions(monkeypatch, tmp_path)
    reader = {"provider": "ollama", "model": "m"}
    rows = {}
    for name, variant, config in (
        ("alone", MODEL_ALONE, {}),
        ("one passage", "passage_retriever", {"max_tokens": 100, "max_passages": 1}),
        ("facts", "neighbourhood_retriever", {"max_tokens": 100, "max_passages": 0, "graph": "gold"}),
    ):
        entry = TechniqueEntry(name=name, variant=variant, config={"reader": reader, "encoder": "e", **config})
        with task.open(entry, spec) as answer:
            _Reader.read.clear()
            (scored,) = answer(groups[0])
        assert scored.error is None
        rows[name] = (scored.row[:4], scored.record["said"], scored.record["status"], scored.row[4] > 0)
    assert rows == {
        "alone": ((0.0, 0.0, 0.0, 1.0), "Ann Lee", "answered", False),
        # The passage about the film is closest; the one that names the spouse is a step further.
        "one passage": ((0.0, 0.0, 0.5, 0.0), "", "unanswerable", True),
        "facts": ((1.0, 1.0, 1.0, 1.0), "Tomas Reyes", "answered", True),
    }
    assert "Passages:" not in _Reader.read[0] and "Mira Voss spouse Tomas Reyes" in _Reader.read[0]


def test_nothing_is_encoded_once_the_questions_are_being_answered(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """Beside a language model that fills the GPU, an encoder can return wrong vectors without an error."""

    task, spec, groups = _questions(monkeypatch, tmp_path)
    encoded: list[str] = []

    class Counting(_Words):
        def encode(self, texts: list[str]) -> list[list[float]]:
            encoded.extend(texts)
            return super().encode(texts)

    monkeypatch.setattr(task, "_encoder", lambda _: Counting())
    for variant, graph in (("passage_retriever", "none"), ("hybrid_retriever", "none"), ("neighbourhood_retriever", "gold"),
                           ("pagerank_retriever", "gold"), ("hybrid_retriever", "gold")):
        entry = TechniqueEntry(name=variant, variant=variant, config={
            "reader": {"provider": "ollama", "model": "m"}, "encoder": "e", "max_tokens": 100, "graph": graph})
        with task.open(entry, spec) as answer:
            before = len(encoded)
            answer(groups[0])
        assert encoded[before:] == [], variant
    assert SPOUSE.question in encoded and len(encoded) == len(set(encoded))


def test_a_graph_is_built_from_the_texts_once_for_every_technique_that_uses_it(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    task, spec, groups = _questions(monkeypatch, tmp_path)
    graph = {"extractor": "dependency_pattern_relation_extractor"}
    built = []
    monkeypatch.setattr("knowledge_graphs.benchmarks.tasks.answers.graph_from_texts",
                        lambda sources, _: built.append(len(sources)) or gold_graph(Pool.of([SPOUSE], [SPOUSE]).facts))
    for variant in ("neighbourhood_retriever", "pagerank_retriever"):
        entry = TechniqueEntry(name=variant, config={
            "reader": {"provider": "ollama", "model": "m"}, "encoder": "e", "max_tokens": 200, "graph": graph})
        with task.open(entry, spec) as answer:
            assert answer(groups[0])[0].record["said"] == "Tomas Reyes"
    assert built == [3]


def test_the_paragraph_about_another_thing_of_the_same_name_is_no_evidence(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    film, mineral = Paragraph("Salt (2010 film)", "Salt is a film by Phillip Noyce."), OTHER
    asked = QuestionItem("q4", "compositional", "Who directed Salt?", "Phillip Noyce", (film, mineral),
                         (("Salt", "director", "Phillip Noyce"),), ("Salt (2010 film)",))
    monkeypatch.setattr("knowledge_graphs.benchmarks.tasks.answers.card_groups", lambda *_: [Group("w", [asked], "w v1")])
    monkeypatch.setattr("knowledge_graphs.benchmarks.tasks.answers.load_cards", lambda _: {("w", "1"): None})
    monkeypatch.setattr("knowledge_graphs.benchmarks.tasks.answers.load_items", lambda *_: [asked])
    task = QuestionAnswering(_Reader, lambda _: _Words())
    task.groups(_spec(task.name, dataset={"id": "w", "version": "1"}), "dev", tmp_path)
    assert task._pool.facts == asked.facts  # the title's "(2010 film)" does not keep its facts out of the graph
    read = {source.source_id: Passage.from_source(source) for source in task._pool.sources}
    found = {title: next(key for key, name in task._pool.titles.items() if name == title) for title in (film.title, mineral.title)}
    for title, share in ((film.title, 1.0), (mineral.title, 0.0)):
        context = Context(asked.question, "test", passages=(read[found[title]],))
        assert task._evidence(asked, context, {found[title]}) == share


def test_the_gold_graph_joins_names_whatever_their_letter_case_and_keeps_dates_as_values():
    graph = gold_graph([("The Little Shop of Horrors", "publication date", "1960"), ("the little shop of Horrors", "director", "Roger Corman")])
    assert {node.properties["name"]: node.properties.get("publication date") for node in graph.nodes} == {
        "The Little Shop of Horrors": "1960", "Roger Corman": None}
    assert [edge.type for edge in graph.edges] == ["director"]
