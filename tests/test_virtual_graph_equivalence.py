"""The catalog's test for virtual knowledge graphs: the same query over the virtual and the
materialised graph gives the same rows. DuckDB is not a dependency of this project, so its
cases run only where it is installed; SQLite's always run.

The rewritten SQL runs on the tables; the SPARQL runs on the graph ``map_source``
builds from the same tables. The rows hold the cases where the two can part: a NULL, an
empty string, a repeated row, a number, and text an IRI must percent-encode.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from typing import Any

import pytest

from knowledge_graphs.capabilities.graph_query import ResultSet
from knowledge_graphs.capabilities.graph_query.sparql import RdflibSparqlEngine
from knowledge_graphs.capabilities.virtual_kg.obda import (
    OBDAPredicateMapping,
    OBDAVirtualGraphMapper,
)
from knowledge_graphs.domain.graph_objects import RDFGraph, RDFTriple
from knowledge_graphs.domain.models import SourceRecord

COLUMNS = ("id", "name", "team", "age")
ROWS = [
    (1, "Ada", "R&D team", 36),
    (2, "O'Brien", "Ops/EU (24%)", 7),
    (3, None, "R&D team", None),
    (4, "", "", 41),
    (5, "Ada", None, 36),
    (6, "Ann-Li", None, 5),
]
MAPPER = OBDAVirtualGraphMapper([
    OBDAPredicateMapping(predicate_iri="urn:kg:name", table="people", subject_template="urn:person:{id}",
                         object_column="name"),
    OBDAPredicateMapping(predicate_iri="urn:kg:age", table="people", subject_template="urn:person:{id}",
                         object_column="age"),
    OBDAPredicateMapping(predicate_iri="urn:kg:team", table="people", subject_template="urn:person:{id}",
                         object_template="urn:team:{team}", object_is_iri=True),
    OBDAPredicateMapping(predicate_iri="urn:kg:badge", table="people", subject_template="urn:person:{id}",
                         object_template="urn:badge:{name}-{age}", object_is_iri=True),
    OBDAPredicateMapping(predicate_iri="urn:kg:hasMemberNamed", table="people", subject_template="urn:team:{team}",
                         object_column="name"),
])
QUERIES = {
    "a literal column with a NULL and an empty string": "SELECT ?s ?o WHERE { ?s <urn:kg:name> ?o . }",
    "a number": "SELECT ?s ?o WHERE { ?s <urn:kg:age> ?o . }",
    "an IRI built from text that needs encoding": "SELECT ?s ?o WHERE { ?s <urn:kg:team> ?o . }",
    "rows that make the same triple twice": "SELECT ?s ?o WHERE { ?s <urn:kg:hasMemberNamed> ?o . }",
    "a given subject": "SELECT ?o WHERE { <urn:person:2> <urn:kg:name> ?o . }",
    "a given IRI": "SELECT ?s WHERE { ?s <urn:kg:team> <urn:team:R%26D%20team> . }",
    "a given IRI that is not encoded": "SELECT ?s WHERE { ?s <urn:kg:team> <urn:team:R&D-team> . }",
    "a given IRI with letters outside ASCII": "SELECT ?s WHERE { ?s <urn:kg:team> <urn:team:Gr%C3%B6%C3%9Fe> . }",
    "a given IRI made of two columns": "SELECT ?s WHERE { ?s <urn:kg:badge> <urn:badge:Ann-Li-5> . }",
    "a given IRI of another kind": "SELECT ?s WHERE { ?s <urn:kg:team> <urn:badge:Ada-36> . }",
    "two columns in one IRI": "SELECT ?s ?o WHERE { ?s <urn:kg:badge> ?o . }",
    "a given literal": 'SELECT ?s WHERE { ?s <urn:kg:name> "Ada" . }',
    "a number given as text": 'SELECT ?s WHERE { ?s <urn:kg:age> "7" . }',
    "a number spelled another way": 'SELECT ?s WHERE { ?s <urn:kg:age> "007" . }',
    "an IRI given as text": 'SELECT ?s WHERE { ?s <urn:kg:team> "urn:team:R%26D%20team" . }',
}


def _connect(database: str, rows: list[tuple[Any, ...]]) -> Callable[[str], list[tuple[Any, ...]]]:
    connection: Any
    if database == "sqlite":
        connection = sqlite3.connect(":memory:")
    else:
        connection = pytest.importorskip("duckdb", reason="DuckDB is not installed").connect(":memory:")
    connection.execute("CREATE TABLE people (id INTEGER, name VARCHAR, team VARCHAR, age INTEGER)")
    connection.executemany("INSERT INTO people VALUES (?, ?, ?, ?)", rows)
    return lambda sql: connection.execute(sql).fetchall()


def _materialised(rows: list[tuple[Any, ...]]) -> RdflibSparqlEngine:
    records = [dict(zip(COLUMNS, row, strict=True)) for row in rows]
    batch = MAPPER.map_source(SourceRecord.from_rows(records, source_type="sql", source_name="people"))
    return RdflibSparqlEngine(RDFGraph(triples=[
        RDFTriple(subject=fact.subject, predicate=fact.predicate, object=str(fact.object),
                  object_type=fact.properties["rdf_object_type"])
        for fact in batch.facts
    ]))


@pytest.mark.parametrize("database", ["sqlite", "duckdb"])
@pytest.mark.parametrize("case", QUERIES)
def test_the_virtual_and_the_materialised_graph_give_the_same_rows(case, database):
    # Returned IRIs do not encode letters outside ASCII (SQL cannot), so only the given-IRI case holds one.
    rows = [*ROWS, (7, "Zoë", "Größe", 9)] if "ASCII" in case else ROWS
    (plan,) = MAPPER.rewrite_select(QUERIES[case])
    expected = _materialised(rows).execute(QUERIES[case])
    virtual = ResultSet(tuple(plan.variables), tuple(_connect(database, rows)(plan.sql)))
    assert virtual.columns == expected.columns
    assert virtual.same_rows(expected), (plan.sql, virtual.rows, expected.rows)


def test_every_query_but_the_ones_that_should_find_nothing_finds_something():
    """Two empty answers are equal, so the comparison above means little without this."""

    empty = {case for case, query in QUERIES.items() if not _materialised([*ROWS, (7, "Zoë", "Größe", 9)]).execute(query).rows}
    assert empty == {"a given IRI that is not encoded", "a given IRI of another kind", "a number spelled another way",
                     "an IRI given as text"}
