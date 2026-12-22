"""A database with several tables becomes one graph: a class per table and an edge per foreign key."""

from __future__ import annotations

import sqlite3
from collections import Counter
from pathlib import Path

import pytest

from knowledge_graphs.capabilities.construction_pipeline.api import construct_kg, load_sources
from knowledge_graphs.capabilities.structured_mapping.source_catalog import (
    SourceCatalog,
    TableDeclaration,
)
from knowledge_graphs.domain.graph_objects import PropertyGraph

SHOP = """
create table Artist(ArtistId integer primary key, Name text);
create table Genre(GenreId integer primary key, Name text);
create table Album(AlbumId integer primary key, Title text, ArtistId integer references Artist(ArtistId));
create table Track(TrackId integer primary key, Name text, AlbumId integer references Album(AlbumId),
                   GenreId integer references Genre(GenreId), Seconds integer);
create table Playlist(PlaylistId integer primary key, Name text);
create table PlaylistTrack(PlaylistId integer references Playlist(PlaylistId),
                           TrackId integer references Track(TrackId), primary key (PlaylistId, TrackId));
create table Employee(EmployeeId integer primary key, Name text, ReportsTo integer references Employee(EmployeeId));
create table Customer(CustomerId integer primary key, Name text, SupportRepId integer references Employee(EmployeeId));
insert into Artist values (1,'Ada'),(2,'Bo');
insert into Genre values (1,'Rock'),(2,'Jazz');
insert into Album values (1,'One',1),(2,'Two',1),(3,'Three',2);
insert into Track values (1,'First',1,1,200),(2,'Second',1,2,210),(3,'Third',3,2,190);
insert into Playlist values (1,'Morning'),(2,'Evening');
insert into PlaylistTrack values (1,1),(1,2),(2,2);
insert into Employee values (1,'Eve',null),(2,'Finn',1);
insert into Customer values (1,'Gus',2);
"""


@pytest.fixture
def database(tmp_path: Path) -> Path:
    path = tmp_path / "Shop_v1.sqlite"
    connection = sqlite3.connect(path)
    connection.executescript(SHOP)
    connection.close()
    return path


def entities(graph: PropertyGraph) -> Counter[str]:
    return Counter(node.labels[1] for node in graph.nodes if node.labels[0] == "Entity")


def links(graph: PropertyGraph) -> set[tuple[str, str, str]]:
    names = {node.node_id: node.properties.get("Name") or node.properties["Title"]
             for node in graph.nodes if node.labels[0] == "Entity"}
    return {(names[edge.source_id], edge.type, names[edge.target_id]) for edge in graph.edges}


def test_each_table_is_a_class_and_each_foreign_key_an_edge(database: Path) -> None:
    graph = construct_kg(database, source_type="sql").property_graph
    assert entities(graph) == {"Artist": 2, "Genre": 2, "Album": 3, "Track": 3, "Playlist": 2, "Employee": 2, "Customer": 1}
    found = links(graph)
    assert {(a, b) for a, kind, b in found if kind == "has_artist"} == {("One", "Ada"), ("Two", "Ada"), ("Three", "Bo")}
    assert {(a, b) for a, kind, b in found if kind == "has_genre"} == {("First", "Rock"), ("Second", "Jazz"), ("Third", "Jazz")}


def test_a_table_that_only_joins_two_others_is_an_edge(database: Path) -> None:
    graph = construct_kg(database, source_type="sql").property_graph
    pairs = {frozenset((a, b)) for a, kind, b in links(graph) if kind == "playlisttrack"}
    assert pairs == {frozenset(pair) for pair in (("Morning", "First"), ("Morning", "Second"), ("Evening", "Second"))}


def test_a_key_named_for_its_meaning_keeps_that_meaning(database: Path) -> None:
    found = links(construct_kg(database, source_type="sql").property_graph)
    assert ("Finn", "reports_to", "Eve") in found
    assert ("Gus", "support_rep", "Finn") in found


def test_ids_do_not_depend_on_where_the_database_file_lies(database: Path, tmp_path: Path) -> None:
    elsewhere = tmp_path / "moved" / database.name
    elsewhere.parent.mkdir()
    elsewhere.write_bytes(database.read_bytes())
    first, second = (construct_kg(path, source_type="sql").property_graph for path in (database, elsewhere))
    assert {node.node_id for node in first.nodes if node.labels[0] == "Entity"} == {
        node.node_id for node in second.nodes if node.labels[0] == "Entity"}


def test_a_declaration_written_by_hand_wins_over_the_database(database: Path) -> None:
    catalog = SourceCatalog().declare(TableDeclaration(table_name="Artist", record_type="Musician", primary_key=["ArtistId"]))
    combined = catalog.with_database_tables(load_sources(database, source_type="sql"))
    artist = combined.declaration_for(f"sqlite:///{database}#Artist")
    assert artist is not None and artist.record_type == "Musician"
    assert "Artist" in catalog.declarations and len(catalog.declarations) == 1, "the caller's catalog is not changed"
