"""Dataset cards: digests are enforced, splits are frozen and disjoint, IOB tags become the right spans."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
import yaml

from knowledge_graphs.capabilities.benchmark_datasets import (
    ConstructionBenchmarkLoader,
    Paragraph,
    SpanItem,
    dataset_problems,
    iob_spans,
    load_cards,
    load_split,
    split_leaks,
)
from knowledge_graphs.capabilities.benchmark_datasets.cards import DATASET_CARDS, DatasetCard
from knowledge_graphs.capabilities.benchmark_datasets.construction import CONSTRUCTION_TASKS
from knowledge_graphs.capabilities.benchmark_datasets.readers import READERS
from knowledge_graphs.common.files import file_digest

ROOT = Path(__file__).resolve().parents[1]
LABELS = {1: "PER", 2: "PER", 3: "ORG", 4: "ORG"}
BEGIN = {1, 3}


def test_iob_tags_become_character_spans_in_the_space_joined_text():
    tokens = ["Ada", "Lovelace", "met", "the", "Royal", "Society", "."]
    tags = [1, 2, 0, 0, 3, 4, 0]
    spans = iob_spans(tokens, tags, labels=LABELS, begin=BEGIN)
    text = " ".join(tokens)
    assert [(text[start:end], label) for start, end, label in spans] == [
        ("Ada Lovelace", "PER"),
        ("Royal Society", "ORG"),
    ]


def test_a_begin_tag_or_a_type_change_starts_a_new_span_and_a_stray_inside_tag_opens_one():
    tokens = ["A", "B", "C", "D", "E"]
    assert iob_spans(tokens, [1, 1, 4, 0, 2], labels=LABELS, begin=BEGIN) == [
        (0, 1, "PER"),
        (2, 3, "PER"),
        (4, 5, "ORG"),
        (8, 9, "PER"),
    ]


def _card_for(tmp_path: Path, rows: int = 12) -> DatasetCard:
    import pandas as pd

    path = tmp_path / "data" / "rows.parquet"
    path.parent.mkdir(parents=True)
    pd.DataFrame(
        {"tokens": [["Ada", "spoke", str(index)] for index in range(rows)], "ner_tags": [[1, 0, 0]] * rows}
    ).to_parquet(path)
    digest, size = file_digest(path)
    return DatasetCard.model_validate(
        {
            "id": "tiny",
            "version": "1",
            "name": "tiny",
            "source_url": "local",
            "licence": "test fixture",
            "reader": "wikiann_parquet",
            "files": {"rows": {"path": "data/rows.parquet", "sha256": digest, "bytes": size}},
            "split": {"seed": 3, "dev": 4, "test": 6},
            "fetch": "rebuild the fixture",
        }
    )


def test_splits_are_frozen_disjoint_and_sized_by_the_card(tmp_path: Path):
    card = _card_for(tmp_path)
    dev, test = load_split(card, "dev", tmp_path), load_split(card, "test", tmp_path)
    assert (len(dev), len(test)) == (4, 6)
    assert not {item.item_id for item in dev} & {item.item_id for item in test}
    assert [item.item_id for item in dev] == [item.item_id for item in load_split(card, "dev", tmp_path)]
    assert isinstance(dev[0], SpanItem) and dev[0].gold == ((0, 3, "PER"),)


def test_more_development_items_come_from_those_no_split_had_and_leave_the_test_split_as_it_was(tmp_path: Path):
    card = _card_for(tmp_path, rows=20)
    grown = card.model_copy(update={"split": card.split.model_copy(update={"more_dev": 5})})
    (dev, test), (more, same) = ([load_split(one, split, tmp_path) for split in ("dev", "test")] for one in (card, grown))
    assert same == test and more[:4] == dev and len(more) == grown.split.development == 9
    assert len({item.item_id for item in (*more, *same)}) == 15
    with pytest.raises(ValueError, match="split needs 99 items"):
        load_split(card.model_copy(update={"split": card.split.model_copy(update={"more_dev": 89})}), "dev", tmp_path)


def test_a_changed_or_missing_file_is_refused_with_the_command_that_fixes_it(tmp_path: Path):
    card = _card_for(tmp_path)
    data = tmp_path / "data" / "rows.parquet"
    data.write_bytes(data.read_bytes() + b"x")
    problems = dataset_problems(card, tmp_path)
    assert len(problems) == 1 and "has sha256" in problems[0].problem
    with pytest.raises(FileNotFoundError, match="rebuild the fixture"):
        load_split(card, "dev", tmp_path)
    shutil.rmtree(tmp_path / "data")
    assert dataset_problems(card, tmp_path)[0].problem == "is missing"


def test_a_split_larger_than_the_dataset_is_refused(tmp_path: Path):
    card = _card_for(tmp_path, rows=5)
    with pytest.raises(ValueError, match="split needs 10 items"):
        load_split(card, "dev", tmp_path)


def test_the_committed_cards_are_valid():
    cards = load_cards(ROOT)
    assert ("wikiann_en", "1") in cards, f"{DATASET_CARDS} keeps the version the published c2_entities runs used"


def test_wikiann_gold_spans_match_the_datasets_own_span_column():
    """Every converted span equals WikiANN's own ``spans`` entry for that row (runs where the file is on disk)."""

    import pandas as pd

    card = load_cards(ROOT)["wikiann_en", "1"]
    path = ROOT / card.files["rows"].path
    if not path.exists():
        pytest.skip(f"{path} is not on disk; fetch it with `{card.fetch}`")
    from knowledge_graphs.capabilities.benchmark_datasets.readers import (
        WIKIANN_BEGIN,
        WIKIANN_LABELS,
    )

    frame = pd.read_parquet(path)
    for row in frame.itertuples():
        tokens = list(row.tokens)
        text = " ".join(tokens)
        spans = iob_spans(tokens, [int(tag) for tag in row.ner_tags], labels=WIKIANN_LABELS, begin=WIKIANN_BEGIN)
        assert [f"{label}: {text[start:end]}" for start, end, label in spans] == list(row.spans), row.Index


def test_a_repeated_text_is_found_as_a_leak_and_distinct_removes_it(tmp_path: Path):
    """The pitfall of the first WikiANN split: the same sentence in both splits."""

    rows = ["Ada", "Bob", "Ada", "Cyd", "Ada", "Dee", "Bob", "Eve"]
    (tmp_path / "rows.csv").write_text("name\n" + "\n".join(rows) + "\n", encoding="utf-8")
    digest, size = file_digest(tmp_path / "rows.csv")
    fields = {"id": "names", "version": "1", "name": "names", "source_url": "local", "licence": "test fixture",
              "reader": "csv_rows", "files": {"rows": {"path": "rows.csv", "sha256": digest, "bytes": size}},
              "fetch": "rebuild the fixture"}
    leaky = DatasetCard.model_validate({**fields, "split": {"seed": 1, "dev": 3, "test": 5}})
    clean = DatasetCard.model_validate({**fields, "split": {"seed": 1, "dev": 2, "test": 3, "distinct": True}})
    assert split_leaks(leaky, tmp_path)
    assert split_leaks(clean, tmp_path) == []
    texts = [item.content for split in ("dev", "test") for item in load_split(clean, split, tmp_path)]
    assert len(texts) == len(set(texts)) == 5

    # Same shuffle, later repeats skipped: what stays keeps its order, so little else moves between the splits.
    everything = DatasetCard.model_validate({**fields, "split": {"seed": 1, "dev": 0, "test": 8}})
    shuffled = [item.content for item in load_split(everything, "test", tmp_path)]
    assert texts == list(dict.fromkeys(shuffled))


def test_a_conformance_suite_has_no_development_split(tmp_path: Path):
    (tmp_path / "c.sql").write_text("CREATE TABLE t (a int);", encoding="utf-8")
    (tmp_path / "c.ttl").write_text("# empty graph\n", encoding="utf-8")
    files = {}
    for key, name in (("C1.sql", "c.sql"), ("C1.graph", "c.ttl")):
        digest, size = file_digest(tmp_path / name)
        files[key] = {"path": name, "sha256": digest, "bytes": size}
    card = DatasetCard.model_validate(
        {"id": "suite", "version": "1", "name": "suite", "source_url": "local", "licence": "test fixture",
         "reader": "rdb2rdf_cases", "files": files, "split": {"seed": 1, "dev": 0, "test": 1}, "fetch": "rebuild"})
    assert [case.item_id for case in load_split(card, "test", tmp_path)] == ["C1"]
    with pytest.raises(ValueError, match="nothing to tune"):
        load_split(card, "dev", tmp_path)


def test_the_log_reader_pairs_each_line_with_its_own_parse(tmp_path: Path):
    header = "LineId,Date,Content,EventTemplate\n"
    raw, structured = tmp_path / "a.log", tmp_path / "a.csv"
    raw.write_text("0811 INFO start 1\n0811 INFO stop 1\n", encoding="utf-8")
    structured.write_text(header + "1,0811,start 1,start <*>\n2,0811,stop 1,stop <*>\n", encoding="utf-8")
    items = READERS["loghub"].read({"raw": raw, "structured": structured})
    assert [(item.source, item.values["Content"]) for item in items] == [
        ("0811 INFO start 1", "start 1"), ("0811 INFO stop 1", "stop 1")]
    structured.write_text(header + "1,0811,stop 1,stop <*>\n2,0811,start 1,start <*>\n", encoding="utf-8")
    with pytest.raises(ValueError, match="not of that line"):
        READERS["loghub"].read({"raw": raw, "structured": structured})


def test_the_csv_reader_keeps_quoting_and_leaves_empty_fields_out(tmp_path: Path):
    (tmp_path / "rows.csv").write_text('id,note,zip\n1,"a, b",\n', encoding="utf-8")
    (item,) = READERS["csv_rows"].read({"rows": tmp_path / "rows.csv"})
    assert item.values == {"id": "1", "note": "a, b"}
    assert item.source == 'id,note,zip\n1,"a, b",\n'


def test_the_xml_reader_keeps_repeats_attributes_and_text_with_markup_inside(tmp_path: Path):
    (tmp_path / "a.xml").write_text(
        "<Set><PubmedArticle><MedlineCitation><PMID Version='1'>7</PMID><Au>Li</Au><Au>Oz</Au>"
        "<T>H<sub>2</sub>O and <i>E. coli</i></T></MedlineCitation></PubmedArticle></Set>", encoding="utf-8")
    (item,) = READERS["pubmed_articles"].read({"articles": tmp_path / "a.xml"})
    base = "PubmedArticle/MedlineCitation[1]"
    assert item.item_id == "pmid-7"
    assert item.values == {f"{base}/PMID[1]/@Version": "1", f"{base}/PMID[1]": "7", f"{base}/Au[1]": "Li",
                           f"{base}/Au[2]": "Oz", f"{base}/T[1]": "H2O and E. coli"}


def test_the_company_facts_reader_puts_each_fact_with_its_concept_and_unit(tmp_path: Path):
    payload = {"cik": 1, "entityName": "Acme", "facts": {"us-gaap": {"Assets": {"units": {"USD": [
        {"end": "2025-12-31", "val": 5}, {"end": "2026-12-31", "val": 7}]}}}}}
    (tmp_path / "f.json").write_text(json.dumps(payload), encoding="utf-8")
    items = READERS["sec_companyfacts"].read({"facts": tmp_path / "f.json"})
    assert [item.item_id for item in items] == ["us-gaap/Assets/USD/0000", "us-gaap/Assets/USD/0001"]
    assert items[1].values == {"cik": "1", "entityName": "Acme", "taxonomy": "us-gaap", "concept": "Assets",
                               "unit": "USD", "end": "2026-12-31", "val": "7"}


def test_the_log_fields_reader_keeps_only_what_the_line_says(tmp_path: Path):
    (tmp_path / "x.log").write_text("081109 203615 148 INFO dfs.DataNode: Block blk_1 done\n", encoding="utf-8")
    (tmp_path / "x.csv").write_text(
        "LineId,Date,Time,Pid,Level,Component,Content,EventId,EventTemplate\n"
        "1,81109,203615,148,INFO,dfs.DataNode,Block blk_1 done,E1,Block <*> done\n", encoding="utf-8")
    (item,) = READERS["loghub_fields"].read({"raw": tmp_path / "x.log", "structured": tmp_path / "x.csv"})
    assert item.values == {"Timestamp": "2008-11-09T20:36:15", "Pid": "148", "Level": "INFO",
                           "Component": "dfs.DataNode", "Content": "Block blk_1 done"}


def test_matched_tables_join_rows_through_each_other_and_leave_out_rows_nobody_looked_at(tmp_path: Path):
    files = {
        "left": "id,name,price\n0,alpha,1\n1,beta,\n2,unseen,3\n",
        "right": "id,name,price\n0,Alpha,1\n1,alpha!,2\n2,gamma,3\n",
        "train": "ltable_id,rtable_id,label\n0,0,1\n1,2,0\n",
        "test": "ltable_id,rtable_id,label\n0,1,1\n",
    }
    for name, text in files.items():
        (tmp_path / f"{name}.csv").write_text(text, encoding="utf-8")
    items = READERS["matched_tables"].read({name: tmp_path / f"{name}.csv" for name in files})
    assert [[record.record_id for record in item.records] for item in items] == [
        ["left:0", "right:0", "right:1"], ["left:1"], ["right:2"]]
    assert items[1].records[0].fields == {}  # an empty field is not a fact


# The first WikiANN card leaks, which is why version 2 exists; it stays for the runs that used it.
KNOWN_LEAKS = {("wikiann_en", "1"): 16}


@pytest.mark.parametrize("key", sorted(load_cards(ROOT)), ids=lambda key: "-v".join(key))
def test_every_dataset_on_disk_matches_its_card_and_its_splits_do_not_leak(key):
    """Checksums, split sizes and leakage, on the real files (skipped where they are not downloaded)."""

    card = load_cards(ROOT)[key]
    if not all((ROOT / file.path).exists() for file in card.files.values()):
        pytest.skip(f"{card.id} is not on disk; fetch it with `{card.fetch}`")
    loader = ConstructionBenchmarkLoader(ROOT)
    assert (key in loader.datasets()) == (card.task in CONSTRUCTION_TASKS)
    if key in loader.datasets():
        protocol = loader.protocol(*key)
        assert (protocol.task, protocol.unit, protocol.dev, protocol.test) == (
            card.task, card.unit, card.split.development, card.split.test)
        assert loader.load(*key, "test") == load_split(card, "test", ROOT)
    test = load_split(card, "test", ROOT)
    dev = load_split(card, "dev", ROOT) if card.split.dev else []
    assert (len(dev), len(test)) == (card.split.development, card.split.test)
    ids = [item.item_id for item in (*dev, *test)]
    assert len(ids) == len(set(ids))
    assert len(split_leaks(card, ROOT)) == KNOWN_LEAKS.get(key, 0)


def test_an_unknown_dataset_or_version_names_the_ones_there_are():
    with pytest.raises(KeyError, match="wikiann_en v2"):
        ConstructionBenchmarkLoader(ROOT).protocol("wikiann_en", "3")


def test_no_new_spec_uses_a_dataset_version_known_to_leak():
    """Only the c2_entities spec that already ran may name it; its next version must move to version 2."""

    using = {(spec["id"], spec["version"]) for path in sorted((ROOT / "benchmarks").glob("*/spec.yaml"))
             for spec in [yaml.safe_load(path.read_text(encoding="utf-8"))]
             for dataset in ([spec["dataset"]] if "dataset" in spec else spec.get("datasets", ()))
             if (dataset["id"], dataset["version"]) in KNOWN_LEAKS}
    assert using <= {("c2_entities", "1")}


def test_two_wiki_questions_keep_their_paragraphs_and_the_facts_behind_the_answer(tmp_path: Path):
    import pandas as pd

    pd.DataFrame([{
        "_id": "q1", "type": "compositional", "question": "Who is the spouse of the director of Low Tide?", "answer": "Tomas Reyes",
        "context": json.dumps([["Low Tide", ["A film.", "Mira Voss directed it."]], ["Mira Voss", ["She married Tomas Reyes."]]]),
        "supporting_facts": json.dumps([["Low Tide", 1], ["Mira Voss", 0], ["Low Tide", 0]]),
        "evidences": json.dumps([["Low Tide", "director", "Mira Voss"], ["Mira Voss", "spouse", "Tomas Reyes"]]),
    }]).to_parquet(tmp_path / "dev.parquet")
    (item,) = READERS["two_wiki_multihop"].read({"questions": tmp_path / "dev.parquet"})
    assert (item.item_id, item.kind, item.answer, item.content) == (
        "q1", "compositional", "Tomas Reyes", "Who is the spouse of the director of Low Tide?")
    assert item.paragraphs == (Paragraph("Low Tide", "A film. Mira Voss directed it."), Paragraph("Mira Voss", "She married Tomas Reyes."))
    assert item.facts == (("Low Tide", "director", "Mira Voss"), ("Mira Voss", "spouse", "Tomas Reyes"))
    assert item.supporting == ("Low Tide", "Mira Voss")
