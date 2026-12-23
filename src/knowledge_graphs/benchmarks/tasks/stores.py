"""``store_requests``: the same graph and the same requests, sent to each graph store (S1).

Every answer is compared with one worked out here from the graph itself, so a store
is never fast by being wrong: a wrong, refused or late answer counts as a failure and
is timed at the limit. Loading comes first in each size; the requests then read what
the last load wrote.
"""

from __future__ import annotations

import math
import random
import tempfile
import time
from collections import Counter, defaultdict, deque
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol

from knowledge_graphs.benchmarks.spec import BenchmarkSpec, TechniqueEntry
from knowledge_graphs.benchmarks.tasks.base import Answer, Group, Scored, Split, TechniqueCheck
from knowledge_graphs.capabilities.evaluation_metrics.operational_metrics import LATENCY_MEASURE
from knowledge_graphs.capabilities.graph_query.cypher import LadybugCypherEngine, Neo4jCypherEngine
from knowledge_graphs.capabilities.graph_query.knowledge import SCHEMA, QueryableGraph
from knowledge_graphs.capabilities.graph_query.port import QueryEngine, QueryLanguage, QueryLimits
from knowledge_graphs.capabilities.graph_storage.exporters import NetworkXExporter
from knowledge_graphs.capabilities.graph_storage.ingestion import (
    LadybugIngestionAdapter,
    LadybugIngestionConfig,
    Neo4jIngestionAdapter,
    Neo4jIngestionConfig,
)
from knowledge_graphs.capabilities.graph_storage.synthetic_graph import synthetic_property_graph
from knowledge_graphs.domain.graph_objects import PropertyGraph
from knowledge_graphs.runtime.services import ServiceSettings

WRITES = ("load", "load_again")
READS = ("look_up", "two_steps", "shortest_path", "most_linked")
LIMITS = QueryLimits(max_rows=10_000, timeout_seconds=30)
MOST_HOPS = 6
GRAPH_SEED = 20261222


@dataclass(frozen=True)
class Request:
    item_id: str
    kind: str
    edges: int
    arguments: Mapping[str, str] = field(default_factory=dict)
    expected: Any = None


class Store(Protocol):
    """One store: write a graph into it, empty it, and answer a request the way it does best."""

    def write(self, graph: PropertyGraph) -> None:
        """Add the graph to what is stored; writing it twice must leave one copy."""

    def clear(self) -> None:
        """Empty the store."""

    def ask(self, request: Request) -> Any:
        """The answer, in the form of ``Request.expected``."""

    def close(self) -> None:
        """Let go of files and connections."""


@lru_cache(maxsize=2)
def benchmark_graph(edges: int) -> PropertyGraph:
    return synthetic_property_graph(node_count=max(2, edges // 3), edge_factor=3, seed=GRAPH_SEED)


def requests_for(edges: int, count: int, loads: int, split: Split) -> dict[str, list[Request]]:
    """The requests of one graph size by kind, with their right answers. The two splits ask about other nodes."""

    graph = benchmark_graph(edges)
    draw = random.Random(f"{GRAPH_SEED}:{split}:{edges}")  # noqa: S311 (a reproducible sample, never a secret)
    nodes = {node.node_id: node.properties for node in graph.nodes}
    out: dict[str, set[str]] = defaultdict(set)
    linked: Counter[str] = Counter()
    for edge in graph.edges:
        out[edge.source_id].add(edge.target_id)
        linked[edge.target_id] += 1
    whole = [len(graph.nodes), len(graph.edges)]
    made: dict[str, list[Request]] = {kind: [Request(f"{kind}-{n}", kind, edges, expected=whole) for n in range(loads)]
                                      for kind in WRITES}
    for kind in READS:
        made[kind] = []
        while len(made[kind]) < count:
            start = draw.choice(graph.nodes).node_id
            arguments, expected = {"source_id": start}, None
            if kind == "look_up":
                expected = nodes[start]["partition"]
            elif kind == "two_steps":
                expected = sorted({last for middle in out[start] for last in out[middle]})
            elif kind == "shortest_path":
                near = [node for node, steps in _steps_from(out, start).items() if steps >= 2]
                if not near:
                    continue
                arguments["target_id"] = draw.choice(sorted(near))
                expected = _steps_from(out, start)[arguments["target_id"]]
            else:
                arguments = {}
                expected = [[node, times] for node, times in sorted(linked.items(), key=lambda pair: (-pair[1], pair[0]))[:10]]
            made[kind].append(Request(f"{kind}-{len(made[kind])}", kind, edges, arguments, expected))
    return made


def _steps_from(out: Mapping[str, set[str]], start: str) -> dict[str, int]:
    steps, queue = {start: 0}, deque([start])
    while queue:
        node = queue.popleft()
        if steps[node] < MOST_HOPS:
            for after in out.get(node, ()):
                if after not in steps:
                    steps[after] = steps[node] + 1
                    queue.append(after)
    return steps


class _Asked:
    """A store read through a query engine, one query per kind of request."""

    engine: QueryEngine
    queries: Mapping[str, str]

    def ask(self, request: Request) -> Any:
        rows = self.engine.execute(self.queries[request.kind], self.parameters(request)).rows
        if request.kind in WRITES:
            return [rows[0][0], self.engine.execute(self.queries["edges"]).rows[0][0]]
        if request.kind == "two_steps":
            return sorted(str(row[0]).rsplit(":", 1)[-1] for row in rows)
        if request.kind == "most_linked":
            return [[str(node).rsplit(":", 1)[-1], times] for node, times in rows]
        value = rows[0][0]
        return value["properties"]["partition"] if isinstance(value, Mapping) else value

    def parameters(self, request: Request) -> dict[str, Any]:
        return dict(request.arguments)


def _cypher(node: str, edge: str, key: str, partition: str, path: str) -> dict[str, str]:
    counted = f"MATCH (n:{node}) RETURN count(n)"
    return {
        "load": counted, "load_again": counted,
        "edges": f"MATCH (:{node})-[r{edge}]->(:{node}) RETURN count(r)",
        "look_up": f"MATCH (n:{node} {{{key}: $source_id}}) RETURN {partition}",
        "two_steps": f"MATCH (a:{node} {{{key}: $source_id}})-[{edge}]->(:{node})-[{edge}]->(c:{node}) RETURN DISTINCT c.{key}",
        "shortest_path": path,
        "most_linked": f"MATCH (:{node})-[r{edge}]->(b:{node}) RETURN b.{key} AS id, count(r) AS times "
                       "ORDER BY times DESC, id LIMIT 10",
    }


class Neo4jStore(_Asked):
    """The server, written by its adapter. It must start empty, because :meth:`clear` empties it."""

    queries = _cypher("KGNode", "", "id", "n", "MATCH (a:KGNode {id: $source_id}), (b:KGNode {id: $target_id}) "
                      f"MATCH p = shortestPath((a)-[*..{MOST_HOPS}]->(b)) RETURN length(p)")

    def __init__(self) -> None:
        service = ServiceSettings.from_environment()
        self.adapter = Neo4jIngestionAdapter(Neo4jIngestionConfig(
            uri=service.neo4j_uri, user=service.neo4j_user, password=service.neo4j_password,
            database=service.neo4j_database))
        self.engine = Neo4jCypherEngine(self.adapter.connection, limits=LIMITS)

    def write(self, graph: PropertyGraph) -> None:
        self.adapter.write_property_graph(graph)

    def clear(self) -> None:
        with self.adapter.connection.session() as session:
            session.run("MATCH (n) CALL (n) { DETACH DELETE n } IN TRANSACTIONS OF 5000 ROWS").consume()

    def close(self) -> None:
        self.adapter.close()


class LadybugStore(_Asked):
    """An embedded database on disk, written by its adapter: row by row, or with ``bulk`` from files."""

    queries = _cypher("KGNode", ":KGEdge", "id", "n",
                      f"MATCH (a:KGNode {{id: $source_id}})-[e:KGEdge* SHORTEST 1..{MOST_HOPS}]->(b:KGNode {{id: $target_id}}) "
                      "RETURN length(e)")

    def __init__(self, *, bulk: bool = False) -> None:
        self.bulk = bulk
        self._open()

    def _open(self) -> None:
        self.folder = tempfile.TemporaryDirectory(prefix="kg_benchmark_ladybug_")
        self.adapter = LadybugIngestionAdapter(LadybugIngestionConfig(database_path=str(Path(self.folder.name) / "graph")))
        self.engine = LadybugCypherEngine(self.adapter.connection().database, limits=LIMITS)

    def write(self, graph: PropertyGraph) -> None:
        if self.bulk:
            self.adapter.bulk_import_property_graph(graph, Path(self.folder.name) / "files")
        else:
            self.adapter.write_property_graph(graph)

    def clear(self) -> None:
        self.close()
        self._open()

    def close(self) -> None:
        database = self.adapter.connection().database
        del self.engine
        self.adapter.connection().close()
        database.close()
        self.folder.cleanup()


class ViewStore(_Asked):
    """The graph as :class:`QueryableGraph` holds it in memory, under its own names: what ``kg-mcp`` serves."""

    def __init__(self, language: QueryLanguage) -> None:
        self.language: QueryLanguage = language
        if language == "cypher":
            self.queries = _cypher(
                "SyntheticNode", ":SYNTHETIC_LINK", "_node_id", "n.partition",
                f"MATCH (a:SyntheticNode {{_node_id: $source_id}})-[e:SYNTHETIC_LINK* SHORTEST 1..{MOST_HOPS}]->"
                "(b:SyntheticNode {_node_id: $target_id}) RETURN length(e)")
        else:
            node, link = f"<{SCHEMA}SyntheticNode>", f"<{SCHEMA}SYNTHETIC_LINK>"
            counted = f"SELECT (COUNT(?n) AS ?c) WHERE {{ ?n a {node} }}"
            self.queries = {
                "load": counted, "load_again": counted,
                "edges": f"SELECT (COUNT(*) AS ?c) WHERE {{ ?a {link} ?b }}",
                "look_up": f"SELECT ?p WHERE {{ ?source_id <{SCHEMA}partition> ?p }}",
                "two_steps": f"SELECT DISTINCT ?c WHERE {{ ?source_id {link} ?b . ?b {link} ?c }}",
                "most_linked": f"SELECT ?b (COUNT(?a) AS ?times) WHERE {{ ?a {link} ?b }} "
                               "GROUP BY ?b ORDER BY DESC(?times) ?b LIMIT 10",
            }

    def parameters(self, request: Request) -> dict[str, Any]:
        if self.language == "cypher":
            return dict(request.arguments)
        from rdflib import URIRef

        return {name: URIRef(f"urn:kg:node:{value}") for name, value in request.arguments.items()}

    def write(self, graph: PropertyGraph) -> None:
        self.engine = QueryableGraph.of(graph, self.language, limits=LIMITS).engine

    def clear(self) -> None:
        self.__dict__.pop("engine", None)

    def close(self) -> None:
        self.clear()


class NetworkXStore:
    """Dictionaries in this process: what a store has to be better than to be worth running."""

    def __init__(self) -> None:
        self.clear()

    def write(self, graph: PropertyGraph) -> None:
        import networkx

        self.graph = networkx.node_link_graph(NetworkXExporter().export_property_graph(graph), edges="links")

    def clear(self) -> None:
        import networkx

        self.graph = networkx.MultiDiGraph()

    def ask(self, request: Request) -> Any:
        import networkx

        start = request.arguments.get("source_id", "")
        if request.kind in WRITES:
            return [self.graph.number_of_nodes(), self.graph.number_of_edges()]
        if request.kind == "look_up":
            return self.graph.nodes[start]["partition"]
        if request.kind == "two_steps":
            return sorted({last for middle in self.graph.successors(start) for last in self.graph.successors(middle)})
        if request.kind == "shortest_path":
            return networkx.shortest_path_length(self.graph, start, request.arguments["target_id"])
        degrees = sorted(((node, times) for node, times in self.graph.in_degree() if times), key=lambda pair: (-pair[1], pair[0]))
        return [list(pair) for pair in degrees[:10]]

    def close(self) -> None:
        self.clear()


STORES: dict[str, Callable[..., Store]] = {
    "networkx_exporter": NetworkXStore,
    "rdflib_sparql_engine": lambda: ViewStore("sparql"),
    "ladybug_cypher_engine": lambda: ViewStore("cypher"),
    "ladybug_ingestion_adapter": LadybugStore,
    "neo4j_ingestion_adapter": Neo4jStore,
}
"""How each registered store or engine is written to and asked."""


class StoreRequests:
    name = "store_requests"
    measure = LATENCY_MEASURE
    shown = ("median_ms", "p95_ms", "failed")
    cost_label = "s in all"

    def problems(self, spec: BenchmarkSpec, root: Path) -> list[str]:
        wanted = {"edges", "requests", "loads"}
        missing = wanted - set(spec.settings or {})
        return [f"settings: {', '.join(sorted(missing))} missing"] if missing else []

    def check(self, entry: TechniqueEntry) -> TechniqueCheck:
        if entry.registered not in STORES:
            return TechniqueCheck(entry.name, problems=[f"no store called {entry.registered}; there are: {', '.join(STORES)}"])
        if entry.registered != "neo4j_ingestion_adapter":
            return TechniqueCheck(entry.name)
        store = Neo4jStore()
        try:
            with store.adapter.connection.session(read_only=True) as session:
                held = session.run("MATCH (n) RETURN count(n) AS held").single()["held"]
                version = session.run("CALL dbms.components() YIELD name, versions RETURN name, versions[0] AS v").single()
        except Exception as exc:  # noqa: BLE001 - whatever the driver raises, the server is not usable
            return TechniqueCheck(entry.name, problems=[f"Neo4j: {type(exc).__name__}. Fix: {_EMPTY_NEO4J}"])
        finally:
            store.close()
        if held:
            return TechniqueCheck(entry.name, problems=[
                f"this Neo4j holds {held:,} nodes, and the benchmark empties the one it uses. Fix: {_EMPTY_NEO4J}"])
        return TechniqueCheck(entry.name, {version["name"]: version["v"]})

    def groups(self, spec: BenchmarkSpec, split: Split, root: Path) -> list[Group]:
        settings, found = spec.settings or {}, []
        for edges in settings["edges"]:
            made = requests_for(edges, settings["requests"][split], settings["loads"][split], split)
            found += [Group(f"{kind}_{edges // 1000}k", items, f"synthetic graph, {edges:,} edges, seed {GRAPH_SEED}")
                      for kind, items in made.items()]
        return found

    @contextmanager
    def _opened(self, entry: TechniqueEntry) -> Iterator[Answer]:
        store = STORES[entry.registered](**entry.config)
        try:
            yield lambda group: _send(store, group.items)
        finally:
            if entry.registered == "neo4j_ingestion_adapter":
                store.clear()
            store.close()

    def open(self, entry: TechniqueEntry, spec: BenchmarkSpec) -> AbstractContextManager[Answer]:
        return self._opened(entry)

    def cost(self, group: Group, seconds: float) -> float:
        return seconds

    def item_record(self, item: Request) -> dict[str, Any]:
        return {"item_id": item.item_id}


_EMPTY_NEO4J = ("start an empty one with `docker run --rm -d --name kg-benchmark-neo4j -p 7688:7687 "
                "-e NEO4J_AUTH=neo4j/knowledge-graphs neo4j:5.26-community`, then set NEO4J_URI=bolt://localhost:7688")


def _send(store: Store, requests: Sequence[Request]) -> list[Scored]:
    if requests[0].kind in READS:
        for request in requests[:3]:  # the first of a kind also pays for compiling the query
            _timed(store, request)
    return [_timed(store, request) for request in requests]


def _timed(store: Store, request: Request) -> Scored:
    limit = 1000 * LIMITS.timeout_seconds
    try:
        if request.kind in WRITES:
            graph = benchmark_graph(request.edges)
            if request.kind == "load":
                store.clear()
            started = time.perf_counter()
            store.write(graph)
            ms = 1000 * (time.perf_counter() - started)
            answer = store.ask(request)
        else:
            started = time.perf_counter()
            answer = store.ask(request)
            ms = 1000 * (time.perf_counter() - started)
        error = None if answer == request.expected else f"wrong answer: {str(answer)[:120]} instead of {str(request.expected)[:120]}"
    except Exception as exc:  # noqa: BLE001 - whatever a store raises is its failure on this request
        error = f"{type(exc).__name__}: {exc}"[:300]
        ms = limit
    if error:
        ms = max(ms, limit)
    return Scored((math.log10(max(ms, 0.001)), ms, float(bool(error))), {"ms": round(ms, 4)}, error)


__all__ = ["READS", "STORES", "WRITES", "Request", "StoreRequests", "benchmark_graph", "requests_for"]
