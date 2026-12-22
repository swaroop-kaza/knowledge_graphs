"""Read-only Cypher over the stores the graph_storage adapters write: Neo4j and Ladybug.

Both adapters store every node under the label ``KGNode`` with its ``id``, and
every relationship with its ``id`` and ``type`` as properties. A query that uses
only those, such as ``MATCH (a:KGNode)-[r]->(b:KGNode) WHERE r.type = $type RETURN
a.id, b.id``, gives the same rows on both. Neo4j also has a label per entity type,
a relationship type per edge type and one property per value; Ladybug keeps labels
and properties as JSON text, so a query cannot filter on them there. A returned
node or relationship is decoded, and is the same dictionary from both.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import Any

from knowledge_graphs.capabilities.graph_query.port import (
    QueryError,
    QueryInvalid,
    QueryLanguage,
    QueryLimits,
    QueryPlan,
    QueryRefused,
    QueryTimeout,
    ResultSet,
    plain_scalar,
)
from knowledge_graphs.capabilities.graph_storage.ingestion import decode_neo4j_properties
from knowledge_graphs.core.errors import AdapterNotConfigured
from knowledge_graphs.core.registry import variant
from knowledge_graphs.runtime.ladybug import exact_text_parameters, parameter_names
from knowledge_graphs.runtime.neo4j import Neo4jConnection

_TOKEN = re.compile(
    r"""(?P<skip>\s+|//[^\n]*|/\*.*?\*/)
      | (?P<text>'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*")
      | (?P<quoted>`(?:``|[^`])*`)
      | (?P<number>\d+\.(?!\.)\d*|\d+)
      | (?P<word>[^\W\d]\w*)
      | (?P<other>.)""",
    re.VERBOSE | re.DOTALL,
)
_STARTS = frozenset({"MATCH", "OPTIONAL", "WITH", "UNWIND", "RETURN", "CALL"})
_WRITES = frozenset({"CREATE", "MERGE", "INSERT", "SET", "DELETE", "DETACH", "REMOVE", "FOREACH", "DROP", "ALTER"})
_OUTSIDE = frozenset({"LOAD", "COPY", "EXPORT", "IMPORT", "INSTALL", "ATTACH", "USE"})
_NAME_MARKS = frozenset({".", ":", "|", "&", "!", "$"})  # what stands before a property, label, type or parameter


def refuse_unless_read_only(query: str) -> None:
    """Raise :class:`QueryRefused` unless ``query`` is one statement that only reads this graph.

    The stores' read-only modes are not enough by themselves. Ladybug's still writes
    files (``COPY … TO``, ``EXPORT DATABASE``) and Neo4j's still fetches addresses
    (``LOAD CSV``) and lists server settings (``CALL dbms.listConfig()``). Neo4j may read
    ``\\uXXXX`` as a character before it parses, so the query is checked in both forms.
    """

    for text in {query, re.sub(r"\\u+([0-9a-fA-F]{4})", lambda match: chr(int(match[1], 16)), query)}:
        _check(list(_tokens(text)))


def _tokens(query: str) -> Iterator[tuple[str, str]]:
    for match in _TOKEN.finditer(query):
        if match.lastgroup and match.lastgroup != "skip":
            yield match.lastgroup, match.group()


def _check(tokens: list[tuple[str, str]]) -> None:
    while tokens and tokens[-1] == ("other", ";"):
        tokens = tokens[:-1]
    if not tokens or tokens[0][0] != "word" or tokens[0][1].upper() not in _STARTS:
        raise QueryRefused(f"a read-only query starts with one of {', '.join(sorted(_STARTS))}")
    before = ""
    for index, (kind, text) in enumerate(tokens):
        if (kind, text) == ("other", ";"):
            raise QueryRefused("send one statement at a time")
        word = text.upper() if kind == "word" and before not in _NAME_MARKS else ""
        before = text
        if word in _WRITES:
            raise QueryRefused(f"{word} changes the graph; the engine only reads{_NAME_HINT}")
        if word in _OUTSIDE:
            raise QueryRefused(f"{word} reaches outside the graph; the engine only reads it{_NAME_HINT}")
        if word == "CALL" and (index + 1 == len(tokens) or tokens[index + 1][1] not in ("{", "(")):
            raise QueryRefused("CALL runs a procedure, which may do anything; only CALL { subquery } is allowed")


_NAME_HINT = " (if this is a name, put it in backticks)"


def _result_set(columns: list[str], rows: list[Any], limits: QueryLimits, plain: Callable[[Any], Any]) -> ResultSet:
    return ResultSet(
        tuple(columns),
        tuple(tuple(plain(value) for value in row) for row in rows[: limits.max_rows]),
        truncated=len(rows) > limits.max_rows,
    )


def _node(identifier: Any, labels: Any, properties: Mapping[str, Any], plain: Callable[[Any], Any]) -> dict[str, Any]:
    return {"id": identifier, "labels": sorted(labels), "properties": _without_nulls(properties, plain)}


def _relationship(identifier: Any, kind: Any, properties: Mapping[str, Any],
                  plain: Callable[[Any], Any]) -> dict[str, Any]:
    return {"id": identifier, "type": kind, "properties": _without_nulls(properties, plain)}


def _without_nulls(properties: Mapping[str, Any], plain: Callable[[Any], Any]) -> dict[str, Any]:
    """Neo4j never stores a null property, so an engine that does leaves it out too."""

    return {str(key): plain(value) for key, value in properties.items() if value is not None}


@variant(
    "graph_query",
    "cypher_gql",
    name="neo4j_cypher_engine",
    role="query_engine",
    kind="deterministic",
    backend="adapter",
    requires=("neo4j",),
    sources=[
        "s4856535bd14",  # Enhancing knowledge graph interactions: A comprehensive Text-to-Cypher pipeline with LLMs (2026)
        "s0ba71e19953",  # S2CTrans: Building a bridge from SPARQL to Cypher (2023)
    ],
)
class Neo4jCypherEngine:
    """Cypher on a Neo4j server.

    Three barriers keep it read-only: the query's own words, the server's plan (which
    must be read-only and hold no ``LOAD CSV`` or procedure call) and a read session.
    """

    name = "neo4j_cypher_engine"
    language: QueryLanguage = "cypher"

    def __init__(self, connection: Neo4jConnection, *, limits: QueryLimits | None = None) -> None:
        self.connection = connection
        self.limits = limits or QueryLimits()

    def execute(self, query: str, parameters: Mapping[str, Any] | None = None) -> ResultSet:
        from neo4j import unit_of_work

        self._plan(query, parameters)

        @unit_of_work(timeout=self.limits.timeout_seconds)
        def read(tx: Any) -> tuple[list[str], list[Any]]:
            result = tx.run(query, dict(parameters or {}))
            return list(result.keys()), [record.values() for record in result.fetch(self.limits.max_rows + 1)]

        with self.connection.session(read_only=True) as session:
            columns, rows = self._ask(lambda: session.execute_read(read))
        return _result_set(columns, rows, self.limits, _neo4j_plain)

    def explain(self, query: str) -> QueryPlan:
        operators = self._plan(query, None)
        return QueryPlan("\n".join("  " * depth + name for depth, name in operators),
                         any(name == "CartesianProduct" for _, name in operators))

    def _plan(self, query: str, parameters: Mapping[str, Any] | None) -> list[tuple[int, str]]:
        refuse_unless_read_only(query)
        with self.connection.session(read_only=True) as session:
            summary = self._ask(lambda: session.run(f"EXPLAIN {query}", dict(parameters or {})).consume())
        operators = list(_operators(summary.plan or {}))
        outside = {name for _, name in operators} & {"LoadCSV", "ProcedureCall"}
        if summary.query_type != "r" or outside:
            raise QueryRefused(f"the server's plan for this query is not a read of the graph "
                               f"(type {summary.query_type!r}{', ' + ', '.join(sorted(outside)) if outside else ''})")
        return operators

    def _ask(self, call: Callable[[], Any]) -> Any:
        from neo4j.exceptions import ClientError

        try:
            return call()
        except ClientError as exc:
            if "TransactionTimedOut" in (exc.code or ""):
                raise QueryTimeout(f"no answer within {self.limits.timeout_seconds:g} s") from exc
            if (exc.code or "").startswith("Neo.ClientError.Statement."):
                raise QueryInvalid(f"Neo4j: {exc.message}") from exc
            raise


def _operators(plan: Mapping[str, Any], depth: int = 0) -> Iterator[tuple[int, str]]:
    if plan:
        yield depth, str(plan.get("operatorType", "")).split("@")[0]
        for child in plan.get("children") or ():
            yield from _operators(child, depth + 1)


def _neo4j_plain(value: Any) -> Any:
    from neo4j.graph import Node, Relationship
    from neo4j.graph import Path as GraphPath

    if isinstance(value, Node):
        properties = decode_neo4j_properties(value)
        return _node(properties.pop("id", value.element_id), properties.pop("labels", value.labels), properties, _neo4j_plain)
    if isinstance(value, Relationship):
        properties = decode_neo4j_properties(value)
        for endpoint in ("source_id", "target_id"):
            properties.pop(endpoint, None)
        return _relationship(properties.pop("id", value.element_id), properties.pop("type", value.type), properties, _neo4j_plain)
    if isinstance(value, GraphPath):
        return {"nodes": [_neo4j_plain(node) for node in value.nodes],
                "relationships": [_neo4j_plain(edge) for edge in value.relationships]}
    if isinstance(value, Mapping):
        return {str(key): _neo4j_plain(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_neo4j_plain(item) for item in value]
    return value.iso_format() if hasattr(value, "iso_format") else plain_scalar(value)


@variant(
    "graph_query",
    "cypher_gql",
    name="ladybug_cypher_engine",
    role="query_engine",
    kind="deterministic",
    backend="adapter",
    requires=("ladybug",),
    sources=[
        "s7809f0a92e0",  # kuzudb/kuzu
        "s4856535bd14",  # Enhancing knowledge graph interactions: A comprehensive Text-to-Cypher pipeline with LLMs (2026)
    ],
)
class LadybugCypherEngine:
    """Cypher on an embedded Ladybug database, in this process.

    ``database`` is an open ``ladybug.Database``, such as
    ``LadybugIngestionAdapter(...).connection().database``; :meth:`open` opens a stored
    one that nobody can write to. Every query runs in a read-only transaction.
    """

    name = "ladybug_cypher_engine"
    language: QueryLanguage = "cypher"

    def __init__(self, database: Any, *, limits: QueryLimits | None = None) -> None:
        import ladybug

        self.limits = limits or QueryLimits()
        self._connection = ladybug.Connection(database)
        self._connection.set_query_timeout(max(1, round(self.limits.timeout_seconds * 1000)))

    @classmethod
    def open(cls, path: str | Path, *, limits: QueryLimits | None = None) -> LadybugCypherEngine:
        try:
            import ladybug
        except ImportError as exc:
            raise AdapterNotConfigured(
                "the ladybug package is not installed. Fix: `pip install -e .` (then `kg-doctor`)"
            ) from exc
        return cls(ladybug.Database(str(path), read_only=True), limits=limits)

    def execute(self, query: str, parameters: Mapping[str, Any] | None = None) -> ResultSet:
        # Ladybug answers a query whose parameter is missing as if the condition were not there.
        if missing := parameter_names(query) - set(parameters or {}):
            raise QueryInvalid(f"Ladybug: expected parameter(s): {', '.join(sorted(missing))}")
        columns, rows = self._read(query, parameters)
        return _result_set(columns, rows, self.limits, _ladybug_plain)

    def explain(self, query: str) -> QueryPlan:
        refuse_unless_read_only(query)
        _, rows = self._read(query, None, prefix="EXPLAIN ")
        text = str(rows[0][0])
        return QueryPlan(text, "CROSS_PRODUCT" in text)

    def _read(self, query: str, parameters: Mapping[str, Any] | None, *, prefix: str = "") -> tuple[list[str], list[Any]]:
        refuse_unless_read_only(query)
        text, values = exact_text_parameters(query, parameters or {})
        self._connection.execute("BEGIN TRANSACTION READ ONLY")
        try:
            result = self._connection.execute(prefix + text, values)
            rows: list[Any] = []
            while len(rows) <= self.limits.max_rows and result.has_next():
                rows.append(result.get_next())
            return result.get_column_names(), rows
        except RuntimeError as exc:
            if "Interrupted" in str(exc):
                raise QueryTimeout(f"no answer within {self.limits.timeout_seconds:g} s") from exc
            raise QueryInvalid(f"Ladybug: {exc}") from exc
        finally:
            self._end_transaction()

    def _end_transaction(self) -> None:
        try:
            self._connection.execute("ROLLBACK")
        except RuntimeError as exc:
            if "No active transaction" not in str(exc):  # a failed query has ended it already
                raise


def _ladybug_plain(value: Any) -> Any:
    if isinstance(value, Mapping):
        if "_NODES" in value and "_RELS" in value:
            return {"nodes": [_ladybug_plain(node) for node in value["_NODES"]],
                    "relationships": [_ladybug_plain(edge) for edge in value["_RELS"]]}
        if "_LABEL" in value:
            return _ladybug_element(value)
        return {str(key): _ladybug_plain(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_ladybug_plain(item) for item in value]
    return plain_scalar(value)


def _stored_json(text: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise QueryError(f"the stored value {text!r} is not JSON. The ladybug_ingestion_adapter wrote such values "
                         "before December 2026; write the graph to the store again") from exc


def _ladybug_element(value: Mapping[str, Any]) -> dict[str, Any]:
    """A node or relationship: the adapter's JSON columns decoded, or any other table's columns as they are."""

    columns = {key: item for key, item in value.items() if key not in ("_ID", "_LABEL", "_SRC", "_DST")}
    identifier, stored = columns.pop("id", None), columns.pop("properties", None)
    properties = _stored_json(stored) if isinstance(stored, str) else {}
    if "_SRC" in value:
        kind = columns.pop("type", None) or value["_LABEL"]
        return _relationship(identifier, kind, {**columns, **properties}, _ladybug_plain)
    labels = columns.pop("labels", None)
    return _node(identifier, _stored_json(labels) if labels else [value["_LABEL"]], {**columns, **properties}, _ladybug_plain)


__all__ = ["LadybugCypherEngine", "Neo4jCypherEngine", "refuse_unless_read_only"]
