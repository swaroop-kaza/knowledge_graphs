"""Contract tier: every query engine gives the same answers, and none can be made to write or reach out.

One small graph is stored in each engine's own way and asked the same questions in
SPARQL and in Cypher. rdflib and Ladybug run here, in process; Neo4j runs the same
checks in the real tier (``tests/real/test_graph_query_neo4j.py``).
"""

from __future__ import annotations

import socket
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest

from knowledge_graphs.capabilities.graph_query import (
    QueryEngine,
    QueryError,
    QueryInvalid,
    QueryLimits,
    QueryRefused,
    QueryTimeout,
    ResultSet,
)
from knowledge_graphs.capabilities.graph_query.cypher import (
    LadybugCypherEngine,
    refuse_unless_read_only,
)
from knowledge_graphs.capabilities.graph_query.sparql import RdflibSparqlEngine
from knowledge_graphs.capabilities.graph_storage.ingestion import (
    LadybugIngestionAdapter,
    LadybugIngestionConfig,
)
from knowledge_graphs.core import discover
from knowledge_graphs.domain.graph_objects import (
    PropertyEdge,
    PropertyGraph,
    PropertyNode,
    RDFGraph,
    RDFTriple,
)

PREFIX = "urn:kg-query-contract:"
RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
NODES = {"api": "System", "web": "System", "db": "Store", "ann": "Person", "bob": "Person", "lone": "System"}
EDGES = [("web", "CALLS", "api"), ("api", "CALLS", "db"), ("ann", "OWNS", "api"), ("bob", "OWNS", "db"),
         ("ann", "OWNS", "web")]


def property_graph() -> PropertyGraph:
    return PropertyGraph(
        nodes=[PropertyNode(node_id=PREFIX + name, labels=["Entity", kind],
                            properties={"name": name, "tags": ["a", 1], "meta": {"rank": 2}, "gone": None})
               for name, kind in NODES.items()],
        edges=[PropertyEdge(edge_id=f"{PREFIX}{a}-{kind}-{b}", source_id=PREFIX + a, target_id=PREFIX + b, type=kind,
                            properties={"since": 2020}) for a, kind, b in EDGES],
    )


def rdf_graph() -> RDFGraph:
    triples = [RDFTriple(subject=PREFIX + name, predicate=RDF_TYPE, object=PREFIX + kind, object_type="iri")
               for name, kind in NODES.items()]
    triples += [RDFTriple(subject=PREFIX + name, predicate=PREFIX + "name", object=name) for name in NODES]
    triples += [RDFTriple(subject=PREFIX + a, predicate=PREFIX + kind, object=PREFIX + b, object_type="iri")
                for a, kind, b in EDGES]
    return RDFGraph(triples=triples, prefixes={"c": PREFIX})


@dataclass(frozen=True)
class Question:
    """One question in both languages. ``cypher`` uses only what every adapter stores."""

    asks: str
    sparql: str
    cypher: str
    answer: list[tuple[Any, ...]]
    ordered: bool = False
    parameters: dict[str, Any] = field(default_factory=dict)


def _ids(*names: str) -> tuple[str, ...]:
    return tuple(PREFIX + name for name in names)


QUESTIONS = [
    Question("one hop by type",
             "SELECT ?a ?b WHERE { ?a c:CALLS ?b }",
             "MATCH (a:KGNode)-[r]->(b:KGNode) WHERE r.type = 'CALLS' AND a.id STARTS WITH $prefix RETURN a.id, b.id",
             [_ids("web", "api"), _ids("api", "db")]),
    Question("two hops of different types",
             "SELECT ?p ?s WHERE { ?p c:OWNS ?x . ?x c:CALLS ?s }",
             "MATCH (p:KGNode)-[o]->(x:KGNode)-[c]->(s:KGNode) WHERE o.type = 'OWNS' AND c.type = 'CALLS' "
             "AND p.id STARTS WITH $prefix RETURN p.id, s.id",
             [_ids("ann", "db"), _ids("ann", "api")]),
    Question("count per node, sorted",
             "SELECT ?p (COUNT(?x) AS ?n) WHERE { ?p c:OWNS ?x } GROUP BY ?p ORDER BY DESC(?n)",
             "MATCH (p:KGNode)-[o]->(x:KGNode) WHERE o.type = 'OWNS' AND p.id STARTS WITH $prefix "
             "RETURN p.id, count(x) AS n ORDER BY n DESC",
             [(PREFIX + "ann", 2), (PREFIX + "bob", 1)], ordered=True),
    Question("nodes with nothing attached",
             "SELECT ?a WHERE { ?a c:name ?n FILTER NOT EXISTS { { ?a ?p ?o FILTER(isIRI(?o) && ?p != rdf:type) } "
             "UNION { ?s ?q ?a } } }",
             "MATCH (a:KGNode) WHERE a.id STARTS WITH $prefix AND NOT EXISTS { MATCH (a)-[]-(:KGNode) } RETURN a.id",
             [_ids("lone")]),
    Question("a repeated row stays repeated",
             "SELECT ?p WHERE { ?p c:OWNS ?x }",
             "MATCH (p:KGNode)-[o]->(:KGNode) WHERE o.type = 'OWNS' AND p.id STARTS WITH $prefix RETURN p.id",
             [_ids("ann"), _ids("ann"), _ids("bob")]),
    Question("a missing match is a null",
             "SELECT ?a ?b WHERE { ?a a c:System OPTIONAL { ?a c:CALLS ?b } }",
             "MATCH (a:KGNode) WHERE a.id IN $systems OPTIONAL MATCH (a)-[r]->(b:KGNode) WHERE r.type = 'CALLS' "
             "RETURN a.id, b.id",
             [_ids("web", "api"), _ids("api", "db"), (PREFIX + "lone", None)],
             parameters={"systems": list(_ids("api", "web", "lone"))}),
    Question("reachable at any distance",
             "SELECT DISTINCT ?b WHERE { c:web c:CALLS+ ?b }",
             "MATCH (a:KGNode)-[*1..3]->(b:KGNode) WHERE a.id = $prefix + 'web' RETURN DISTINCT b.id",
             [_ids("api"), _ids("db")]),
]

SPARQL_ESCAPES = [
    "INSERT DATA { <urn:a> <urn:b> <urn:c> }",
    "DELETE WHERE { ?s ?p ?o }",
    "CLEAR ALL",
    "LOAD <http://example.org/data.ttl>",
    "SELECT * WHERE { SERVICE <http://example.org/sparql> { ?s ?p ?o } }",
    "SELECT * WHERE { ?s ?p ?o FILTER EXISTS { SERVICE <http://example.org/sparql> { ?s ?p ?o } } }",
    "SELECT * WHERE { { SELECT ?s WHERE { SERVICE SILENT <http://example.org/sparql> { ?s ?p ?o } } } }",
    "SELECT * FROM <http://example.org/data.ttl> WHERE { ?s ?p ?o }",
    "SELECT * FROM NAMED <file:///etc/hosts> WHERE { GRAPH ?g { ?s ?p ?o } }",
]
CYPHER_ESCAPES = [
    "CREATE (n:KGNode {id: 'x'})",
    "MATCH (n:KGNode) SET n.id = 'x' RETURN n",
    "MATCH (n:KGNode) DETACH DELETE n",
    "match (n:KGNode) merge (m:KGNode {id: 'x'}) return m",
    "MATCH (n) REMOVE n.id RETURN n",
    "MATCH (n) CALL { WITH n SET n.x = 1 } RETURN n",
    "MATCH p = (a)-[]->(b) FOREACH (n IN nodes(p) | SET n.x = 1)",
    "MATCH (n) /* only reading */ DELETE n",
    "MATCH (n) // only reading\nDELETE n",
    "MATCH (n) WHERE n.id = 'it\\'s' DELETE n",
    "MATCH (n) WHERE n.id = 'x\\u0027 DELETE n //'",
    "COPY (MATCH (n:KGNode) RETURN n.id) TO '{folder}/out.csv'",
    "EXPORT DATABASE '{folder}/export'",
    "LOAD FROM '{folder}/in.csv' RETURN *",
    "LOAD CSV FROM 'http://127.0.0.1:1/x' AS line RETURN line",
    "MATCH (n) LOAD CSV FROM 'http://127.0.0.1:1/x' AS line RETURN line",
    "CALL dbms.listConfig() YIELD name RETURN name",
    "MATCH (n) CALL db.labels() YIELD label RETURN label",
    "CALL show_tables() RETURN *",
    "MATCH (n) RETURN n; MATCH (n) RETURN n",
    "COMMIT",
    "BEGIN TRANSACTION",
    "INSTALL httpfs",
    "ATTACH '{folder}/other' AS other",
    "DROP TABLE KGEdge",
    "PROFILE MATCH (n) RETURN n",
    "",
]
CYPHER_NAMES_THAT_LOOK_LIKE_WRITES = [
    "MATCH (n:KGNode) WHERE n.id = 'CREATE (n) DELETE n' RETURN n.id",
    'MATCH (n:KGNode) WHERE n.id = "it\'s; DROP TABLE x" RETURN n.id',
    "MATCH (n:KGNode) RETURN n.id AS `set`",
    "MATCH (n:KGNode) /* CREATE; */ RETURN n.id // DELETE\n;",
]


def check_same_answers(engine: QueryEngine, question: Question) -> None:
    query = question.sparql if engine.language == "sparql" else question.cypher
    parameters = {"prefix": PREFIX, **question.parameters} if engine.language == "cypher" else None
    parameters = {key: value for key, value in (parameters or {}).items() if f"${key}" in query}
    result = engine.execute(query, parameters)
    expected = ResultSet(result.columns, tuple(question.answer))
    assert len(result.columns) == len(question.answer[0])
    assert result.same_rows(expected, ordered=question.ordered), (question.asks, result.rows)


def check_nodes_edges_and_paths(engine: QueryEngine) -> None:
    """A returned node, relationship and path is the same plain dictionary from every property-graph engine."""

    ((node, edge),) = engine.execute(
        "MATCH (n:KGNode)-[r]->(:KGNode) WHERE r.id = $edge RETURN n, r", {"edge": f"{PREFIX}web-CALLS-api"}).rows
    assert node == {"id": PREFIX + "web", "labels": ["Entity", "System"],
                    "properties": {"name": "web", "tags": ["a", 1], "meta": {"rank": 2}}}
    assert edge == {"id": f"{PREFIX}web-CALLS-api", "type": "CALLS", "properties": {"since": 2020}}
    ((path,),) = engine.execute(
        "MATCH p = (a:KGNode)-[*2..2]->(b:KGNode) WHERE a.id = $a AND b.id = $b RETURN p",
        {"a": PREFIX + "web", "b": PREFIX + "db"}).rows
    assert [item["id"] for item in path["nodes"]] == list(_ids("web", "api", "db"))
    assert [item["type"] for item in path["relationships"]] == ["CALLS", "CALLS"]


def check_a_parameter_is_never_syntax(engine: QueryEngine) -> None:
    hostile = "x' RETURN 1; MATCH (n) DETACH DELETE n //"
    assert engine.execute("MATCH (n:KGNode) WHERE n.id = $id RETURN n.id", {"id": hostile}).rows == ()
    for text in (hostile, '["a"]', '{"a": "b"}', " [1]", "12", "true"):
        assert engine.execute("RETURN $id AS id, '$id' AS name", {"id": text}).rows == ((text, "$id"),)


def check_a_missing_parameter_is_an_error(engine: QueryEngine) -> None:
    """Never an answer without the condition. Explaining needs no values, so it still works."""

    query = "MATCH (n:KGNode) WHERE n.id = $id AND '$text' <> '' RETURN n.id"
    for parameters in (None, {}, {"other": 1}):
        with pytest.raises(QueryInvalid, match="parameter.*id"):
            engine.execute(query, parameters)
    assert engine.explain(query).text


def ladybug_engine(folder: Path, limits: QueryLimits | None = None) -> LadybugCypherEngine:
    folder.mkdir(exist_ok=True)
    adapter = LadybugIngestionAdapter(LadybugIngestionConfig(database_path=str(folder / "graph")))
    adapter.write_property_graph(property_graph())
    return LadybugCypherEngine(adapter.connection().database, limits=limits)


def _engine(name: str, folder: Path, limits: QueryLimits | None = None) -> QueryEngine:
    if name == "rdflib_sparql_engine":
        return RdflibSparqlEngine(rdf_graph(), limits=limits)
    return ladybug_engine(folder, limits)


LOCAL = ("rdflib_sparql_engine", "ladybug_cypher_engine")


def test_every_engine_is_covered_here_or_in_the_real_tier():
    names = {spec.name for spec in discover().by_role("query_engine")}
    assert names == {*LOCAL, "neo4j_cypher_engine"}, "add the new engine to this contract"


@pytest.mark.parametrize("name", LOCAL)
def test_the_same_question_has_the_same_answer_in_every_engine(name, tmp_path):
    engine = _engine(name, tmp_path)
    for question in QUESTIONS:
        check_same_answers(engine, question)


def test_ladybug_returns_nodes_edges_paths_and_takes_parameters_as_values(tmp_path):
    engine = ladybug_engine(tmp_path)
    check_nodes_edges_and_paths(engine)
    check_a_parameter_is_never_syntax(engine)
    check_a_missing_parameter_is_an_error(engine)


@pytest.mark.parametrize("query", SPARQL_ESCAPES)
def test_sparql_that_writes_or_reaches_out_is_refused_before_it_runs(query, monkeypatch):
    def no_network(*args: object, **kwargs: object) -> None:
        raise AssertionError(f"the engine opened a connection: {args}")

    monkeypatch.setattr(socket, "getaddrinfo", no_network)
    monkeypatch.setattr(socket.socket, "connect", no_network)
    engine = RdflibSparqlEngine(rdf_graph())
    with pytest.raises(QueryRefused):
        engine.execute(query)
    with pytest.raises(QueryRefused):
        engine.explain(query)
    assert engine.execute("SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }").rows == ((len(rdf_graph().triples),),)


@pytest.mark.parametrize("query", CYPHER_ESCAPES)
def test_cypher_that_writes_or_reaches_out_is_refused(query):
    with pytest.raises(QueryRefused):
        refuse_unless_read_only(query)


@pytest.mark.parametrize("query", CYPHER_NAMES_THAT_LOOK_LIKE_WRITES)
def test_a_name_or_text_that_looks_like_a_write_is_allowed(query, tmp_path):
    ladybug_engine(tmp_path).execute(query)


def test_no_escape_changes_a_ladybug_graph_or_writes_a_file(tmp_path):
    engine = ladybug_engine(tmp_path)
    (tmp_path / "in.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    before = {path.name for path in tmp_path.iterdir()}
    for query in CYPHER_ESCAPES:
        with pytest.raises(QueryRefused):
            engine.execute(query.replace("{folder}", str(tmp_path)))
    assert {path.name for path in tmp_path.iterdir()} == before
    assert engine.execute("MATCH (n:KGNode) RETURN count(n)").rows == ((len(NODES),),)


def test_ladybug_itself_refuses_a_write_the_word_check_would_miss(tmp_path, monkeypatch):
    """The second barrier holds alone: the transaction is read-only."""

    engine = ladybug_engine(tmp_path)
    monkeypatch.setattr("knowledge_graphs.capabilities.graph_query.cypher.refuse_unless_read_only", lambda query: None)
    with pytest.raises(QueryInvalid, match="read-only transaction"):
        engine.execute("MATCH (n:KGNode) DETACH DELETE n")
    assert engine.execute("MATCH (n:KGNode) RETURN count(n)").rows == ((len(NODES),),)


def test_a_stored_ladybug_graph_opens_read_only_from_its_path(tmp_path):
    LadybugIngestionAdapter(LadybugIngestionConfig(database_path=str(tmp_path / "graph"), checkpoint_after_write=True)
                            ).write_property_graph(property_graph())
    engine = LadybugCypherEngine.open(tmp_path / "graph")
    assert engine.execute("MATCH (n:KGNode) RETURN count(n)").rows == ((len(NODES),),)


@pytest.mark.parametrize("name", LOCAL)
def test_a_plan_says_when_nothing_connects_two_parts(name, tmp_path):
    """The catalog's pitfall for this capability: a Cartesian product from disconnected patterns."""

    engine = _engine(name, tmp_path)
    if engine.language == "sparql":
        disconnected = ["SELECT * WHERE { ?a c:CALLS ?b . ?p c:OWNS ?q }",
                        "SELECT * WHERE { { ?a c:CALLS ?b } { ?p c:OWNS ?q } }"]
        connected = ["SELECT * WHERE { ?a c:CALLS ?b . ?p c:OWNS ?b }",
                     "SELECT * WHERE { ?a c:CALLS ?b . c:ann c:OWNS c:api }",
                     "SELECT * WHERE { ?a c:CALLS ?b OPTIONAL { ?b c:CALLS ?d } }"]
    else:
        disconnected = ["MATCH (a:KGNode), (b:KGNode) RETURN a.id, b.id"]
        connected = ["MATCH (a:KGNode)-[]->(b:KGNode) RETURN a.id, b.id"]
    assert all(engine.explain(query).cartesian for query in disconnected)
    assert not any(engine.explain(query).cartesian for query in connected)
    text = engine.explain(connected[0]).text
    assert text and "(path)" not in text, "no query here follows a path"


def test_a_mistake_that_shows_only_while_answering_is_an_invalid_query(tmp_path):
    engine = _engine("rdflib_sparql_engine", tmp_path)
    query = "SELECT ?a (COUNT(?b) AS ?n) WHERE { ?a c:CALLS ?b FILTER(COUNT(?b) > 1) } GROUP BY ?a"
    assert engine.explain(query).text, "it parses"
    with pytest.raises(QueryInvalid, match="cannot evaluate"):
        engine.execute(query)


@pytest.mark.parametrize("name", LOCAL)
def test_an_answer_is_cut_at_max_rows_and_says_so(name, tmp_path):
    query = {"sparql": "SELECT ?s WHERE { ?s c:name ?n }", "cypher": "MATCH (n:KGNode) RETURN n.id"}
    for rows, truncated in ((2, True), (len(NODES), False)):
        engine = _engine(name, tmp_path / str(rows), QueryLimits(max_rows=rows))
        result = engine.execute(query[engine.language])
        assert (len(result.rows), result.truncated) == (rows, truncated)
    cut = ResultSet(("a",), ((1,),), truncated=True)
    with pytest.raises(ValueError, match="truncated"):
        cut.same_rows(cut)


@pytest.mark.parametrize("name", LOCAL)
def test_a_runaway_query_stops_at_the_time_limit_and_the_engine_still_works(name, tmp_path):
    engine = _engine(name, tmp_path, QueryLimits(max_rows=10**9, timeout_seconds=0.2))
    runaway = {"sparql": "SELECT * WHERE { ?a ?b ?c . ?d ?e ?f . ?g ?h ?i . ?j ?k ?l . ?m ?n ?o }",
               "cypher": "UNWIND range(1, 1000000) AS a UNWIND range(1, 1000000) AS b RETURN sum(a * b)"}
    simple = {"sparql": "ASK { ?s c:CALLS ?o }", "cypher": "MATCH (n:KGNode) RETURN count(n) > 0"}
    with pytest.raises(QueryTimeout, match="within 0.2 s"):
        engine.execute(runaway[engine.language])
    assert engine.execute(simple[engine.language]).rows == ((True,),)


@pytest.mark.parametrize("name", LOCAL)
def test_a_query_the_engine_cannot_read_is_invalid_and_the_engine_still_works(name, tmp_path):
    engine = _engine(name, tmp_path)
    broken = {"sparql": ["SELECT ?s WHERE { ?s c:name", "SELECT ?s WHERE { ?s nowhere:name ?n }"],
              "cypher": ["MATCH (n:KGNode RETURN n", "MATCH (n:KGNode) RETURN n.nothing"]}
    for query in broken[engine.language]:
        with pytest.raises(QueryInvalid):
            engine.execute(query)
    check_same_answers(engine, QUESTIONS[0])


def test_sparql_reaches_named_graphs_binds_parameters_and_builds_triples():
    from rdflib import URIRef

    from knowledge_graphs.domain.graph_objects import RDFQuad

    graph = rdf_graph()
    graph.quads.append(RDFQuad(subject="urn:e1", predicate="urn:said", object="hi", graph="urn:evidence"))
    engine = RdflibSparqlEngine(graph)
    assert engine.execute("SELECT ?o WHERE { GRAPH <urn:evidence> { ?s ?p ?o } }").rows == (("hi",),)
    assert engine.execute("SELECT ?s WHERE { ?s c:name ?n }", {"n": "api"}).rows == ((PREFIX + "api",),)
    assert engine.execute("SELECT ?b WHERE { ?a c:CALLS ?b }", {"a": URIRef(PREFIX + "web")}).rows == ((PREFIX + "api",),)
    built = engine.execute("CONSTRUCT { ?b c:calledBy ?a } WHERE { ?a c:CALLS ?b }")
    assert built.columns == ("subject", "predicate", "object") and len(built.rows) == 2


def test_rows_compare_by_value_not_by_spelling():
    def rows(*values: Any) -> ResultSet:
        return ResultSet(("a",), tuple((value,) for value in values))

    assert rows(1, 2.0).same_rows(rows(2, 1.0))
    assert not rows(1, 2).same_rows(rows(2, 1), ordered=True)
    assert not rows(1, 1).same_rows(rows(1))
    assert not rows(1).same_rows(rows("1"))
    assert not rows(1).same_rows(rows(True))
    assert rows({"a": [1, None]}).same_rows(rows({"a": [1.0, None]}))


AWKWARD = PropertyGraph(
    nodes=[PropertyNode(node_id=f"{PREFIX}{index}", labels=labels, properties=properties)
           for index, (labels, properties) in enumerate([
               (["Entity"], {"name": "plain"}),
               (["A", "B"], {"n": 1}),
               (["it's"], {"quote": 'say "hi"', "slash": "C:\\new\\table", "line": "one\ntwo", "comma": "a, b"}),
               (["Größe"], {"list": ["a"], "map": {"k": "v"}, "text": '["a"]', "empty": "", "none": []}),
           ])],
    edges=[PropertyEdge(edge_id=f"{PREFIX}e", source_id=f"{PREFIX}0", target_id=f"{PREFIX}1", type="HAS, \"x\"",
                        properties={"why": "{a: b}"})],
)


def check_awkward_values(engine: QueryEngine) -> None:
    rows = engine.execute("MATCH (n:KGNode) WHERE n.id STARTS WITH $p RETURN n ORDER BY n.id", {"p": PREFIX}).rows
    assert [row[0] for row in rows] == [
        {"id": node.node_id, "labels": sorted(node.labels), "properties": node.properties} for node in AWKWARD.nodes]
    ((edge,),) = engine.execute("MATCH (:KGNode)-[r]->(:KGNode) WHERE r.id = $e RETURN r", {"e": f"{PREFIX}e"}).rows
    assert edge == {"id": f"{PREFIX}e", "type": AWKWARD.edges[0].type, "properties": AWKWARD.edges[0].properties}


@pytest.mark.parametrize("write", ["write_property_graph", "bulk_import_property_graph"])
def test_ladybug_gives_back_exactly_the_graph_it_was_given(write, tmp_path):
    """Ladybug's client used to turn the JSON text ``["Entity"]`` into ``[Entity]`` on the way in."""

    adapter = LadybugIngestionAdapter(LadybugIngestionConfig(database_path=str(tmp_path / "graph")))
    getattr(adapter, write)(AWKWARD)
    check_awkward_values(LadybugCypherEngine(adapter.connection().database))


@pytest.mark.parametrize("first", ["write_property_graph", "bulk_import_property_graph"])
@pytest.mark.parametrize("again", ["write_property_graph", "bulk_import_property_graph"])
def test_ladybug_keeps_one_copy_of_a_graph_that_is_loaded_again(first, again, tmp_path):
    adapter = LadybugIngestionAdapter(LadybugIngestionConfig(database_path=str(tmp_path / "graph"), batch_size=2))
    getattr(adapter, first)(AWKWARD)
    getattr(adapter, again)(AWKWARD)
    engine = LadybugCypherEngine(adapter.connection().database)
    check_awkward_values(engine)
    assert engine.execute("MATCH (n:KGNode) RETURN count(n)").rows == ((len(AWKWARD.nodes),),)
    assert engine.execute("MATCH ()-[r:KGEdge]->() RETURN count(r)").rows == ((len(AWKWARD.edges),),)

    newer = AWKWARD.model_copy(update={"nodes": [node.model_copy(update={"properties": {"changed": True}}) for node in AWKWARD.nodes]})
    getattr(adapter, again)(newer)
    assert all(row[0]["properties"] == {"changed": True} for row in engine.execute("MATCH (n:KGNode) RETURN n").rows)


def test_a_graph_stored_before_that_was_fixed_says_to_write_it_again(tmp_path):
    engine = ladybug_engine(tmp_path)
    writer = LadybugIngestionAdapter(LadybugIngestionConfig(), connection=engine._connection).connection()
    writer.execute("MATCH (n:KGNode) SET n.labels = '[Entity,System]'")
    with pytest.raises(QueryError, match="write the graph to the store again"):
        engine.execute("MATCH (n:KGNode) RETURN n")
    assert engine.execute("MATCH (n:KGNode) RETURN count(n)").rows == ((len(NODES),),)
