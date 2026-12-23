"""Fast tier: what is left of a graph when only its knowledge is asked for, and how that is queried.

The two languages hold the same graph, so each question is put to both and must get one answer.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from knowledge_graphs.capabilities.construction_pipeline.api import construct_kg
from knowledge_graphs.capabilities.entity_resolution.exact import ExactKeyEntityResolver
from knowledge_graphs.capabilities.graph_data_model.knowledge_view import (
    knowledge_view,
    readable_name,
)
from knowledge_graphs.capabilities.graph_data_model.property_graph import PropertyGraphBuilder
from knowledge_graphs.capabilities.graph_query.knowledge import (
    QueryableGraph,
    plain_name,
    text_literals,
)
from knowledge_graphs.capabilities.relation_extraction.relations import RelationAssembly
from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode
from knowledge_graphs.domain.models import SourceRecord

KG = "PREFIX kg: <urn:kg:schema:> "


def node(node_id: str, label: str, /, **properties: Any) -> PropertyNode:
    return PropertyNode(node_id=node_id, labels=["Entity", label], properties=properties)


def edge(source: str, kind: str, target: str, /, **properties: Any) -> PropertyEdge:
    return PropertyEdge(edge_id=f"{source}-{kind}-{target}", source_id=source, target_id=target, type=kind, properties=properties)


def music() -> PropertyGraph:
    return PropertyGraph(
        nodes=[node("r1", "Artist", Name="Queen"), node("r2", "Artist", Name="O'Neil"),
               node("a1", "Album", Title="Jazz", year=1978), node("a2", "Album", Title="The Game", year=1980),
               node("c1", "City", name="London"), node("t1", "Track", Name="Jealousy", seconds=193.5, live=False)],
        edges=[edge("a1", "has_artist", "r1"), edge("a2", "has_artist", "r1"), edge("r1", "based_in", "c1", since=1970),
               edge("t1", "has_album", "a1")],
    )


# --------------------------------------------------------------------------- the view
def test_a_built_graph_keeps_the_users_data_and_loses_the_records(tmp_path: Path) -> None:
    table = tmp_path / "people.csv"
    table.write_text("person_id,first_name,last_name,title\n1,Ada,Lovelace,Analyst\n2,Grace,Hopper,Admiral\n")
    graph = construct_kg(table).property_graph
    view = knowledge_view(graph)
    assert len(view.nodes) == 2
    ada = next(item for item in view.nodes if "Ada" in item.properties.values())
    assert set(ada.properties) == {"person_id", "first_name", "last_name", "title", "name"}
    assert readable_name(ada) == "Ada Lovelace", "a person's title is their job"


@pytest.mark.parametrize(("properties", "name"), [
    ({"NAME": "Queen", "title": "Band"}, "Queen"),
    ({"FirstName": "Ada", "LastName": "Lovelace", "Title": "Analyst"}, "Ada Lovelace"),
    ({"Title": "Jazz"}, "Jazz"),
    ({"canonical_name": "INC-7"}, "INC-7"),
    ({"canonical_name": '["90"]', "business_key": '["90"]'}, "Thing 90"),
    ({}, "x"),
])
def test_a_node_is_called_what_a_person_would_call_it(properties: dict[str, Any], name: str) -> None:
    assert readable_name(node("urn:kg:x", "Thing", **properties)) == name


def test_a_value_kept_as_a_node_becomes_a_property() -> None:
    literal = PropertyNode(node_id="v", labels=["Literal"], properties={"value": "1978"})
    fact = PropertyNode(node_id="f", labels=["Fact"], properties={})
    view = knowledge_view(PropertyGraph(nodes=[node("a", "Album", name="Jazz"), literal, fact],
                                        edges=[edge("a", "http://x.org/year", "v"), edge("f", "about", "a")]))
    assert [item.properties for item in view.nodes] == [{"year": "1978", "name": "Jazz"}] and not view.edges


def test_an_entity_read_from_text_keeps_its_name_and_loses_its_offsets() -> None:
    source = SourceRecord.from_text("Mira Voss, who directed Low Tide, married Tomas Reyes.", source_name="memory://film")
    assembly = RelationAssembly(source, extractor_name="test", technique="t", schema_version="v1")
    assembly.add_relation(source_name="Mira Voss", relation_type="spouse", target_name="Tomas Reyes",
                          evidence_text="Mira Voss, who directed Low Tide, married Tomas Reyes", confidence=0.9)
    graph = PropertyGraphBuilder().build(ExactKeyEntityResolver().resolve(assembly.batch(metadata={})), include_fact_nodes=False)
    view = knowledge_view(graph)
    assert sorted(readable_name(item) for item in view.nodes) == ["Mira Voss", "Tomas Reyes"]
    assert all(set(item.properties) == {"name"} for item in view.nodes)


def test_a_view_calls_a_node_what_the_graph_does_even_when_another_property_spells_the_name() -> None:
    company = node("urn:kg:7", "Company", canonical_name="Acme", trading_as="Acme")
    (seen,) = knowledge_view(PropertyGraph(nodes=[company], edges=[])).nodes
    assert readable_name(seen) == readable_name(company) == "Acme"


def test_a_start_and_an_end_that_are_no_offsets_are_the_users_data() -> None:
    contract = node("c", "Contract", name="C-1", start=2020, end=2024,
                    evidence_locations=[{"kind": "span", "start": 0, "end": 30}])
    (seen,) = knowledge_view(PropertyGraph(nodes=[contract], edges=[])).nodes
    assert (seen.properties["start"], seen.properties["end"]) == (2020, 2024)


# --------------------------------------------------------------------------- one graph, two languages
@pytest.mark.parametrize(("cypher", "sparql", "rows"), [
    ("MATCH (a:Album)-[:has_artist]->(r:Artist {Name: 'Queen'}) RETURN a.Title ORDER BY a.year",
     "SELECT ?t { ?a kg:has_artist ?r ; kg:Title ?t ; kg:year ?y . ?r kg:Name 'Queen' } ORDER BY ?y", [["Jazz"], ["The Game"]]),
    ("MATCH (r:Artist)-[:based_in]->(c) RETURN r, c", "SELECT ?r ?c { ?r kg:based_in ?c }", [["Queen", "London"]]),
    ("MATCH (r:Artist) WHERE r.Name = 'O\\'Neil' RETURN r", "SELECT ?r { ?r kg:Name 'O\\'Neil' }", [["O'Neil"]]),
    ("MATCH (a:Album) WHERE a.year > 1979 RETURN count(a)", "SELECT (COUNT(?a) AS ?n) { ?a kg:year ?y FILTER(?y > 1979) }", [[1]]),
    ("MATCH (t:Track) RETURN t.seconds, t.live", "SELECT ?s ?l { ?t kg:seconds ?s ; kg:live ?l }", [[193.5, False]]),
])
def test_both_languages_give_the_same_answer(cypher: str, sparql: str, rows: list[list[Any]]) -> None:
    for language, query in (("cypher", cypher), ("sparql", KG + sparql)):
        graph = QueryableGraph.of(music(), language)  # type: ignore[arg-type]
        assert [[graph.readable(value) for value in row] for row in graph.engine.execute(query).rows] == rows
        assert not graph.schema.problems(query, graph.engine.language) and not graph.unknown_values(query)
        assert graph.schema.turned(query, graph.engine.language) == query


def test_what_a_relationship_says_of_itself_can_be_asked_in_cypher() -> None:
    graph = QueryableGraph.of(music())
    assert graph.engine.execute("MATCH (r:Artist)-[b:based_in]->(c:City) RETURN b.since").rows == ((1970,),)
    assert [field.name for link in graph.schema.links for field in link.fields] == ["since"]


@pytest.mark.parametrize("graph", [
    PropertyGraph(),
    PropertyGraph(nodes=[node("a", "X", name="A", node_id="u1", **{"due date (UTC)": "d", "1st": True, "select": 1})]),
    PropertyGraph(nodes=[node("a", "Album", name="A"), node("b", "Artist", name="B")], edges=[edge("a", "ARTIST", "b")]),
    PropertyGraph(nodes=[node("a", "Order", name="A"), node("b", "Größe", name="B")],
                  edges=[edge("a", "MATCH", "b", **{"from": "x", "to": "y"}), edge("b", "match", "a", n=1)]),
    PropertyGraph(nodes=[node("a", "X", name="A", v=1), node("b", "X", name="B", v="one"), node("c", "X", name="C", v=[1, "b"]),
                         node("d", "X", name="D", big=2**70, w={"k": 1})]),
    PropertyGraph(nodes=[node("http://x.org/a b", "Team", name="A", Size=1), node("b", "TEAM", name="B", size=2)]),
], ids=["empty", "names", "link named like a type", "reserved words", "mixed values", "letter case"])
def test_any_graph_can_be_loaded_and_every_shown_name_works(graph: PropertyGraph) -> None:
    for language in ("cypher", "sparql"):
        loaded = QueryableGraph.of(graph, language)  # type: ignore[arg-type]
        for kind, fields in loaded.schema.fields.items():
            query = f"MATCH (n:`{kind}`) RETURN n" if language == "cypher" else f"{KG}SELECT ?n {{ ?n a kg:{kind} }}"
            rows = loaded.engine.execute(query).rows
            assert len(rows) == loaded.schema.counts[kind] and {loaded.readable(row[0]) for row in rows} <= {"A", "B", "C", "D"}
            for field in fields:
                held = (f"MATCH (n:`{kind}`) WHERE n.`{field.name}` IS NOT NULL RETURN n.`{field.name}`" if language == "cypher"
                        else f"{KG}SELECT ?v {{ ?n a kg:{kind} ; kg:{field.name} ?v }}")
                assert loaded.engine.execute(held).rows
        if language == "cypher":
            for link in loaded.schema.links:
                (found,) = loaded.engine.execute(f"MATCH {link.pattern('cypher', 'a', 'b')} RETURN count(*)").rows
                assert found == (link.count,)
                for field in link.fields:
                    held = f"MATCH ()-[r:`{link.name}`]->() WHERE r.`{field.name}` IS NOT NULL RETURN r.`{field.name}`"
                    assert loaded.engine.execute(held).rows[0][0] in ("x", "y", 1)


# --------------------------------------------------------------------------- what a query gets wrong
@pytest.mark.parametrize(("cypher", "sparql", "problem"), [
    ("MATCH (s:Song) RETURN s", "SELECT ?s { ?s a kg:Song }", "no type 'Song'"),
    ("MATCH (a:Album) RETURN a.titel", "SELECT ?t { ?a a kg:Album ; kg:titel ?t }", "Album has no property 'titel' (there is Title"),
    ("MATCH (a:Album)-[:made_by]->(r:Artist) RETURN r", None, "no relationship 'made_by'"),
    ("MATCH (t:Track)-[:has_artist]->(r:Artist) RETURN r",
     "SELECT ?r { ?t a kg:Track ; kg:has_artist ?r . ?r a kg:Artist }", "has_artist goes from Album to Artist, not from Track to Artist"),
    ("MATCH (t:Track)-[:has_artist]->(r) RETURN r", "SELECT ?r { ?t a kg:Track ; kg:has_artist ?r }", "Artist and Track are joined by"),
])
def test_a_name_the_graph_does_not_have_is_reported_with_the_closest(cypher: str, sparql: str | None, problem: str) -> None:
    for language, query in (("cypher", cypher), ("sparql", sparql and KG + sparql)):
        if query:
            found = "; ".join(QueryableGraph.of(music(), language).schema.problems(query, language))  # type: ignore[arg-type]
            assert problem in found or problem.replace("Artist and Track", "Track and Artist") in found


def test_only_sparql_minds_the_case_of_a_name() -> None:
    assert not QueryableGraph.of(music()).schema.problems("MATCH (a:album) RETURN a.title", "cypher")
    found = QueryableGraph.of(music(), "sparql").schema.problems(f"{KG}SELECT ?t {{ ?a a kg:Album ; kg:title ?t }}", "sparql")
    assert found == ["Album has no property 'title' (there is Title)"]


@pytest.mark.parametrize(("language", "query", "answer"), [
    ("cypher", "MATCH (r:Artist {Name: 'Queen'})-[x:has_artist]->(a:Album)<-[:has_album]-(t:Track) RETURN t.Name", "Jealousy"),
    ("cypher", "MATCH (a:Album {Title: '(x)-[:y]->'})<-[:has_artist]-(r:Artist) RETURN count(r)", 0),
    ("sparql", KG + "SELECT ?n { ?r kg:Name 'Queen' ; a kg:Artist ; kg:has_artist ?a . ?a a kg:Album ; kg:Title ?n } ORDER BY ?n", "Jazz"),
])
def test_a_link_written_backwards_is_turned_round(language: Any, query: str, answer: Any) -> None:
    graph = QueryableGraph.of(music(), language)
    assert graph.schema.problems(query, language)
    turned = graph.schema.turned(query, language)
    assert not graph.schema.problems(turned, language) and graph.engine.execute(turned).rows[0] == (answer,)


def test_a_text_must_be_stored_where_the_query_looks_for_it() -> None:
    graph = QueryableGraph.of(music())
    assert graph.unknown_values("MATCH (a:Album) WHERE a.Title = 'Queen' RETURN a") == [
        "no Album.Title is 'Queen'; it is stored as Artist.Name"]
    assert "the closest are 'Queen' (Artist.Name)" in graph.unknown_values("MATCH (r:Artist {Name: 'Queeen'}) RETURN r")[0]
    for fine in ("MATCH (a:Album) WHERE a.Title CONTAINS 'azz' RETURN a", "MATCH (a:Album) WHERE lower(a.Title) = 'jazz' RETURN a",
                 "MATCH (a:Album) WHERE a.released > '1979-01-01' RETURN a"):
        assert not graph.unknown_values(fine)
    sparql = QueryableGraph.of(music(), "sparql")
    assert sparql.unknown_values(KG + "SELECT ?a { ?a a kg:Album ; kg:Title 'Queen' }")


def test_names_and_texts_are_read_as_the_languages_write_them() -> None:
    assert [plain_name(name) for name in ("due date (UTC)", "1st", "__x__", "?")] == ["due_date_UTC", "_1st", "x", "value"]
    assert list(text_literals(r"""a = 'O\'Neil' OR b = "say \"hi\"" """)) == ["O'Neil", 'say "hi"']
