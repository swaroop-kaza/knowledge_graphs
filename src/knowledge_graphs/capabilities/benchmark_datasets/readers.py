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
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

from lxml import etree

from knowledge_graphs.capabilities.evaluation_metrics.accuracy_metrics import TypedSpan
from knowledge_graphs.common.union_find import find, union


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


@dataclass(frozen=True)
class SourceRow:
    """One record of one source: its name, and its other fields as they stand."""

    record_id: str
    source: str
    name: str
    fields: Mapping[str, str]


@dataclass(frozen=True)
class MatchedEntity:
    """One real thing and every record of it, across the sources and within them."""

    item_id: str
    records: tuple[SourceRow, ...]

    @property
    def content(self) -> str:
        return "\n".join(f"{record.name} {' '.join(record.fields.values())}" for record in self.records)


@dataclass(frozen=True)
class Paragraph:
    """The text under one title. Two paragraphs may share a title, never both title and text."""

    title: str
    text: str


@dataclass(frozen=True)
class QuestionItem:
    """A question with its answer, the paragraphs that come with it, and what the answer rests on.

    ``facts`` are the gold statements (subject, relation, object) that lead to the answer, and
    ``supporting`` the titles of the paragraphs that hold them.
    """

    item_id: str
    kind: str
    question: str
    answer: str
    paragraphs: tuple[Paragraph, ...]
    facts: tuple[tuple[str, str, str], ...]
    supporting: tuple[str, ...]

    @property
    def content(self) -> str:
        return self.question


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


HDFS_FIELDS = ("Date", "Time", "Pid", "Level", "Component", "Content")


def read_loghub_fields(files: Mapping[str, Path]) -> list[RecordItem]:
    """Loghub HDFS: each raw log line with what is written in it.

    The published parse also has ``EventId`` and ``EventTemplate``, which its authors
    added, so no graph of the line could hold them. The day and the time of day are one
    moment, as every parser of this format reads them.
    """

    items = []
    for item in read_loghub(files):
        values = {name: item.values[name] for name in HDFS_FIELDS if name in item.values}
        day, clock = values.pop("Date").zfill(6), values.pop("Time").zfill(6)
        moment = datetime.strptime(f"{day} {clock}", "%y%m%d %H%M%S").isoformat()
        items.append(RecordItem(item.item_id, item.source_type, item.source, {"Timestamp": moment, **values}))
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


def read_matched_tables(files: Mapping[str, Path]) -> list[MatchedEntity]:
    """Two tables and labelled pairs of their rows: one item per real thing.

    The files ``left`` and ``right`` have an ``id``, a name in the second column and any
    other fields; every other file lists pairs as ``ltable_id,rtable_id,label``. Rows joined by
    a pair labelled 1, directly or through another row, are one thing. A row that is in
    no pair is left out: nobody looked at it, so nothing is known about its matches.
    """

    records: dict[str, SourceRow] = {}
    for source in ("left", "right"):
        with files[source].open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                number = row.pop("id")
                name = next(iter(row))
                key = f"{source}:{number}"
                records[key] = SourceRow(key, source, " ".join(row.pop(name).split()), _present(row))
    parent: dict[str, str] = {}
    for table in sorted(files.keys() - {"left", "right"}):
        with files[table].open(encoding="utf-8", newline="") as handle:
            for pair in csv.DictReader(handle):
                left, right = f"left:{pair['ltable_id']}", f"right:{pair['rtable_id']}"
                parent.setdefault(left, left)
                parent.setdefault(right, right)
                if pair["label"] == "1":
                    union(parent, left, right)
    together: dict[str, list[SourceRow]] = {}
    for key, record in records.items():
        if key in parent:
            together.setdefault(find(parent, key), []).append(record)
    return [MatchedEntity(group[0].record_id, tuple(group)) for group in together.values()]


def read_two_wiki_multihop(files: Mapping[str, Path]) -> list[QuestionItem]:
    """2WikiMultiHopQA: questions over two or more Wikipedia paragraphs, with the Wikidata facts behind each answer."""

    import pandas as pd

    frame = pd.read_parquet(files["questions"])
    return [
        QuestionItem(
            item_id=str(row["_id"]),
            kind=str(row["type"]),
            question=str(row["question"]),
            answer=str(row["answer"]),
            paragraphs=tuple(Paragraph(title, " ".join(sentences)) for title, sentences in json.loads(row["context"])),
            facts=tuple((subject, relation, object_) for subject, relation, object_ in json.loads(row["evidences"])),
            supporting=tuple(dict.fromkeys(title for title, _ in json.loads(row["supporting_facts"]))),
        )
        for row in frame.to_dict("records")
    ]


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
    "loghub_fields": Reader(read_loghub_fields, "record_to_graph", "log line"),
    "matched_tables": Reader(read_matched_tables, "entity_matching", "entity"),
    "csv_rows": Reader(read_csv_rows, "record_to_graph", "row"),
    "sec_companyfacts": Reader(read_sec_companyfacts, "record_to_graph", "reported fact"),
    "pubmed_articles": Reader(read_pubmed_articles, "record_to_graph", "article"),
    "two_wiki_multihop": Reader(read_two_wiki_multihop, "question_answering", "question"),
    "rdb2rdf_cases": Reader(read_rdb2rdf_cases, "direct_mapping", "test case"),
}
"""Every reader, by the name a dataset card gives in ``reader``."""


__all__ = [
    "READERS",
    "WIKIANN_BEGIN",
    "WIKIANN_LABELS",
    "BenchmarkItem",
    "MappingCase",
    "MatchedEntity",
    "Paragraph",
    "QuestionItem",
    "Reader",
    "RecordItem",
    "SourceRow",
    "SpanItem",
    "iob_spans",
]
