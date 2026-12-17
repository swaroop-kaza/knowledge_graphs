"""Dataset cards: digests are enforced, splits are frozen and disjoint, IOB tags become the right spans."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from knowledge_graphs.capabilities.benchmark_datasets import (
    SpanItem,
    dataset_problems,
    iob_spans,
    load_cards,
    load_split,
)
from knowledge_graphs.capabilities.benchmark_datasets.cards import DATASET_CARDS, DatasetCard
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
    assert "wikiann_en" in cards, f"{DATASET_CARDS} lists the datasets the benchmarks read"


def test_wikiann_gold_spans_match_the_datasets_own_span_column():
    """Every converted span equals WikiANN's own ``spans`` entry for that row (runs where the file is on disk)."""

    import pandas as pd

    card = load_cards(ROOT)["wikiann_en"]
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
