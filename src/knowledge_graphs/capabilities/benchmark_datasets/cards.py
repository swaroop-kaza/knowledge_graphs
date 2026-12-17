"""Dataset cards: what a benchmark may read, with digests, provenance and a frozen split."""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from knowledge_graphs.capabilities.benchmark_datasets.readers import READERS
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
    once per version of a benchmark's spec.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    seed: int
    dev: int = Field(gt=0)
    test: int = Field(gt=0)


class DatasetCard(BaseModel):
    """A dataset the benchmarks may use: its files, where it came from and how it is split."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^[a-z0-9_]+$")
    version: str = Field(min_length=1)
    name: str = Field(min_length=1)
    source_url: str = Field(min_length=1)
    licence: str = Field(min_length=1)
    reader: str
    files: dict[str, DatasetFile]
    split: SplitRule
    fetch: str = Field(min_length=1, description="the command that downloads the files again")
    notes: str = ""

    @model_validator(mode="after")
    def _known_reader(self) -> DatasetCard:
        if self.reader not in READERS:
            raise ValueError(f"{self.id}: unknown reader {self.reader!r}; expected one of {sorted(READERS)}")
        if not self.files:
            raise ValueError(f"{self.id}: a dataset card lists at least one file")
        return self


def load_cards(root: Path) -> dict[str, DatasetCard]:
    """Every card in ``benchmarks/datasets.yaml`` under ``root``, by id."""

    payload = load_mapping(root / DATASET_CARDS, required=True)
    cards = [DatasetCard.model_validate(entry) for entry in payload.get("datasets", [])]
    by_id = {card.id: card for card in cards}
    if len(by_id) != len(cards):
        raise ValueError(f"{DATASET_CARDS}: dataset ids must be unique")
    return by_id


@dataclass(frozen=True)
class DatasetProblem:
    """Why a dataset cannot be read as recorded, and the command that fixes it."""

    dataset: str
    path: str
    problem: str
    fix: str

    def __str__(self) -> str:
        return f"{self.dataset}: {self.path} {self.problem}. Fix: {self.fix}"


def dataset_problems(card: DatasetCard, root: Path) -> list[DatasetProblem]:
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


def load_split(card: DatasetCard, split: Split, root: Path) -> Sequence[Any]:
    """The items of one split, after checking every file against the card."""

    problems = dataset_problems(card, root)
    if problems:
        raise FileNotFoundError("; ".join(str(problem) for problem in problems))
    items = list(READERS[card.reader]({name: root / file.path for name, file in card.files.items()}))
    rule = card.split
    if rule.dev + rule.test > len(items):
        raise ValueError(f"{card.id}: split needs {rule.dev + rule.test} items, the files hold {len(items)}")
    random.Random(rule.seed).shuffle(items)  # noqa: S311 (seeded, for a reproducible sample; never a secret)
    return items[: rule.dev] if split == "dev" else items[rule.dev : rule.dev + rule.test]


__all__ = [
    "DATASET_CARDS",
    "DatasetCard",
    "DatasetFile",
    "DatasetProblem",
    "Split",
    "SplitRule",
    "dataset_problems",
    "load_cards",
    "load_split",
]
