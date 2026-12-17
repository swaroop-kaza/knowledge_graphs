"""``benchmark_datasets``: pinned dataset cards, checksum checks and frozen splits.

Datasets are configuration, not registered techniques: each one is a card in
``benchmarks/datasets.yaml`` naming its files with their SHA-256 digests, its
source and licence, the reader for its format and the rule that splits it.
:func:`load_split` refuses to read a dataset whose files are missing or differ
from the card, so every benchmark run reads exactly the recorded bytes.
"""

from knowledge_graphs.capabilities.benchmark_datasets.cards import (
    DatasetCard,
    DatasetFile,
    DatasetProblem,
    SplitRule,
    dataset_problems,
    load_cards,
    load_split,
)
from knowledge_graphs.capabilities.benchmark_datasets.readers import SpanItem, iob_spans

__all__ = [
    "DatasetCard",
    "DatasetFile",
    "DatasetProblem",
    "SpanItem",
    "SplitRule",
    "dataset_problems",
    "iob_spans",
    "load_cards",
    "load_split",
]
