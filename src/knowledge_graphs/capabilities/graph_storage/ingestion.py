"""Production graph database ingestion adapters."""

from __future__ import annotations

import json
import re
import tempfile
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, Field

from knowledge_graphs.capabilities.construction_pipeline.dead_letter import DeadLetterQueue
from knowledge_graphs.capabilities.construction_pipeline.retry import (
    BatchRetryPolicy,
    RetryExhaustedError,
)
from knowledge_graphs.common.batching import chunks
from knowledge_graphs.core.errors import AdapterNotConfigured
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.graph_objects import (
    PropertyEdge,
    PropertyGraph,
    PropertyNode,
    RDFGraph,
)
from knowledge_graphs.domain.models import JsonDict, canonical_json
from knowledge_graphs.runtime.ladybug import exact_text_parameters
from knowledge_graphs.runtime.neo4j import Neo4jConnection, consume
from knowledge_graphs.runtime.services import (
    DEFAULT_NEO4J_DATABASE,
    DEFAULT_NEO4J_PASSWORD,
    DEFAULT_NEO4J_URI,
    DEFAULT_NEO4J_USER,
)

_SAFE_IDENTIFIER_RE = re.compile(r"[^A-Za-z0-9_]")
_NEO4J_JSON_PROPERTIES_KEY = "__kg_json_encoded_properties"
_NEO4J_NODE_LABEL = "KGNode"


def _safe_identifier(value: str, *, fallback: str) -> str:
    cleaned = _SAFE_IDENTIFIER_RE.sub("_", value).strip("_")
    if not cleaned:
        cleaned = fallback
    if not cleaned[0].isalpha() and cleaned[0] != "_":
        cleaned = f"_{cleaned}"
    return cleaned


def _json_value(value: object) -> object:
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _json_value(item) for key, item in value.items()}
    if isinstance(value, str | int | float | bool) or value is None:
        return value
    return str(value)


def _json_dict(value: JsonDict) -> JsonDict:
    normalized = _json_value(value)
    return normalized if isinstance(normalized, dict) else {}


def _neo4j_property_value(value: object) -> tuple[object, bool]:
    """Return a Neo4j-native property value plus its JSON-encoding state."""

    normalized = _json_value(value)
    if isinstance(normalized, dict):
        return canonical_json(normalized), True
    if isinstance(normalized, list):
        if not normalized:
            return normalized, False
        primitive_types = {
            type(item)
            for item in normalized
            if isinstance(item, str | int | float | bool)
            and item is not None
        }
        native_array = (
            len(primitive_types) == 1
            and len(primitive_types) == len({type(item) for item in normalized})
            and all(
                isinstance(item, str | int | float | bool)
                and item is not None
                for item in normalized
            )
        )
        if native_array:
            return normalized, False
        return canonical_json(normalized), True
    return normalized, False


def _neo4j_properties(value: JsonDict) -> JsonDict:
    """Encode nested JSON without losing which properties require decoding."""

    properties: JsonDict = {}
    encoded: list[str] = []
    for raw_key, raw_value in value.items():
        key = str(raw_key)
        property_value, is_encoded = _neo4j_property_value(raw_value)
        properties[key] = property_value
        if is_encoded:
            encoded.append(key)
    if encoded:
        properties[_NEO4J_JSON_PROPERTIES_KEY] = sorted(encoded)
    return properties


def decode_neo4j_properties(stored: Mapping[str, object]) -> JsonDict:
    """The properties a graph object had before :func:`_neo4j_properties` encoded its nested values."""

    properties = {str(key): value for key, value in stored.items()}
    encoded = properties.pop(_NEO4J_JSON_PROPERTIES_KEY, ())
    for key in encoded if isinstance(encoded, list | tuple) else ():
        properties[key] = json.loads(str(properties[key]))
    return properties


def _graph_payload(graph: PropertyGraph | RDFGraph) -> JsonDict:
    return {"graph": graph.to_dict()}


class IngestionWriteReport(BaseModel):
    """Write report for a graph ingestion operation."""

    model_config = ConfigDict(extra="forbid")

    store_name: str
    graph_model: str
    node_count: int = 0
    edge_count: int = 0
    triple_count: int = 0
    statement_count: int = 0
    transaction_count: int = 0
    attempted_batches: int = 0
    attempt_count: int = 1
    retry_count: int = 0
    dead_letter_id: str | None = None
    metadata: JsonDict = Field(default_factory=dict)


_NEOSEMANTICS_GRAPH_CONFIG: JsonDict = {"handleVocabUris": "KEEP", "keepLangTag": True}


class Neo4jRDFImportError(RuntimeError):
    """n10s answered an RDF import with a terminationStatus other than "OK"."""


@dataclass(frozen=True, slots=True)
class Neo4jIngestionConfig:
    """Configuration for Neo4j transactional property graph ingestion."""

    uri: str = DEFAULT_NEO4J_URI
    user: str | None = DEFAULT_NEO4J_USER
    password: str | None = DEFAULT_NEO4J_PASSWORD
    database: str | None = DEFAULT_NEO4J_DATABASE
    batch_size: int = 500
    ensure_constraints: bool = True
    raise_on_failure: bool = True
    enable_neosemantics: bool = False
    neosemantics_format: str = "Turtle"


@dataclass(frozen=True, slots=True)
class LadybugIngestionConfig:
    """Configuration for Ladybug embedded property-graph ingestion."""

    database_path: str = "data/processed/ladybug_graph"
    node_table: str = "KGNode"
    edge_table: str = "KGEdge"
    batch_size: int = 5000
    create_schema: bool = True
    use_manual_transactions: bool = True
    checkpoint_after_write: bool = False
    raise_on_failure: bool = True
    bulk_import_threshold: int = 10000


@dataclass(frozen=True, slots=True)
class _WriteStats:
    statement_count: int = 0
    transaction_count: int = 1
    attempted_batches: int = 0


class _StoreConfig(Protocol):
    @property
    def raise_on_failure(self) -> bool:
        """Whether a write that still fails after its retries raises, rather than only being reported."""


class _PropertyGraphStoreAdapter:
    """What every property-graph store adapter shares: retries, dead letters and the failure report.

    A store supplies ``name``, ``operation_prefix``, a ``config`` with
    ``raise_on_failure``, ``retry_policy`` and ``dead_letter_queue``, and
    implements one write attempt (``_write_property_graph_once``) and the store
    details a dead letter records (``_dead_letter_metadata``).
    """

    name: str
    operation_prefix: str
    config: _StoreConfig
    retry_policy: BatchRetryPolicy
    dead_letter_queue: DeadLetterQueue | None

    def _write_property_graph_once(self, graph: PropertyGraph) -> IngestionWriteReport:
        raise NotImplementedError

    def _dead_letter_metadata(self) -> JsonDict:
        raise NotImplementedError

    def write_property_graph(self, graph: PropertyGraph) -> IngestionWriteReport:
        operation_name = f"{self.operation_prefix}_property_graph_write"
        try:
            outcome = self.retry_policy.run(
                lambda: self._write_property_graph_once(graph),
                operation_name=operation_name,
            )
            return outcome.value.model_copy(
                update={
                    "attempt_count": outcome.attempts,
                    "retry_count": outcome.retry_count,
                }
            )
        except RetryExhaustedError as exc:
            record = self._record_dead_letter(
                graph,
                operation_name=operation_name,
                error=exc.last_error,
                attempt_count=exc.attempts,
            )
            if self.config.raise_on_failure:
                raise exc.last_error from exc
            return IngestionWriteReport(
                store_name=self.name,
                graph_model="property_graph",
                node_count=len(graph.nodes),
                edge_count=len(graph.edges),
                dead_letter_id=record.dead_letter_id if record else None,
                attempt_count=exc.attempts,
                retry_count=max(exc.attempts - 1, 0),
                metadata={"failed": True, "error_type": type(exc.last_error).__name__},
            )

    def _record_dead_letter(
        self,
        graph: PropertyGraph,
        *,
        operation_name: str,
        error: BaseException,
        attempt_count: int,
    ):
        if self.dead_letter_queue is None:
            return None
        return self.dead_letter_queue.record_failure(
            stage="graph_store_ingestion",
            store_name=self.name,
            operation_name=operation_name,
            graph_model="property_graph",
            error=error,
            attempt_count=attempt_count,
            payload=_graph_payload(graph),
            metadata=self._dead_letter_metadata(),
        )


@variant(
    "graph_storage",
    "lpg_database",
    name="neo4j_ingestion_adapter",
    role="store",
    kind="deterministic",
    requires=("neo4j",),
    sources=[
        "sdbe037e5493",  # Architecture and Application of Traffic Safety Management Knowledge Graph Based on Neo4j (2023)
        "sb596374807a",  # Construction of typhoon disaster knowledge graph based on graph database Neo4j (2020)
        "s611be788abf",  # The Implementation Knowledge Graph of Air Crash Data based on Neo4j (2020)
    ],
)
class Neo4jIngestionAdapter(_PropertyGraphStoreAdapter):
    """Write property graphs to Neo4j using managed write transactions."""

    name = "neo4j_ingestion_adapter"
    operation_prefix = "neo4j"
    config: Neo4jIngestionConfig

    def __init__(
        self,
        config: Neo4jIngestionConfig | None = None,
        *,
        driver: Any | None = None,
        retry_policy: BatchRetryPolicy | None = None,
        dead_letter_queue: DeadLetterQueue | None = None,
    ) -> None:
        self.config = config or Neo4jIngestionConfig()
        self.connection = Neo4jConnection(
            self.config.uri, self.config.user, self.config.password, self.config.database, driver=driver
        )
        self.retry_policy = retry_policy or BatchRetryPolicy()
        self.dead_letter_queue = dead_letter_queue

    def write_rdf_graph(self, graph: RDFGraph) -> IngestionWriteReport:
        if not self.config.enable_neosemantics:
            raise AdapterNotConfigured(
                "Neo4j RDF ingestion requires enable_neosemantics=True and the neosemantics plugin. "
                f"Triples: {len(graph.triples)}"
            )
        operation_name = "neo4j_rdf_neosemantics_write"
        outcome = self.retry_policy.run(
            lambda: self._write_rdf_graph_once(graph),
            operation_name=operation_name,
        )
        return outcome.value.model_copy(
            update={"attempt_count": outcome.attempts, "retry_count": outcome.retry_count}
        )

    def close(self) -> None:
        self.connection.close()

    def _write_property_graph_once(self, graph: PropertyGraph) -> IngestionWriteReport:
        with self.connection.session() as session:
            schema_stats = _WriteStats(transaction_count=0)
            labels = self._node_labels(graph.nodes)
            if self.config.ensure_constraints and labels:
                schema_stats = session.execute_write(
                    self._ensure_property_graph_schema_tx,
                    labels,
                )
            data_stats = session.execute_write(
                self._write_property_graph_tx,
                graph,
            )
            stats = _WriteStats(
                statement_count=(
                    schema_stats.statement_count
                    + data_stats.statement_count
                ),
                transaction_count=(
                    schema_stats.transaction_count
                    + data_stats.transaction_count
                ),
                attempted_batches=(
                    schema_stats.attempted_batches
                    + data_stats.attempted_batches
                ),
            )
        return IngestionWriteReport(
            store_name=self.name,
            graph_model="property_graph",
            node_count=len(graph.nodes),
            edge_count=len(graph.edges),
            statement_count=stats.statement_count,
            transaction_count=stats.transaction_count,
            attempted_batches=stats.attempted_batches,
            metadata={
                "database": self.config.database,
                "batch_size": self.config.batch_size,
                "ensure_constraints": self.config.ensure_constraints,
            },
        )

    def _write_rdf_graph_once(self, graph: RDFGraph) -> IngestionWriteReport:
        rdf_payload = graph.serialize_turtle()
        try:
            with self.connection.session() as session:
                # n10s needs a uniqueness constraint (a schema transaction) and a graph config
                # (a data transaction) before it imports anything; it reports a refusal as a
                # terminationStatus of "KO" instead of raising, so each step is checked.
                session.execute_write(self._ensure_neosemantics_constraint_tx)
                created_config = session.execute_write(self._ensure_neosemantics_config_tx)
                outcome = session.execute_write(self._write_rdf_neosemantics_tx, rdf_payload)
        except Exception as exc:
            if "n10s" in str(exc) and "procedure" in str(exc).lower():
                raise AdapterNotConfigured(
                    f"Neo4j at {self.config.uri} has no n10s (neosemantics) procedures. "
                    "Fix: set NEO4J_PLUGINS: '[\"n10s\"]' in compose.yaml, then `docker compose up -d --force-recreate neo4j`"
                ) from exc
            raise
        return IngestionWriteReport(
            store_name=self.name,
            graph_model="rdf_graph",
            triple_count=int(outcome["triplesLoaded"]),
            statement_count=3 + int(created_config),
            transaction_count=3,
            metadata={
                "rdf_import": "neosemantics",
                "format": self.config.neosemantics_format,
                "database": self.config.database,
                "triples_parsed": int(outcome["triplesParsed"]),
                "graph_config_created": created_config,
            },
        )

    @staticmethod
    def _ensure_neosemantics_constraint_tx(tx: Any) -> None:
        consume(
            tx.run(
                "CREATE CONSTRAINT n10s_unique_uri IF NOT EXISTS FOR (r:Resource) REQUIRE r.uri IS UNIQUE"
            )
        )

    @staticmethod
    def _ensure_neosemantics_config_tx(tx: Any) -> bool:
        """Create the n10s graph config when there is none; never replace one that exists."""

        if list(tx.run("CALL n10s.graphconfig.show()")):
            return False
        consume(tx.run("CALL n10s.graphconfig.init($config)", config=_NEOSEMANTICS_GRAPH_CONFIG))
        return True

    def _write_rdf_neosemantics_tx(self, tx: Any, rdf_payload: str) -> JsonDict:
        record = tx.run(
            "CALL n10s.rdf.import.inline($rdf, $format) "
            "YIELD terminationStatus, triplesLoaded, triplesParsed, extraInfo "
            "RETURN terminationStatus, triplesLoaded, triplesParsed, extraInfo",
            rdf=rdf_payload,
            format=self.config.neosemantics_format,
        ).single()
        outcome = dict(record) if record is not None else {}
        if outcome.get("terminationStatus") != "OK":
            raise Neo4jRDFImportError(
                f"n10s refused the RDF import ({outcome.get('extraInfo') or 'no reason given'}); "
                f"{outcome.get('triplesLoaded', 0)} of {outcome.get('triplesParsed', 0)} triples loaded. "
                "Fix: follow the instruction in the parentheses, then write the graph again"
            )
        return outcome

    @staticmethod
    def _ensure_property_graph_schema_tx(
        tx: Any,
        labels: Sequence[str],
    ) -> _WriteStats:
        for label in labels:
            query = (
                f"CREATE CONSTRAINT kg_{label}_id IF NOT EXISTS "
                f"FOR (n:{label}) REQUIRE n.id IS UNIQUE"
            )
            consume(tx.run(query))
        return _WriteStats(
            statement_count=len(labels),
            transaction_count=1,
        )

    def _write_property_graph_tx(self, tx: Any, graph: PropertyGraph) -> _WriteStats:
        statement_count = 0
        attempted_batches = 0

        for labels, nodes in self._nodes_by_label_set(graph.nodes).items():
            label_clause = ":".join(labels)
            query = (
                f"UNWIND $rows AS row "
                f"MERGE (n:{_NEO4J_NODE_LABEL} {{id: row.id}}) "
                f"SET n:{label_clause} "
                "SET n += row.properties"
            )
            for batch in chunks(nodes, self.config.batch_size):
                rows = [self._node_row(node) for node in batch]
                consume(tx.run(query, rows=rows))
                statement_count += 1
                attempted_batches += 1

        for rel_type, edges in self._edges_by_type(graph.edges).items():
            query = (
                "UNWIND $rows AS row "
                f"MATCH (s:{_NEO4J_NODE_LABEL} {{id: row.source_id}}) "
                f"MATCH (t:{_NEO4J_NODE_LABEL} {{id: row.target_id}}) "
                f"MERGE (s)-[r:{rel_type} {{id: row.id}}]->(t) "
                "SET r += row.properties"
            )
            for batch in chunks(edges, self.config.batch_size):
                rows = [self._edge_row(edge) for edge in batch]
                consume(tx.run(query, rows=rows))
                statement_count += 1
                attempted_batches += 1

        return _WriteStats(
            statement_count=statement_count,
            attempted_batches=attempted_batches,
            transaction_count=1,
        )

    def _dead_letter_metadata(self) -> JsonDict:
        return {"uri": self.config.uri, "database": self.config.database}

    @staticmethod
    def _node_labels(nodes: list[PropertyNode]) -> list[str]:
        return [_NEO4J_NODE_LABEL] if nodes else []

    @staticmethod
    def _nodes_by_label_set(nodes: list[PropertyNode]) -> dict[tuple[str, ...], list[PropertyNode]]:
        grouped: dict[tuple[str, ...], list[PropertyNode]] = defaultdict(list)
        for node in nodes:
            labels = tuple(
                sorted({_safe_identifier(label, fallback="Entity") for label in (node.labels or ["Entity"])})
            )
            grouped[labels].append(node)
        return dict(grouped)

    @staticmethod
    def _edges_by_type(edges: list[PropertyEdge]) -> dict[str, list[PropertyEdge]]:
        grouped: dict[str, list[PropertyEdge]] = defaultdict(list)
        for edge in edges:
            grouped[_safe_identifier(edge.type, fallback="RELATED_TO").upper()].append(edge)
        return dict(grouped)

    @staticmethod
    def _node_row(node: PropertyNode) -> JsonDict:
        return {
            "id": node.node_id,
            "properties": _neo4j_properties(
                {
                    **node.properties,
                    "id": node.node_id,
                    "labels": node.labels,
                }
            ),
        }

    @staticmethod
    def _edge_row(edge: PropertyEdge) -> JsonDict:
        return {
            "id": edge.edge_id,
            "source_id": edge.source_id,
            "target_id": edge.target_id,
            "properties": _neo4j_properties(
                {
                    **edge.properties,
                    "id": edge.edge_id,
                    "type": edge.type,
                    "source_id": edge.source_id,
                    "target_id": edge.target_id,
                }
            ),
        }


@variant(
    "graph_storage",
    "lpg_database",
    name="ladybug_ingestion_adapter",
    role="store",
    kind="deterministic",
    requires=("ladybug",),
    sources=[
        "s7809f0a92e0",  # kuzudb/kuzu
        "s8cf5ce3ea53",  # kuzudb/baml-kuzu-demo
        "s81d5b01ed6a",  # prrao87/kuzudb-study
    ],
)
class LadybugIngestionAdapter(_PropertyGraphStoreAdapter):
    """Write property graphs to Ladybug through a generic typed graph schema."""

    name = "ladybug_ingestion_adapter"
    operation_prefix = "ladybug"
    config: LadybugIngestionConfig

    def __init__(
        self,
        config: LadybugIngestionConfig | None = None,
        *,
        connection: Any | None = None,
        retry_policy: BatchRetryPolicy | None = None,
        dead_letter_queue: DeadLetterQueue | None = None,
    ) -> None:
        self.config = config or LadybugIngestionConfig()
        self._connection = connection
        self.retry_policy = retry_policy or BatchRetryPolicy()
        self.dead_letter_queue = dead_letter_queue

    def write_rdf_graph(self, graph: RDFGraph) -> IngestionWriteReport:
        raise AdapterNotConfigured(
            "Ladybug ingestion currently targets property graphs. "
            f"RDF triples received: {len(graph.triples)}"
        )

    def bulk_import_property_graph(self, graph: PropertyGraph, output_dir: str | Path | None = None) -> IngestionWriteReport:
        """Write large graphs through CSV files: ``COPY`` into an empty store, a merge into one that holds something.

        ``COPY`` is the faster of the two but stops at the first key it already has, so only
        a merge leaves one copy of a graph that is loaded again.
        """

        directory = (
            Path(output_dir)
            if output_dir
            else Path(tempfile.mkdtemp(prefix="kg_ladybug_bulk_"))
        )
        directory.mkdir(parents=True, exist_ok=True)
        node_path = directory / f"{self._node_table}.csv"
        edge_path = directory / f"{self._edge_table}.csv"
        self._write_bulk_csv(graph, node_path, edge_path)
        connection = self.connection()
        statement_count = 0
        if self.config.create_schema:
            statement_count += self._ensure_schema(connection)
        held = self._execute(connection, f"MATCH (n:{self._node_table}) RETURN count(n)").get_next()[0]
        if held:
            read = "LOAD WITH HEADERS ({}) FROM '{}' (HEADER=true, PARALLEL=false) "
            self._execute(connection, read.format("id STRING, labels STRING, properties STRING", node_path)
                          + self._node_merge("id", "labels", "properties"))
            self._execute(connection, read.format(
                "source_id STRING, target_id STRING, id STRING, type STRING, properties STRING", edge_path)
                + self._edge_merge("source_id", "target_id", "id", "type", "properties"))
        else:
            self._execute(connection, f"COPY {self._node_table} FROM '{node_path}' (HEADER=true)")
            self._execute(connection, f"COPY {self._edge_table} FROM '{edge_path}' (HEADER=true)")
        statement_count += 3
        return IngestionWriteReport(
            store_name=self.name,
            graph_model="property_graph",
            node_count=len(graph.nodes),
            edge_count=len(graph.edges),
            statement_count=statement_count,
            attempted_batches=2,
            transaction_count=2,
            metadata={
                "bulk_import": True,
                "merged_into_existing": bool(held),
                "node_csv": str(node_path),
                "edge_csv": str(edge_path),
                "database_path": self.config.database_path,
            },
        )

    def connection(self) -> Any:
        """The open Ladybug connection; its database is opened on first use."""

        if self._connection is not None:
            return self._connection
        try:
            import ladybug as lb
        except ImportError as exc:
            raise AdapterNotConfigured(
                "the ladybug package is not installed. Fix: `pip install -e .` (then `kg-doctor`)"
            ) from exc
        database = lb.Database(self.config.database_path)
        self._connection = lb.Connection(database)
        return self._connection

    def _write_property_graph_once(self, graph: PropertyGraph) -> IngestionWriteReport:
        connection = self.connection()
        statement_count = batch_count = 0
        if self.config.create_schema:
            statement_count += self._ensure_schema(connection)
        if self.config.use_manual_transactions:
            self._execute(connection, "BEGIN TRANSACTION")
            statement_count += 1
        try:
            node_rows = map(self._node_parameters, graph.nodes)
            edge_rows = map(self._edge_parameters, graph.edges)
            for query, rows in ((self._node_merge_query(), node_rows), (self._edge_merge_query(), edge_rows)):
                for batch in chunks(list(rows), self.config.batch_size):
                    self._execute(connection, query, {"rows": batch})
                    statement_count += 1
                    batch_count += 1
            if self.config.use_manual_transactions:
                self._execute(connection, "COMMIT")
                statement_count += 1
        except Exception:
            if self.config.use_manual_transactions:
                self._execute(connection, "ROLLBACK")
            raise
        if self.config.checkpoint_after_write:
            self._execute(connection, "CHECKPOINT")
            statement_count += 1

        return IngestionWriteReport(
            store_name=self.name,
            graph_model="property_graph",
            node_count=len(graph.nodes),
            edge_count=len(graph.edges),
            statement_count=statement_count,
            transaction_count=1 if self.config.use_manual_transactions else batch_count,
            attempted_batches=batch_count,
            metadata={
                "database_path": self.config.database_path,
                "node_table": self._node_table,
                "edge_table": self._edge_table,
                "batch_size": self.config.batch_size,
            },
        )

    def _ensure_schema(self, connection: Any) -> int:
        statements = [
            (
                f"CREATE NODE TABLE {self._node_table}("
                "id STRING PRIMARY KEY, labels STRING, properties STRING)"
            ),
            (
                f"CREATE REL TABLE {self._edge_table}("
                f"FROM {self._node_table} TO {self._node_table}, "
                "id STRING, type STRING, properties STRING)"
            ),
        ]
        count = 0
        for statement in statements:
            try:
                self._execute(connection, statement)
            except Exception as exc:
                message = str(exc).casefold()
                if "exist" not in message and "already" not in message:
                    raise
            count += 1
        return count

    def _dead_letter_metadata(self) -> JsonDict:
        return {"database_path": self.config.database_path}

    @property
    def _node_table(self) -> str:
        return _safe_identifier(self.config.node_table, fallback="KGNode")

    @property
    def _edge_table(self) -> str:
        return _safe_identifier(self.config.edge_table, fallback="KGEdge")

    def _node_merge_query(self) -> str:
        return "UNWIND $rows AS row " + self._node_merge("row.id", "row.labels", "row.properties")

    def _edge_merge_query(self) -> str:
        return "UNWIND $rows AS row " + self._edge_merge(
            "row.source_id", "row.target_id", "row.id", "row.type", "row.properties")

    # Ladybug 0.16 plans these two statements well only as written. An id compared with a field of a row
    # (``{id: row.id}``), or both ends of an edge matched at once, makes it pair every node with every
    # other. A plain SET after a relationship MERGE fails, so both ON clauses are needed.

    def _node_merge(self, node_id: str, labels: str, properties: str) -> str:
        """One node per row of whatever comes before, from the row's columns named here."""

        said = "n.labels = labels_in, n.properties = properties_in"
        return (f"WITH {node_id} AS id_in, {labels} AS labels_in, {properties} AS properties_in "
                f"MERGE (n:{self._node_table} {{id: id_in}}) ON CREATE SET {said} ON MATCH SET {said}")

    def _edge_merge(self, source_id: str, target_id: str, edge_id: str, kind: str, properties: str) -> str:
        """One edge per row whose two ends are in the store."""

        said = "r.type = type_in, r.properties = properties_in"
        return (f"WITH {source_id} AS source_in, {target_id} AS target_in, {edge_id} AS id_in, {kind} AS type_in, "
                f"{properties} AS properties_in "
                f"MATCH (s:{self._node_table}) WHERE s.id = source_in WITH s, target_in, id_in, type_in, properties_in "
                f"MATCH (t:{self._node_table}) WHERE t.id = target_in "
                f"MERGE (s)-[r:{self._edge_table} {{id: id_in}}]->(t) ON CREATE SET {said} ON MATCH SET {said}")

    @staticmethod
    def _node_parameters(node: PropertyNode) -> JsonDict:
        return {
            "id": node.node_id,
            "labels": json.dumps(node.labels, sort_keys=True),
            "properties": json.dumps(_json_dict(node.properties), sort_keys=True),
        }

    @staticmethod
    def _edge_parameters(edge: PropertyEdge) -> JsonDict:
        return {
            "id": edge.edge_id,
            "source_id": edge.source_id,
            "target_id": edge.target_id,
            "type": edge.type,
            "properties": json.dumps(_json_dict(edge.properties), sort_keys=True),
        }

    @staticmethod
    def _execute(connection: Any, query: str, parameters: JsonDict | None = None) -> Any:
        if parameters is None:
            return connection.execute(query)
        query, parameters = exact_text_parameters(query, parameters)
        try:
            return connection.execute(query, parameters=parameters)
        except TypeError:
            return connection.execute(query, parameters)

    @staticmethod
    def _write_bulk_csv(graph: PropertyGraph, node_path: Path, edge_path: Path) -> None:
        import csv

        with node_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["id", "labels", "properties"])
            writer.writeheader()
            for node in graph.nodes:
                writer.writerow(LadybugIngestionAdapter._node_parameters(node))
        with edge_path.open("w", encoding="utf-8", newline="") as handle:
            # COPY into a relationship table reads FROM and TO from the first two columns.
            writer = csv.DictWriter(handle, fieldnames=["source_id", "target_id", "id", "type", "properties"])
            writer.writeheader()
            for edge in graph.edges:
                writer.writerow(LadybugIngestionAdapter._edge_parameters(edge))


__all__ = [
    "IngestionWriteReport",
    "Neo4jRDFImportError",
    "LadybugIngestionAdapter",
    "LadybugIngestionConfig",
    "Neo4jIngestionAdapter",
    "Neo4jIngestionConfig",
    "decode_neo4j_properties",
]
