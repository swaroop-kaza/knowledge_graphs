"""Construction benchmarks: the datasets that check how data and text become a graph."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from knowledge_graphs.capabilities.benchmark_datasets.cards import (
    DatasetCard,
    Split,
    load_cards,
    load_split,
)
from knowledge_graphs.capabilities.benchmark_datasets.port import EvaluationProtocol
from knowledge_graphs.capabilities.benchmark_datasets.readers import BenchmarkItem
from knowledge_graphs.core.registry import variant

CONSTRUCTION_TASKS = ("entity_spans", "record_to_graph", "direct_mapping")


@variant(
    "benchmark_datasets",
    "construction_benchmarks",
    name="construction_benchmark_loader",
    role="dataset_loader",
    kind="deterministic",
    sources=[
        "sf9d93c59f71",  # Text2KGBench: A Benchmark for Ontology-Driven Knowledge Graph Generation from Text (2023)
    ],
)
class ConstructionBenchmarkLoader:
    """The construction datasets with a card in ``benchmarks/datasets.yaml``, read from ``root``."""

    name = "construction_benchmark_loader"

    def __init__(self, root: Path | str = ".") -> None:
        self.root = Path(root)
        self._cards = {key: card for key, card in load_cards(self.root).items() if card.task in CONSTRUCTION_TASKS}

    def datasets(self) -> list[tuple[str, str]]:
        """``(id, version)`` of every construction dataset."""

        return sorted(self._cards)

    def load(self, dataset: str, version: str, split: Split) -> Sequence[BenchmarkItem]:
        return load_split(self._card(dataset, version), split, self.root)

    def protocol(self, dataset: str, version: str) -> EvaluationProtocol:
        card = self._card(dataset, version)
        return EvaluationProtocol(task=card.task, unit=card.unit, dev=card.split.development, test=card.split.test)

    def _card(self, dataset: str, version: str) -> DatasetCard:
        try:
            return self._cards[dataset, version]
        except KeyError:
            known = ", ".join(f"{name} v{number}" for name, number in self.datasets())
            raise KeyError(f"no construction dataset {dataset!r} version {version!r}; there are: {known}") from None


__all__ = ["CONSTRUCTION_TASKS", "ConstructionBenchmarkLoader"]
