"""Dataset cards: what a benchmark may read, with digests, provenance and a frozen split."""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, model_validator

from knowledge_graphs.capabilities.benchmark_datasets.readers import READERS, BenchmarkItem
from knowledge_graphs.common.files import file_digest, load_mapping

DATASET_CARDS = Path("benchmarks/datasets.yaml")
Split = Literal["dev", "test"]


class DatasetFile(BaseModel):
    """One file of a dataset, relative to the repository root, with the digest it must have."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    path: str = Field(min_length=1)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    bytes: int = Field(gt=0)


class SplitRule(BaseModel):
    """Shuffle every item with ``seed``, then take ``dev`` items for development and the next ``test`` for testing.

    Prompts, thresholds and settings are chosen on ``dev`` only; ``test`` is read
    once per version of a benchmark's spec. ``distinct`` skips an item whose
    content an earlier one already had, so the splits cannot share a text.
    ``dev: 0`` is for a conformance suite, where there is nothing to tune.
    ``more_dev`` adds that many of the items after the test ones to the development
    split, so that a new card version can grow it and leave the test split as it was.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    seed: int
    dev: int = Field(ge=0)
    test: int = Field(gt=0)
    distinct: bool = False
    more_dev: int = Field(default=0, ge=0)

    @property
    def development(self) -> int:
        """How many items there are to tune on."""

        return self.dev + self.more_dev


class PinnedFiles(BaseModel):
    """Data copied from elsewhere: its files with their digests, where it came from and what it cannot show."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^[a-z0-9_]+$")
    version: str = Field(min_length=1)
    name: str = Field(min_length=1)
    source_url: str = Field(min_length=1)
    licence: str = Field(min_length=1)
    files: dict[str, DatasetFile] = Field(min_length=1)
    fetch: str = Field(min_length=1, description="the command that downloads the files again")
    notes: str = ""


class DatasetCard(PinnedFiles):
    """A dataset the benchmarks may use: its files, how they are read and how they are split."""

    reader: str
    split: SplitRule

    @model_validator(mode="after")
    def _known_reader(self) -> DatasetCard:
        if self.reader not in READERS:
            raise ValueError(f"{self.id}: unknown reader {self.reader!r}; expected one of {sorted(READERS)}")
        return self

    @property
    def task(self) -> str:
        """What the items are for, such as ``entity_spans``; a benchmark's spec must name the same task."""

        return READERS[self.reader].task

    @property
    def unit(self) -> str:
        """What one item is: the independent unit that intervals and tests resample."""

        return READERS[self.reader].unit


Card = TypeVar("Card", bound=PinnedFiles)


def load_pinned(path: Path, key: str, model: type[Card]) -> dict[tuple[str, str], Card]:
    """Every card listed under ``key`` in a YAML file, by id and version.

    An old version stays beside the new one, so a published run can still be checked.
    """

    cards = [model.model_validate(entry) for entry in load_mapping(path, required=True).get(key, [])]
    by_version = {(card.id, card.version): card for card in cards}
    if len(by_version) != len(cards):
        raise ValueError(f"{path}: each id and version must be unique")
    return by_version


def load_cards(root: Path) -> dict[tuple[str, str], DatasetCard]:
    """Every dataset card in ``benchmarks/datasets.yaml`` under ``root``."""

    return load_pinned(root / DATASET_CARDS, "datasets", DatasetCard)


@dataclass(frozen=True)
class DatasetProblem:
    """Why a dataset cannot be read as recorded, and the command that fixes it."""

    dataset: str
    path: str
    problem: str
    fix: str

    def __str__(self) -> str:
        return f"{self.dataset}: {self.path} {self.problem}. Fix: {self.fix}"


def dataset_problems(card: PinnedFiles, root: Path) -> list[DatasetProblem]:
    """Missing files and files whose digest or size differs from the card; empty when all match."""

    problems: list[DatasetProblem] = []
    for file in card.files.values():
        path = root / file.path
        if not path.is_file():
            problems.append(DatasetProblem(card.id, file.path, "is missing", card.fetch))
            continue
        digest, size = file_digest(path)
        if (digest, size) != (file.sha256, file.bytes):
            problems.append(
                DatasetProblem(
                    card.id,
                    file.path,
                    f"has sha256 {digest[:12]}… and {size} bytes, not {file.sha256[:12]}… and {file.bytes}",
                    f"{card.fetch} (to restore the recorded file), or a new card version for new data",
                )
            )
    return problems


def load_split(card: DatasetCard, split: Split, root: Path) -> Sequence[BenchmarkItem]:
    """The items of one split, after checking every file against the card."""

    dev, test = _splits(card, root)
    if split == "dev" and not dev:
        raise ValueError(f"{card.id} has no development split: it is a conformance suite, so there is nothing to tune")
    return dev if split == "dev" else test


def split_leaks(card: DatasetCard, root: Path) -> list[str]:
    """Ids of test items whose content the development split, or an earlier test item, already has."""

    dev, test = _splits(card, root)
    seen = {item.content for item in dev}
    leaks = []
    for item in test:
        if item.content in seen:
            leaks.append(item.item_id)
        seen.add(item.content)
    return leaks


def load_items(card: DatasetCard, root: Path) -> list[BenchmarkItem]:
    """Every item in the files' order, whatever its split, after checking every file against the card."""

    problems = dataset_problems(card, root)
    if problems:
        raise FileNotFoundError("; ".join(str(problem) for problem in problems))
    return list(READERS[card.reader].read({name: root / file.path for name, file in card.files.items()}))


def _splits(card: DatasetCard, root: Path) -> tuple[list[BenchmarkItem], list[BenchmarkItem]]:
    items, rule = load_items(card, root), card.split
    random.Random(rule.seed).shuffle(items)  # noqa: S311 (seeded, for a reproducible sample; never a secret)
    if rule.distinct:
        first: dict[str, BenchmarkItem] = {}
        for item in items:
            first.setdefault(item.content, item)
        items = list(first.values())
    used = rule.dev + rule.test
    if used + rule.more_dev > len(items):
        raise ValueError(f"{card.id}: split needs {used + rule.more_dev} items, the files hold {len(items)}")
    return items[: rule.dev] + items[used : used + rule.more_dev], items[rule.dev : used]


__all__ = [
    "DATASET_CARDS",
    "DatasetCard",
    "DatasetFile",
    "DatasetProblem",
    "PinnedFiles",
    "Split",
    "SplitRule",
    "dataset_problems",
    "load_cards",
    "load_items",
    "load_pinned",
    "load_split",
    "split_leaks",
]
