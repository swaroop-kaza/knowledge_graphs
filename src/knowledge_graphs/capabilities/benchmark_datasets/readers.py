"""Readers that turn a dataset's files into benchmark items, one per format.

A reader returns every item of the dataset in the file's order, each with a
stable id; :func:`~knowledge_graphs.capabilities.benchmark_datasets.cards.load_split`
then applies the card's frozen split.
"""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from lxml import etree

from knowledge_graphs.capabilities.evaluation_metrics.accuracy_metrics import TypedSpan


class BenchmarkItem(Protocol):
    """What every item offers, whatever its task: a stable id, and the content a technique reads."""

    @property
    def item_id(self) -> str:
        """The same for the same item on every run."""

    @property
    def content(self) -> str:
        """What a technique is given. Two items with the same content must not sit in different splits."""


@dataclass(frozen=True)
class SpanItem:
    """A text with its gold typed character spans (end exclusive)."""

    item_id: str
    text: str
    gold: tuple[TypedSpan, ...]

    @property
    def content(self) -> str:
        return self.text


@dataclass(frozen=True)
class RecordItem:
    """One source record as it stands in its file, and the values a faithful graph of it must hold.

    ``values`` is read here with the plainest parser for the format, never with
    the library's own loaders or mappers, because those are what it checks. An
    empty field is absent from it: a missing value is not a fact.
    """

    item_id: str
    source_type: str
    source: str
    values: Mapping[str, str]

    @property
    def content(self) -> str:
        return self.source


@dataclass(frozen=True)
class MappingCase:
    """A conformance case: the SQL that creates a database, and the graph (Turtle) it must map to."""

    item_id: str
    sql: str
    gold_turtle: str

    @property
    def content(self) -> str:
        return self.sql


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


def _present(row: Mapping[str, Any]) -> dict[str, str]:
    return {key: str(value) for key, value in row.items() if value not in (None, "")}


def read_loghub(files: Mapping[str, Path]) -> list[RecordItem]:
    """Loghub: each raw log line with its published parse (time, level, component, event template)."""

    lines = files["raw"].read_text(encoding="utf-8").splitlines()
    with files["structured"].open(encoding="utf-8", newline="") as handle:
        parsed = list(csv.DictReader(handle))
    if len(lines) != len(parsed):
        raise ValueError(f"{files['raw'].name} has {len(lines)} lines and its parse has {len(parsed)}")
    items = []
    for line, row in zip(lines, parsed, strict=True):
        number = row.pop("LineId")
        if row["Content"] not in line:
            raise ValueError(f"{files['structured'].name}: the parse of line {number} is not of that line")
        items.append(RecordItem(f"line-{int(number):05d}", "log", line, _present(row)))
    return items


def read_csv_rows(files: Mapping[str, Path]) -> list[RecordItem]:
    """A CSV file: one item per row, each a complete one-row CSV with the header."""

    with files["rows"].open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows, names = list(reader), list(reader.fieldnames or [])
    items = []
    for index, row in enumerate(rows):
        text = io.StringIO()
        writer = csv.DictWriter(text, names, lineterminator="\n")
        writer.writeheader()
        writer.writerow(row)
        items.append(RecordItem(f"row-{index:05d}", "csv", text.getvalue(), _present(row)))
    return items


def read_sec_companyfacts(files: Mapping[str, Path]) -> list[RecordItem]:
    """SEC companyfacts: one item per reported fact, with the company, concept and unit it belongs to."""

    company = json.loads(files["facts"].read_text(encoding="utf-8"))
    items = []
    for taxonomy, concepts in company["facts"].items():
        for concept, detail in concepts.items():
            for unit, facts in detail["units"].items():
                for index, fact in enumerate(facts):
                    record = {"cik": company["cik"], "entityName": company["entityName"],
                              "taxonomy": taxonomy, "concept": concept, "unit": unit, **fact}
                    items.append(RecordItem(f"{taxonomy}/{concept}/{unit}/{index:04d}", "json",
                                            json.dumps(record, sort_keys=True), _present(record)))
    return items


def _xml_values(element: Any, path: str) -> Iterator[tuple[str, str]]:
    """``(path, text)`` for every attribute and text of ``element``; text with markup inside it is one value."""

    for name, value in element.attrib.items():
        yield f"{path}/@{name}", value
    children = [child for child in element if isinstance(child.tag, str)]
    mixed = bool((element.text or "").strip()) or any((child.tail or "").strip() for child in element)
    if mixed or not children:
        text = " ".join("".join(element.itertext()).split())
        if text:
            yield path, text
        return
    seen: dict[str, int] = {}
    for child in children:
        seen[child.tag] = seen.get(child.tag, 0) + 1
        yield from _xml_values(child, f"{path}/{child.tag}[{seen[child.tag]}]")


def read_pubmed_articles(files: Mapping[str, Path]) -> list[RecordItem]:
    """PubMed: one item per article, with every attribute and text of its XML by path."""

    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    items = []
    for article in etree.parse(files["articles"], parser).getroot().iter("PubmedArticle"):
        values = dict(_xml_values(article, "PubmedArticle"))
        identifier = article.findtext("MedlineCitation/PMID")
        items.append(RecordItem(f"pmid-{identifier}", "xml",
                                etree.tostring(article, encoding="unicode", with_tail=False), values))
    return items


def read_rdb2rdf_cases(files: Mapping[str, Path]) -> list[MappingCase]:
    """W3C RDB2RDF direct mapping: ``<case>.sql`` creates a database, ``<case>.graph`` is its expected graph."""

    cases = sorted(name.removesuffix(".sql") for name in files if name.endswith(".sql"))
    return [MappingCase(case, files[f"{case}.sql"].read_text(encoding="utf-8"),
                        files[f"{case}.graph"].read_text(encoding="utf-8")) for case in cases]


@dataclass(frozen=True)
class Reader:
    """How a file format becomes items, the task those items are for, and what one item is."""

    read: Callable[[Mapping[str, Path]], Sequence[BenchmarkItem]]
    task: str
    unit: str


READERS: dict[str, Reader] = {
    "wikiann_parquet": Reader(read_wikiann_parquet, "entity_spans", "sentence"),
    "loghub": Reader(read_loghub, "record_to_graph", "log line"),
    "csv_rows": Reader(read_csv_rows, "record_to_graph", "row"),
    "sec_companyfacts": Reader(read_sec_companyfacts, "record_to_graph", "reported fact"),
    "pubmed_articles": Reader(read_pubmed_articles, "record_to_graph", "article"),
    "rdb2rdf_cases": Reader(read_rdb2rdf_cases, "direct_mapping", "test case"),
}
"""Every reader, by the name a dataset card gives in ``reader``."""


__all__ = [
    "READERS",
    "WIKIANN_BEGIN",
    "WIKIANN_LABELS",
    "BenchmarkItem",
    "MappingCase",
    "Reader",
    "RecordItem",
    "SpanItem",
    "iob_spans",
]
