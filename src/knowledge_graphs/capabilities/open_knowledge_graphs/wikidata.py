"""Wikidata, from a slice: a few hundred entities copied once and pinned by checksum.

A slice is one gzipped file of JSON lines, written by ``scripts/fetch_wikidata_slice.py``:

- a header: where and when it was copied, and what the live search answered then;
- one line per entity, with its revision number and its statements;
- one line per thing those statements only mention, with its name.

External identifiers, media files and references are left out.
"""

from __future__ import annotations

import gzip
import json
import re
import unicodedata
from collections import defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from functools import cached_property
from pathlib import Path
from typing import Any

from knowledge_graphs.capabilities.benchmark_datasets.cards import (
    PinnedFiles,
    dataset_problems,
    load_pinned,
)
from knowledge_graphs.capabilities.open_knowledge_graphs.port import (
    ReferenceEntity,
    ReferenceFact,
    ReferenceMatch,
    SnapshotVersion,
    ValueType,
)
from knowledge_graphs.common.files import file_sha256
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode
from knowledge_graphs.domain.models import JsonDict, stable_id

REFERENCE_GRAPHS = Path("benchmarks/reference_graphs.yaml")
ENTITY_IRI = "http://www.wikidata.org/entity/"
LANGUAGES = ("en", "mul")
"""English first, then Wikidata's "same in every language" names, where many people's names now live."""

ABOUT_WIKIPEDIA = frozenset({
    "P373", "P910", "P935", "P1151", "P1343", "P1424", "P1464", "P1465", "P1472", "P1740", "P1791", "P1792",
    "P2354", "P2517", "P2959", "P3876", "P5008", "P6104", "P6112", "P7084", "P7561", "P7867",
})
"""Properties about Wikipedia's pages (its categories, templates and projects) and Wikidata's own records, not the entity."""

_VALUE_TYPES: Mapping[str, ValueType] = {
    "wikibase-entityid": "entity", "string": "text", "monolingualtext": "text", "time": "time",
    "quantity": "number", "globecoordinate": "coordinate",
}
_DATATYPES = frozenset({"wikibase-item", "string", "monolingualtext", "url", "time", "quantity", "globe-coordinate"})


# --------------------------------------------------------------------------- writing a slice
def slice_entity(raw: Mapping[str, Any]) -> JsonDict:
    """The part of one ``wbgetentities`` entity that a slice keeps."""

    names = [alias["value"] for language in LANGUAGES for alias in raw.get("aliases", {}).get(language, ())]
    label = _text_of(raw.get("labels", {}))
    return {
        "id": raw["id"],
        "revision": raw.get("lastrevid"),
        "modified": raw.get("modified"),
        "label": label,
        "description": _text_of(raw.get("descriptions", {})),
        "aliases": [name for name in dict.fromkeys(names) if name != label],
        "sitelinks": len(raw.get("sitelinks", {})),
        "claims": [claim for claims in raw.get("claims", {}).values() for claim in _claims(claims)],
    }


def mentioned_ids(entity: Mapping[str, Any]) -> set[str]:
    """Every entity and property id a kept entity's statements name."""

    ids: set[str] = set()
    for claim in entity["claims"]:
        for part in (claim, *claim.get("qualifiers", ())):
            ids.add(part["property"])
            if part["type"] == "entity":
                ids.add(part["value"])
            if part.get("unit"):
                ids.add(part["unit"])
    return ids


def write_slice(path: Path, header: JsonDict, entities: Iterable[JsonDict], labels: Mapping[str, str]) -> None:
    """The same content always makes the same bytes, so a checksum pins it."""

    ordered = sorted(entities, key=lambda entity: _number(entity["id"]))
    lines = [{"slice": header}, *ordered, *({"id": key, "label": labels[key]} for key in sorted(labels, key=_number))]
    text = "".join(json.dumps(line, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n" for line in lines)
    path.write_bytes(gzip.compress(text.encode("utf-8"), compresslevel=9, mtime=0))


def _claims(claims: Sequence[Mapping[str, Any]]) -> Iterator[JsonDict]:
    """A property's statements, keeping only those Wikidata holds to be current.

    Where a statement is ranked "preferred" the others give older or less exact values;
    "deprecated" ones are known to be wrong. The choice is made over all statements,
    before any is dropped: if the preferred one says "unknown", an older one is not the answer.
    """

    ranks = {claim.get("rank") for claim in claims}
    current = "preferred" if "preferred" in ranks else "normal"
    for claim in claims:
        value = _value(claim.get("mainsnak", {}))
        if claim.get("rank") != current or value is None:
            continue
        qualifiers = [part for snaks in claim.get("qualifiers", {}).values() for snak in snaks if (part := _value(snak))]
        yield {**value, "qualifiers": qualifiers} if qualifiers else value


def _value(snak: Mapping[str, Any]) -> JsonDict | None:
    """A snak as ``{property, type, value[, unit]}``; ``None`` for a kind of value a slice leaves out."""

    if snak.get("snaktype") != "value" or snak.get("datatype") not in _DATATYPES:
        return None
    kind, value = _VALUE_TYPES.get(snak["datavalue"]["type"]), snak["datavalue"]["value"]
    found: JsonDict = {"property": snak["property"], "type": kind}
    if kind == "entity":
        return {**found, "value": value["id"]}
    if kind == "time":
        text = _time_text(value["time"], value["precision"])
        return {**found, "value": text} if text else None
    if kind == "number":
        unit = value["unit"].rpartition("/")[2]
        return {**found, "value": _amount(value["amount"]), **({} if unit == "1" else {"unit": unit})}
    if kind == "coordinate":
        return {**found, "value": f"{value['latitude']:.6g}, {value['longitude']:.6g}"}
    if kind == "text":
        return {**found, "value": value["text"] if isinstance(value, Mapping) else value}
    return None


def _time_text(time: str, precision: int) -> str | None:
    """Only as exact as Wikidata says it is: a day, a month, a year, a decade or a century."""

    match = re.fullmatch(r"([+-])0*(\d+)-(\d\d)-(\d\d)T.*", time)
    if match is None or precision < 7:
        return None
    sign, year, month, day = match[1], int(match[2]), match[3], match[4]
    if precision == 7:
        return f"{_ordinal((year + 99) // 100)} century{' BC' if sign == '-' else ''}"
    if precision == 8:
        return f"{year // 10 * 10}s{' BC' if sign == '-' else ''}"
    if sign == "-":
        return f"{year} BC"
    return "-".join([f"{year:04d}", month, day][: precision - 8 if precision < 11 else 3])


def _ordinal(number: int) -> str:
    suffix = "th" if number % 100 in (11, 12, 13) else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"


def _amount(amount: str) -> int | float:
    number = float(amount)
    return int(amount) if re.fullmatch(r"[+-]?\d+", amount) else number


def _text_of(values: Mapping[str, Any]) -> str:
    return next((values[language]["value"] for language in LANGUAGES if language in values), "")


def _number(entity_id: str) -> tuple[str, int]:
    return entity_id[:1], int(entity_id[1:])


# --------------------------------------------------------------------------- reading a slice
@variant(
    "open_knowledge_graphs",
    "wikidata",
    name="wikidata_slice",
    role="reference_graph",
    kind="deterministic",
    sources=[
        "s3ee17946da0",  # Knowledge graphs and wikidata subsetting (2021)
        "s3a537344d55",  # Getting the Most Out of Wikidata: Semantic Technology Usage in Wikipedia's Knowledge Graph (2018)
        "s42eb2f21644",  # KGTK: A Toolkit for Large Knowledge Graph Manipulation and Analysis (2020)
    ],
)
class WikidataSlice:
    """A slice file as a reference graph. It never opens a connection.

    ``lookup`` compares names without regard to case, width of letters or repeated
    spaces, and with regard to everything else, so ``C`` never finds ``C++``. An exact
    name comes before one that only starts with the text, and among those the entity
    with more Wikipedia pages comes first.
    """

    name = "wikidata_slice"

    def __init__(self, path: Path | str, *, version: str = "") -> None:
        self.path = Path(path)
        self._version = version
        self._entities: dict[str, JsonDict] = {}
        self._labels: dict[str, str] = {}
        with gzip.open(self.path, "rt", encoding="utf-8") as lines:
            header = json.loads(next(lines, "{}")).get("slice")
            if header is None:
                raise ValueError(f"{self.path} is not a Wikidata slice: its first line has no header")
            self.header: JsonDict = header
            for line in lines:
                row = json.loads(line)
                if "claims" in row:
                    self._entities[row["id"]] = row
                else:
                    self._labels[row["id"]] = row["label"]

    @classmethod
    def pinned(cls, version: str = "1", root: Path | str = ".") -> WikidataSlice:
        """The slice recorded in ``benchmarks/reference_graphs.yaml``, refused if its bytes differ."""

        cards = load_pinned(Path(root) / REFERENCE_GRAPHS, "reference_graphs", PinnedFiles)
        card = cards["wikidata_slice", version]
        if problems := dataset_problems(card, Path(root)):
            raise FileNotFoundError("; ".join(str(problem) for problem in problems))
        return cls(Path(root) / card.files["slice"].path, version=version)

    def entity_ids(self) -> tuple[str, ...]:
        """The entities whose facts the slice holds."""

        return tuple(self._entities)

    def lookup(self, text: str, *, limit: int = 10) -> tuple[ReferenceMatch, ...]:
        wanted = _name_key(text)
        if not wanted:
            return ()
        best: dict[str, tuple[bool, bool, str]] = {}
        for key, names in self._names.items():
            if not key.startswith(wanted):
                continue
            for entity_id, name, is_alias in names:
                rank = (key != wanted, is_alias, name)
                if entity_id not in best or rank < best[entity_id]:
                    best[entity_id] = rank
        order = sorted(best, key=lambda item: (best[item][0], -self._entities[item]["sitelinks"], _number(item)))
        return tuple(
            ReferenceMatch(self.entity(entity_id), name, "alias" if is_alias else "label", exact=not partial)
            for entity_id in order[:limit]
            for partial, is_alias, name in (best[entity_id],)
        )

    def entity(self, entity_id: str) -> ReferenceEntity:
        row = self._entities.get(entity_id)
        if row is None:
            return ReferenceEntity(entity_id, self._labels[entity_id], ENTITY_IRI + entity_id, complete=False)
        return ReferenceEntity(
            entity_id, row["label"] or entity_id, ENTITY_IRI + entity_id, row["description"], tuple(row["aliases"]),
            popularity=row["sitelinks"], revision=str(row["revision"] or ""),
        )

    def facts(self, entity_id: str) -> tuple[ReferenceFact, ...]:
        """Empty for an entity known only by name; :attr:`ReferenceEntity.complete` tells the two apart."""

        self.entity(entity_id)  # an unknown id is an error, not an entity without facts
        return tuple(
            ReferenceFact(
                entity_id, claim["property"], self._name_of(claim["property"]), claim["value"], claim["type"],
                unit=self._name_of(claim["unit"]) if claim.get("unit") else "",
                qualifiers=tuple((self._name_of(part["property"]), self._text(part)) for part in claim.get("qualifiers", ())),
            )
            for claim in self._entities.get(entity_id, {}).get("claims", ())
            if claim["property"] not in ABOUT_WIKIPEDIA
        )

    def subgraph(self, entity_ids: Sequence[str], *, depth: int = 1) -> PropertyGraph:
        """A node per entity and an edge per fact that joins two of them.

        A value that is not an entity becomes a property of its node, as a list when there
        are several. Things known only by name end a path: the slice cannot say what lies beyond.
        """

        if depth < 0:
            raise ValueError("depth must be 0 or more")
        reached = dict.fromkeys(entity_ids)
        for entity_id in reached:
            self.entity(entity_id)
        frontier = list(reached)
        for _ in range(depth):
            around = [item for entity_id in frontier for item in self._neighbours[entity_id]]
            frontier = [item for item in dict.fromkeys(around) if item not in reached]
            reached.update(dict.fromkeys(frontier))
        nodes = [self._node(entity_id) for entity_id in reached]
        edges = [
            PropertyEdge(
                edge_id=stable_id("wikidata", entity_id, fact.property_id, str(fact.value), repr(fact.qualifiers)),
                source_id=entity_id, target_id=str(fact.value), type=_edge_type(fact.property_label),
                properties={"wikidata_property": fact.property_id, "name": fact.property_label,
                            **{_key(name): value for name, value in fact.qualifiers}},
            )
            for entity_id in reached
            for fact in self.facts(entity_id)
            if fact.value_type == "entity" and fact.value in reached
        ]
        unique = {edge.edge_id: edge for edge in edges}
        return PropertyGraph(nodes=nodes, edges=list(unique.values()), metadata={"reference_graph": self._describe()})

    def version(self) -> SnapshotVersion:
        return SnapshotVersion(
            source=self.header["source"], version=self._version, retrieved_at=self.header["retrieved_at"],
            sha256=file_sha256(self.path), entities=len(self._entities),
        )

    def _describe(self) -> JsonDict:
        version = self.version()
        return {"name": self.name, "version": version.version, "sha256": version.sha256,
                "retrieved_at": version.retrieved_at}

    @cached_property
    def _names(self) -> dict[str, list[tuple[str, str, bool]]]:
        index: dict[str, list[tuple[str, str, bool]]] = defaultdict(list)
        for entity_id, row in self._entities.items():
            for name, is_alias in [(row["label"], False), *((alias, True) for alias in row["aliases"])]:
                if key := _name_key(name):
                    index[key].append((entity_id, name, is_alias))
        return dict(index)

    @cached_property
    def _neighbours(self) -> dict[str, list[str]]:
        """Both ends of every fact that joins two entities."""

        around: dict[str, list[str]] = defaultdict(list)
        for entity_id in self._entities:
            for fact in self.facts(entity_id):
                if fact.value_type == "entity" and self._known(str(fact.value)):
                    around[entity_id].append(str(fact.value))
                    around[str(fact.value)].append(entity_id)
        return around

    def _node(self, entity_id: str) -> PropertyNode:
        entity = self.entity(entity_id)
        values: dict[str, list[Any]] = defaultdict(list)
        for fact in self.facts(entity_id):
            if fact.value_type != "entity":
                values[_key(fact.property_label)].append(f"{fact.value} {fact.unit}" if fact.unit else fact.value)
        own: JsonDict = {"name": entity.label, "wikidata_id": entity_id, "complete": entity.complete}
        if entity.complete:
            own |= {"description": entity.description, "aliases": list(entity.aliases), "revision": entity.revision}
        literal = {key: items[0] if len(items) == 1 else items for key, items in values.items()}
        return PropertyNode(node_id=entity_id, labels=["WikidataEntity"], properties={**literal, **own})

    def _known(self, entity_id: str) -> bool:
        return entity_id in self._entities or entity_id in self._labels

    def _name_of(self, entity_id: str) -> str:
        return self.entity(entity_id).label if self._known(entity_id) else entity_id

    def _text(self, part: Mapping[str, Any]) -> str:
        if part["type"] == "entity":
            return self._name_of(part["value"])
        return f"{part['value']} {self._name_of(part['unit'])}" if part.get("unit") else str(part["value"])


def _name_key(name: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", name).casefold().split())


def _key(label: str) -> str:
    return re.sub(r"\W+", "_", label.casefold()).strip("_")


def _edge_type(label: str) -> str:
    return _key(label).upper()


__all__ = [
    "ABOUT_WIKIPEDIA",
    "REFERENCE_GRAPHS",
    "WikidataSlice",
    "mentioned_ids",
    "slice_entity",
    "write_slice",
]
