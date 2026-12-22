"""Contract tier: a reference graph answers from its fixed copy, says what it does not know, and never goes online.

The slice here is written from hand-made entities in Wikidata's own JSON format. The copy of the
real graph is checked at the end, when it is on this computer.
"""

from __future__ import annotations

import gzip
import json
import socket
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml

from knowledge_graphs.capabilities.benchmark_datasets.cards import PinnedFiles, load_pinned
from knowledge_graphs.capabilities.entity_linking.linking import (
    WikidataLinker,
    WikidataLinkerConfig,
)
from knowledge_graphs.capabilities.open_knowledge_graphs import ReferenceKG
from knowledge_graphs.capabilities.open_knowledge_graphs.wikidata import (
    ABOUT_WIKIPEDIA,
    REFERENCE_GRAPHS,
    WikidataSlice,
    mentioned_ids,
    slice_entity,
    write_slice,
)
from knowledge_graphs.common.files import file_digest
from knowledge_graphs.domain.evidence import span_evidence
from knowledge_graphs.domain.models import ConstructionBatch, EntityCandidate, SourceRecord

ROOT = Path(__file__).resolve().parents[2]
NAMES = {"P31": "instance of", "P17": "country", "P1082": "population", "P571": "inception", "P580": "start time",
         "P2046": "area", "P1448": "official name", "P625": "coordinate location", "P1376": "capital of",
         "Q515": "city", "Q712226": "square kilometre", "Q8646": "Hong Kong"}


def snak(property_id: str, datatype: str, kind: str, value: Any) -> dict[str, Any]:
    return {"snaktype": "value", "property": property_id, "datatype": datatype,
            "datavalue": {"type": kind, "value": value}}


def item(property_id: str, target: str) -> dict[str, Any]:
    return snak(property_id, "wikibase-item", "wikibase-entityid", {"id": target, "entity-type": "item"})


def time(property_id: str, when: str, precision: int) -> dict[str, Any]:
    return snak(property_id, "time", "time", {"time": when, "precision": precision})


def amount(property_id: str, value: str, unit: str = "1") -> dict[str, Any]:
    unit = unit if unit == "1" else f"http://www.wikidata.org/entity/{unit}"
    return snak(property_id, "quantity", "quantity", {"amount": value, "unit": unit})


def claims(*parts: dict[str, Any] | tuple[dict[str, Any], str, list[dict[str, Any]]]) -> dict[str, list[Any]]:
    grouped: dict[str, list[Any]] = {}
    for part in parts:
        main, rank, extra = part if isinstance(part, tuple) else (part, "normal", [])
        qualifiers: dict[str, list[Any]] = {}
        for qualifier in extra:
            qualifiers.setdefault(qualifier["property"], []).append(qualifier)
        claim = {"mainsnak": main, "rank": rank, **({"qualifiers": qualifiers} if qualifiers else {})}
        grouped.setdefault(main["property"], []).append(claim)
    return grouped


def raw(entity_id: str, label: str, description: str, *, aliases: tuple[str, ...] = (), pages: int = 0,
        language: str = "en", **found: Any) -> dict[str, Any]:
    return {
        "id": entity_id, "lastrevid": 7, "modified": "2026-12-01T00:00:00Z",
        "labels": {language: {"value": label}}, "descriptions": {"en": {"value": description}},
        "aliases": {"en": [{"value": alias} for alias in aliases]},
        "sitelinks": {f"wiki{number}": {} for number in range(pages)}, **found,
    }


RAW = [
    raw("Q90", "Paris", "capital of France", aliases=("City of Light", "Lutetia"), pages=9, claims=claims(
        item("P31", "Q515"), item("P17", "Q142"),
        (amount("P1082", "+2000000"), "normal", [time("P580", "+1990-00-00T00:00:00Z", 9)]),
        (amount("P1082", "+2100000"), "preferred", [time("P580", "+2020-00-00T00:00:00Z", 9)]),
        (amount("P1082", "+5"), "deprecated", []),
        amount("P2046", "+105.4", "Q712226"), time("P571", "-0250-01-01T00:00:00Z", 9),
        snak("P625", "globe-coordinate", "globecoordinate", {"latitude": 48.8566, "longitude": 2.3522}),
        snak("P373", "string", "string", "Paris"), snak("P214", "external-id", "string", "158822968"),
        snak("P18", "commonsMedia", "string", "Paris.jpg"),
    )),
    raw("Q167646", "Paris", "Trojan prince", pages=4),
    raw("Q830149", "Paris", "city in Texas", aliases=("Paris, Texas",), pages=5, claims=claims(item("P31", "Q515"))),
    raw("Q142", "France", "country in Europe", pages=8, claims=claims(
        {"snaktype": "somevalue", "property": "P1082", "datatype": "quantity"},
        snak("P1448", "monolingualtext", "monolingualtext", {"text": "République française", "language": "fr"}),
    )),
    raw("Q1", "C", "programming language", pages=3),
    raw("Q2", "C++", "programming language", pages=6),
    raw("Q3", "Parisii", "Gallic tribe", pages=1, language="mul"),
]


@pytest.fixture
def slice_path(tmp_path: Path) -> Path:
    path = tmp_path / "slice.jsonl.gz"
    entities = [slice_entity(entity) for entity in RAW]
    known = {entity["id"] for entity in entities}
    mentioned = set().union(*map(mentioned_ids, entities)) - known
    write_slice(path, {"source": "test", "retrieved_at": "2026-12-22T00:00:00+00:00", "searches": {}}, entities,
                {key: NAMES[key] for key in mentioned if key in NAMES})
    return path


@pytest.fixture
def graph(slice_path: Path) -> WikidataSlice:
    return WikidataSlice(slice_path, version="test")


@pytest.fixture
def offline(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    def refuse(*_args: Any, **_kwargs: Any) -> None:
        raise AssertionError("a reference graph opened a network connection")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    yield


def values(graph: WikidataSlice, entity_id: str, name: str) -> list[Any]:
    return [fact.value for fact in graph.facts(entity_id) if fact.property_label == name]


# --------------------------------------------------------------------------- looking a name up
@pytest.mark.usefixtures("offline")
def test_a_name_finds_every_entity_that_carries_it_most_widely_known_first(graph: WikidataSlice) -> None:
    assert isinstance(graph, ReferenceKG)
    found = graph.lookup("paris")
    assert [match.entity.entity_id for match in found] == ["Q90", "Q830149", "Q167646", "Q3"]
    assert [match.exact for match in found] == [True, True, True, False]
    assert graph.lookup("PARIS", limit=1)[0].entity.description == "capital of France"
    assert graph.lookup("Ｐａｒｉｓ ")[0].entity.entity_id == "Q90"


def test_an_alias_is_reported_as_the_name_that_matched(graph: WikidataSlice) -> None:
    (match,) = graph.lookup("lutetia")
    assert (match.entity.label, match.matched, match.kind, match.exact) == ("Paris", "Lutetia", "alias", True)


def test_punctuation_that_changes_the_name_changes_the_answer(graph: WikidataSlice) -> None:
    assert [match.entity.entity_id for match in graph.lookup("C++")] == ["Q2"]
    assert graph.lookup("C", limit=1)[0].entity.entity_id == "Q1"
    assert graph.lookup("   ") == graph.lookup("Atlantis") == ()


def test_a_name_kept_in_every_language_at_once_is_read(graph: WikidataSlice) -> None:
    assert graph.entity("Q3").label == "Parisii"


# --------------------------------------------------------------------------- what is held to be true
def test_only_the_current_value_is_a_fact_and_keeps_its_date(graph: WikidataSlice) -> None:
    (population,) = [fact for fact in graph.facts("Q90") if fact.property_id == "P1082"]
    assert population.value == 2_100_000 and population.qualifiers == (("start time", "2020"),)


def test_values_keep_their_unit_and_are_only_as_exact_as_the_source(graph: WikidataSlice) -> None:
    (area,) = [fact for fact in graph.facts("Q90") if fact.property_id == "P2046"]
    assert (area.value, area.unit) == (105.4, "square kilometre")
    assert values(graph, "Q90", "inception") == ["250 BC"]
    assert values(graph, "Q90", "coordinate location") == ["48.8566, 2.3522"]
    assert values(graph, "Q142", "official name") == ["République française"]


@pytest.mark.parametrize(("when", "precision", "text"), [
    ("+1889-03-31T00:00:00Z", 11, "1889-03-31"), ("+1889-03-00T00:00:00Z", 10, "1889-03"),
    ("+1889-00-00T00:00:00Z", 9, "1889"), ("+1880-00-00T00:00:00Z", 8, "1880s"),
    ("+1801-00-00T00:00:00Z", 7, "19th century"), ("+2000-00-00T00:00:00Z", 7, "20th century"),
])
def test_a_date_is_written_to_the_precision_wikidata_gives(when: str, precision: int, text: str) -> None:
    entity = slice_entity(raw("Q5", "Tower", "", claims=claims(time("P571", when, precision))))
    assert [claim["value"] for claim in entity["claims"]] == [text]


def test_an_unknown_value_is_not_a_fact_and_neither_are_wikipedia_pages_media_or_external_ids(
    graph: WikidataSlice,
) -> None:
    assert values(graph, "Q142", "population") == []
    assert {fact.property_id for fact in graph.facts("Q90")} == {"P31", "P17", "P1082", "P2046", "P571", "P625"}


def test_known_only_by_name_is_told_apart_from_without_facts_and_from_unknown(graph: WikidataSlice) -> None:
    assert (graph.entity("Q515").label, graph.entity("Q515").complete) == ("city", False)
    assert graph.entity("Q167646").complete and graph.facts("Q167646") == ()
    with pytest.raises(KeyError):
        graph.entity("Q999")
    with pytest.raises(KeyError):
        graph.facts("Q999")


# --------------------------------------------------------------------------- the part around some entities
def test_a_subgraph_grows_one_step_at_a_time_in_both_directions(graph: WikidataSlice) -> None:
    def ids(depth: int) -> set[str]:
        return {node.node_id for node in graph.subgraph(["Q142"], depth=depth).nodes}

    assert ids(0) == {"Q142"}
    assert ids(1) == {"Q142", "Q90"}
    assert ids(2) == {"Q142", "Q90", "Q515"}
    assert ids(3) == {"Q142", "Q90", "Q515", "Q830149"}, "Texas's Paris is a city too"
    with pytest.raises(ValueError, match="depth"):
        graph.subgraph(["Q142"], depth=-1)
    with pytest.raises(KeyError):
        graph.subgraph(["Q999"])


def test_a_subgraph_keeps_values_on_the_node_and_says_which_copy_it_came_from(graph: WikidataSlice) -> None:
    found = graph.subgraph(["Q90"])
    paris = next(node for node in found.nodes if node.node_id == "Q90")
    assert paris.properties["name"] == "Paris" and paris.properties["area"] == "105.4 square kilometre"
    assert {(edge.source_id, edge.type, edge.target_id) for edge in found.edges} == {
        ("Q90", "INSTANCE_OF", "Q515"), ("Q90", "COUNTRY", "Q142")}
    assert found.metadata["reference_graph"]["sha256"] == graph.version().sha256


# --------------------------------------------------------------------------- the copy itself
def test_the_same_entities_always_make_the_same_file(tmp_path: Path, slice_path: Path) -> None:
    rows = [slice_entity(entity) for entity in RAW]
    header = {"source": "test", "retrieved_at": "2026-12-22T00:00:00+00:00", "searches": {}}
    first, second = tmp_path / "first.gz", tmp_path / "second.gz"
    write_slice(first, header, rows, {"P31": "instance of", "Q515": "city"})
    write_slice(second, header, reversed(rows), {"Q515": "city", "P31": "instance of"})
    assert first.read_bytes() == second.read_bytes()


def test_a_file_of_another_kind_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "other.gz"
    path.write_bytes(gzip.compress(json.dumps({"id": "Q1"}).encode()))
    with pytest.raises(ValueError, match="not a Wikidata slice"):
        WikidataSlice(path)


def test_a_pinned_copy_is_refused_when_its_bytes_change(tmp_path: Path, slice_path: Path) -> None:
    digest, size = file_digest(slice_path)
    card = {"id": "wikidata_slice", "version": "1", "name": "test", "source_url": "https://example.org", "licence": "CC0",
            "files": {"slice": {"path": slice_path.name, "sha256": digest, "bytes": size}}, "fetch": "fetch it"}
    (tmp_path / REFERENCE_GRAPHS).parent.mkdir()
    (tmp_path / REFERENCE_GRAPHS).write_text(yaml.safe_dump({"reference_graphs": [card]}), encoding="utf-8")
    assert WikidataSlice.pinned(root=tmp_path).version().version == "1"
    slice_path.write_bytes(slice_path.read_bytes() + b"\n")
    with pytest.raises(FileNotFoundError, match="has sha256"):
        WikidataSlice.pinned(root=tmp_path)
    slice_path.unlink()
    with pytest.raises(FileNotFoundError, match="is missing"):
        WikidataSlice.pinned(root=tmp_path)


# --------------------------------------------------------------------------- linking against it
def batch(*names: str) -> ConstructionBatch:
    text = " | ".join(names)
    source = SourceRecord.from_text(text, source_name="memory://reference")
    entities = [
        EntityCandidate.build(
            entity_type="Place", name=name, properties={}, extractor_name="test", technique="fixture",
            evidence=[span_evidence(source, start=text.index(name), end=text.index(name) + len(name), text=name)],
        )
        for name in names
    ]
    return ConstructionBatch(source_records=[source], entities=entities)


@pytest.mark.usefixtures("offline")
def test_the_wikidata_linker_answers_from_the_copy_without_a_connection(graph: WikidataSlice) -> None:
    linker = WikidataLinker(WikidataLinkerConfig(limit=3), reference=graph)
    paris, unknown = linker.resolve(batch("Paris", "Atlantis")).entities
    (link,) = paris.properties["external_links"]
    assert (link["provider"], link["id"], link["url"]) == ("wikidata", "Q90", "http://www.wikidata.org/entity/Q90")
    assert [candidate["id"] for candidate in link["candidates"]] == ["Q90", "Q830149", "Q167646"]
    assert "external_links" not in unknown.properties


# --------------------------------------------------------------------------- the copy of the real graph
@pytest.fixture(scope="module")
def wikidata() -> WikidataSlice:
    card = load_pinned(ROOT / REFERENCE_GRAPHS, "reference_graphs", PinnedFiles)["wikidata_slice", "1"]
    if not (ROOT / card.files["slice"].path).exists():
        pytest.skip(f"{card.id} is not on disk; fetch it with `{card.fetch}`")
    return WikidataSlice.pinned(root=ROOT)


def test_the_properties_left_out_of_the_facts_describe_wikipedia_pages(wikidata: WikidataSlice) -> None:
    names = {key: wikidata.entity(key).label for key in ABOUT_WIKIPEDIA if key in wikidata._labels}
    words = ("categor", "commons", "template", "wikimedia", "wikiproject", "main topic", "wikipedia", "portal",
             "gallery", "described by source", "list", "duplicated item")
    assert names and not [f"{key} {name}" for key, name in names.items() if not any(w in name.casefold() for w in words)]


def test_every_statement_of_the_real_copy_can_be_read(wikidata: WikidataSlice) -> None:
    ids = wikidata.entity_ids()
    assert len(ids) >= 400
    facts = [fact for entity_id in ids for fact in wikidata.facts(entity_id)]
    assert facts and not [fact for fact in facts if fact.property_label == fact.property_id]
    assert wikidata.version().entities == len(ids)
