"""SPARQL over an RDF graph in memory, evaluated by rdflib."""

from __future__ import annotations

import time
from collections.abc import Iterator, Mapping
from itertools import islice
from typing import Any

from pyparsing import ParseException
from rdflib import BNode, Dataset, Graph, Literal
from rdflib.plugins.sparql import prepareQuery, prepareUpdate
from rdflib.plugins.sparql.parserutils import CompValue
from rdflib.plugins.sparql.sparql import Query
from rdflib.term import Identifier, URIRef, Variable

from knowledge_graphs.capabilities.graph_query.port import (
    QueryInvalid,
    QueryLanguage,
    QueryLimits,
    QueryPlan,
    QueryRefused,
    QueryTimeout,
    ResultSet,
    plain_scalar,
)
from knowledge_graphs.common.union_find import find, union
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.graph_objects import RDFGraph


@variant(
    "graph_query",
    "sparql",
    name="rdflib_sparql_engine",
    role="query_engine",
    kind="deterministic",
    backend="adapter",
    sources=[
        "s6af055a4601",  # A survey of RDF stores & SPARQL engines for querying knowledge graphs (2021)
        "sc0625373861",  # IndeGx: indexing RDF knowledge graphs with SPARQL-based test suits (2023)
    ],
)
class RdflibSparqlEngine:
    """SELECT, ASK, CONSTRUCT and DESCRIBE over an :class:`RDFGraph`.

    The default graph holds its triples and ``GRAPH <iri> { … }`` reaches its named
    graphs. An update, ``SERVICE`` (a call to another server) and ``FROM`` (a document
    to load) are refused before anything runs. rdflib cannot be interrupted, so the
    time limit is checked as each row arrives: it stops a runaway join, but not one
    long sort or aggregate.
    """

    name = "rdflib_sparql_engine"
    language: QueryLanguage = "sparql"

    def __init__(self, graph: RDFGraph | Graph, *, limits: QueryLimits | None = None) -> None:
        self.limits = limits or QueryLimits()
        if isinstance(graph, RDFGraph):
            graph = graph.to_rdflib_dataset() if graph.quads else graph.to_rdflib_graph()
        self._graph: Graph | Dataset = graph

    def execute(self, query: str, parameters: Mapping[str, Any] | None = None) -> ResultSet:
        """``parameters`` bind variables: an rdflib ``URIRef`` is an IRI, any other value a literal."""

        prepared = self._prepare(query)
        bindings = {name: value if isinstance(value, Identifier) else Literal(value)
                    for name, value in (parameters or {}).items()}
        deadline = time.monotonic() + self.limits.timeout_seconds
        result = self._graph.query(prepared, initBindings=bindings)
        if result.type == "ASK":
            return ResultSet(("ask",), ((bool(result.askAnswer),),))
        columns = (tuple(str(variable) for variable in result.vars or ()) if result.type == "SELECT"
                   else ("subject", "predicate", "object"))
        rows = list(islice(_until(deadline, iter(result), self.limits), self.limits.max_rows + 1))
        return ResultSet(
            columns,
            tuple(tuple(_plain(term) for term in row) for row in rows[: self.limits.max_rows]),
            truncated=len(rows) > self.limits.max_rows,
        )

    def explain(self, query: str) -> QueryPlan:
        """The SPARQL algebra, one operator per line."""

        algebra = self._prepare(query).algebra
        lines: list[str] = []
        _describe(algebra, 0, lines)
        return QueryPlan("\n".join(lines), any(_is_cartesian(node) for node in _nodes(algebra)))

    def _prepare(self, query: str) -> Query:
        namespaces = {prefix: str(iri) for prefix, iri in self._graph.namespaces()}
        try:
            prepared = prepareQuery(query, initNs=namespaces)
        except ParseException as exc:
            if _is_update(query, namespaces):
                raise QueryRefused("this is a SPARQL update; the engine only reads") from exc
            raise QueryInvalid(f"not valid SPARQL: {exc}") from exc
        except Exception as exc:  # rdflib reports an unknown prefix as a bare Exception
            raise QueryInvalid(f"not valid SPARQL: {exc}") from exc
        if prepared.algebra.get("datasetClause"):
            raise QueryRefused("FROM asks the engine to load a document; use GRAPH <iri> { … } for a named graph")
        if any(node.name == "ServiceGraphPattern" for node in _nodes(prepared.algebra)):
            raise QueryRefused("SERVICE sends part of the query to another server; ask only this graph")
        return prepared


def triple_patterns(query: str, namespaces: Mapping[str, str]) -> list[tuple[str, str, str]]:
    """Every triple a query looks for: an IRI as its text, a variable as ``?name``, a value in quotes.

    A triple whose predicate is a path of several is left out.
    """

    try:
        algebra = prepareQuery(query, initNs=dict(namespaces)).algebra
    except Exception as exc:  # rdflib reports an unknown prefix as a bare Exception
        raise QueryInvalid(f"not valid SPARQL: {exc}") from exc
    triples = [triple for node in _nodes(algebra) if "triples" in node for triple in node.triples]
    return [(_term(subject), _term(predicate), _term(value)) for subject, predicate, value in dict.fromkeys(triples)
            if isinstance(predicate, URIRef | Variable)]


def _term(term: Any) -> str:
    return str(term) if isinstance(term, URIRef) else str(term.n3())


def _is_update(query: str, namespaces: Mapping[str, str]) -> bool:
    try:
        prepareUpdate(query, initNs=namespaces)
    except Exception:  # noqa: BLE001 (any failure only means it is not an update either)
        return False
    return True


def _until(deadline: float, rows: Iterator[Any], limits: QueryLimits) -> Iterator[Any]:
    while True:
        try:
            row = next(rows)
        except StopIteration:
            return
        except Exception as exc:  # rdflib finds some mistakes, such as COUNT in a FILTER, only now, as a bare Exception
            raise QueryInvalid(f"rdflib cannot evaluate this query: {exc}") from exc
        if time.monotonic() > deadline:
            raise QueryTimeout(f"no complete answer within {limits.timeout_seconds:g} s")
        yield row


def _plain(term: Any) -> Any:
    if isinstance(term, BNode):
        return f"_:{term}"
    if isinstance(term, Literal):
        value = term.toPython()
        return str(term) if isinstance(value, Literal) else plain_scalar(value)
    return None if term is None else str(term)


def _nodes(value: Any) -> Iterator[CompValue]:
    """Every operator of an algebra, at any depth."""

    if isinstance(value, CompValue):
        yield value
        for key, item in value.items():
            if key != "_vars":
                yield from _nodes(item)
    elif isinstance(value, list | tuple):
        for item in value:
            yield from _nodes(item)


def _is_cartesian(node: CompValue) -> bool:
    """Whether the operator joins two parts that share no variable or blank node."""

    if node.name == "BGP":
        parent: dict[str, str] = {}
        for triple in node.triples:
            shared = [term.n3() for term in triple if isinstance(term, Variable | BNode)]
            for term in shared:
                union(parent, parent.setdefault(shared[0], shared[0]), parent.setdefault(term, term))
        return len({find(parent, term) for term in parent}) > 1
    if node.name in ("Join", "LeftJoin"):
        left, right = node.p1.get("_vars") or set(), node.p2.get("_vars") or set()
        return bool(left and right and not left & right)
    return False


def _describe(node: Any, depth: int, lines: list[str]) -> None:
    if isinstance(node, CompValue):
        lines.append("  " * depth + node.name)
        for triple in node.triples if "triples" in node else ():
            lines.append("  " * (depth + 1) + " ".join(term.n3() if hasattr(term, "n3") else "(path)" for term in triple))
        for key, item in node.items():
            if key not in ("_vars", "triples", "PV"):
                _describe(item, depth + 1, lines)
    elif isinstance(node, list | tuple):
        for item in node:
            _describe(item, depth, lines)


__all__ = ["RdflibSparqlEngine", "triple_patterns"]
