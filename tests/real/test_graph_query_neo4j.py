"""Neo4j answers the query contract like the engines that run in process, and refuses the same escapes.

The cases come from ``tests/capabilities/test_graph_query_contract.py``. Everything written
here has the contract's id prefix, and only that is removed: the database may hold other graphs.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from knowledge_graphs.capabilities.graph_query import (
    QueryInvalid,
    QueryLimits,
    QueryRefused,
    QueryTimeout,
)
from knowledge_graphs.capabilities.graph_query.cypher import Neo4jCypherEngine
from knowledge_graphs.capabilities.graph_storage.ingestion import (
    Neo4jIngestionAdapter,
    Neo4jIngestionConfig,
)
from tests.capabilities.test_graph_query_contract import (
    AWKWARD,
    CYPHER_ESCAPES,
    CYPHER_NAMES_THAT_LOOK_LIKE_WRITES,
    NODES,
    PREFIX,
    QUESTIONS,
    check_a_missing_parameter_is_an_error,
    check_a_parameter_is_never_syntax,
    check_awkward_values,
    check_nodes_edges_and_paths,
    check_same_answers,
    property_graph,
)

MINE = "MATCH (n:KGNode) WHERE n.id STARTS WITH $prefix "


@pytest.fixture
def store(services) -> Iterator[Neo4jIngestionAdapter]:
    adapter = Neo4jIngestionAdapter(Neo4jIngestionConfig(
        uri=services.neo4j_uri, user=services.neo4j_user, password=services.neo4j_password,
        database=services.neo4j_database))

    def remove_mine() -> None:
        with adapter.connection.session() as session:
            session.run(MINE + "DETACH DELETE n", prefix=PREFIX).consume()

    remove_mine()
    try:
        yield adapter
    finally:
        remove_mine()
        adapter.close()


@pytest.fixture
def engine(store) -> Neo4jCypherEngine:
    store.write_property_graph(property_graph())
    return Neo4jCypherEngine(store.connection)


def _mine(engine: Neo4jCypherEngine) -> int:
    return engine.execute(MINE + "RETURN count(n)", {"prefix": PREFIX}).rows[0][0]


def test_neo4j_gives_the_contract_answers(engine) -> None:
    for question in QUESTIONS:
        check_same_answers(engine, question)
    check_nodes_edges_and_paths(engine)
    check_a_parameter_is_never_syntax(engine)
    check_a_missing_parameter_is_an_error(engine)
    for query in CYPHER_NAMES_THAT_LOOK_LIKE_WRITES:
        engine.execute(query)


def test_neo4j_gives_back_exactly_the_graph_it_was_given(store) -> None:
    store.write_property_graph(AWKWARD)
    check_awkward_values(Neo4jCypherEngine(store.connection))


def test_no_escape_reaches_neo4j(engine) -> None:
    for query in CYPHER_ESCAPES:
        with pytest.raises(QueryRefused):
            engine.execute(query)
    assert _mine(engine) == len(NODES)


@pytest.mark.parametrize("query", [
    "MATCH (n:KGNode) WHERE n.id STARTS WITH 'urn:kg-query-contract:' DETACH DELETE n",
    "LOAD CSV FROM 'http://127.0.0.1:1/x' AS line RETURN line",
    "MATCH (n:KGNode) CALL db.labels() YIELD label RETURN label",
    "CALL dbms.listConfig() YIELD name RETURN name",
    "SHOW DATABASES",
])
def test_the_servers_own_plan_stops_what_the_word_check_would_miss(engine, monkeypatch, query) -> None:
    """The second barrier holds alone."""

    monkeypatch.setattr("knowledge_graphs.capabilities.graph_query.cypher.refuse_unless_read_only", lambda text: None)
    with pytest.raises((QueryRefused, QueryInvalid)):
        engine.execute(query)
    assert _mine(engine) == len(NODES)


def test_neo4j_plans_limits_time_and_mistakes(engine) -> None:
    assert engine.explain("MATCH (a:KGNode), (b:KGNode) RETURN a.id, b.id").cartesian
    connected = engine.explain("MATCH (a:KGNode)-[]->(b:KGNode) RETURN a.id, b.id")
    assert connected.text and not connected.cartesian

    short = Neo4jCypherEngine(engine.connection, limits=QueryLimits(max_rows=2, timeout_seconds=0.2))
    cut = short.execute(MINE + "RETURN n.id", {"prefix": PREFIX})
    assert (len(cut.rows), cut.truncated) == (2, True)
    with pytest.raises(QueryTimeout):
        short.execute("UNWIND range(1, 1000000) AS a UNWIND range(1, 1000000) AS b RETURN sum(a * b)")
    with pytest.raises(QueryInvalid):
        engine.execute("MATCH (n:KGNode RETURN n")
    check_same_answers(engine, QUESTIONS[0])
