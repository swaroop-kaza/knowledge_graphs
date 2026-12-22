"""The dataset port: load a frozen split, and say how results on it are to be scored."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from knowledge_graphs.capabilities.benchmark_datasets.cards import Split
from knowledge_graphs.capabilities.benchmark_datasets.readers import BenchmarkItem


@dataclass(frozen=True)
class EvaluationProtocol:
    """What a result on a dataset must respect to be comparable: the task, the unit resampled, the split sizes."""

    task: str
    unit: str
    dev: int
    test: int


@runtime_checkable
class BenchmarkDatasets(Protocol):
    """A family of benchmark datasets behind one interface."""

    name: str

    def load(self, dataset: str, version: str, split: Split) -> Sequence[BenchmarkItem]:
        """The items of one split, from files whose digests match the dataset's card."""

    def protocol(self, dataset: str, version: str) -> EvaluationProtocol:
        """The evaluation settings a result on this dataset must use."""


__all__ = ["BenchmarkDatasets", "EvaluationProtocol"]
