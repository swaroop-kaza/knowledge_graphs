"""Readers that turn a dataset's files into benchmark items, one per format.

A reader returns every item of the dataset in the file's order, each with a
stable id; :func:`~knowledge_graphs.capabilities.benchmark_datasets.cards.load_split`
then applies the card's frozen split.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from knowledge_graphs.capabilities.evaluation_metrics.accuracy_metrics import TypedSpan


@dataclass(frozen=True)
class SpanItem:
    """A text with its gold typed character spans (end exclusive)."""

    item_id: str
    text: str
    gold: tuple[TypedSpan, ...]


def iob_spans(
    tokens: Sequence[str], tags: Sequence[int], *, labels: Mapping[int, str], begin: Collection[int]
) -> list[TypedSpan]:
    """Typed character spans in ``" ".join(tokens)`` from integer IOB tags.

    ``labels`` maps every non-outside tag to its type; a tag missing from it is
    outside. A span starts at a tag in ``begin`` or wherever the type changes,
    so an inside tag with no begin before it still opens a span.
    """

    spans: list[TypedSpan] = []
    current: tuple[int, int, str] | None = None
    cursor = 0
    for token, tag in zip(tokens, tags, strict=True):
        start, end = cursor, cursor + len(token)
        cursor = end + 1
        label = labels.get(int(tag))
        if label is None:
            if current is not None:
                spans.append(current)
            current = None
            continue
        if current is None or current[2] != label or int(tag) in begin:
            if current is not None:
                spans.append(current)
            current = (start, end, label)
        else:
            current = (current[0], end, label)
    if current is not None:
        spans.append(current)
    return spans


WIKIANN_LABELS = {1: "PER", 2: "PER", 3: "ORG", 4: "ORG", 5: "LOC", 6: "LOC"}
WIKIANN_BEGIN = frozenset({1, 3, 5})


def read_wikiann_parquet(files: Mapping[str, Path]) -> list[SpanItem]:
    """WikiANN rows: tokens joined by single spaces, gold PER/ORG/LOC spans from the IOB tags."""

    import pandas as pd

    frame = pd.read_parquet(files["rows"])
    items: list[SpanItem] = []
    for index, (tokens, tags) in enumerate(zip(frame["tokens"], frame["ner_tags"], strict=True)):
        words = [str(token) for token in tokens]
        items.append(
            SpanItem(
                item_id=f"row-{index:05d}",
                text=" ".join(words),
                gold=tuple(iob_spans(words, list(tags), labels=WIKIANN_LABELS, begin=WIKIANN_BEGIN)),
            )
        )
    return items


READERS: dict[str, Callable[[Mapping[str, Path]], Sequence[Any]]] = {
    "wikiann_parquet": read_wikiann_parquet,
}
"""Every reader, by the name a dataset card gives in ``reader``."""


__all__ = ["READERS", "WIKIANN_BEGIN", "WIKIANN_LABELS", "SpanItem", "iob_spans", "read_wikiann_parquet"]
