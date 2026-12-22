"""The one Neo4j client: opening the driver, sessions on one database, closing, draining results.

Every Neo4j adapter (graph ingestion, the vector store, the publication workload
backend) holds a :class:`Neo4jConnection` instead of managing a driver itself.
"""

from __future__ import annotations

from typing import Any

from knowledge_graphs.core.errors import AdapterNotConfigured

NEO4J_DRIVER_MISSING = "the neo4j driver package is not installed. Fix: `pip install -e .` (then `kg-doctor`)"


def open_driver(uri: str, user: str | None, password: str | None, *, missing_message: str) -> Any:
    """A ``neo4j.GraphDatabase`` driver; ``AdapterNotConfigured(missing_message)`` if neo4j is absent."""
    try:
        from neo4j import GraphDatabase
    except ImportError as exc:
        raise AdapterNotConfigured(missing_message) from exc
    auth = None
    if user is not None or password is not None:
        auth = (user or "", password or "")
    return GraphDatabase.driver(uri, auth=auth)


class Neo4jConnection:
    """A Neo4j driver opened on first use, and sessions on one database.

    An injected ``driver`` is borrowed: :meth:`close` leaves it open for its
    owner. A driver this connection opened is closed by :meth:`close`.
    """

    def __init__(
        self,
        uri: str,
        user: str | None,
        password: str | None,
        database: str | None,
        *,
        driver: Any | None = None,
        missing_message: str = NEO4J_DRIVER_MISSING,
    ) -> None:
        self.uri = uri
        self.user = user
        self.password = password
        self.database = database
        self.missing_message = missing_message
        self._driver = driver
        self._owns_driver = driver is None

    def driver(self) -> Any:
        if self._driver is None:
            self._driver = open_driver(self.uri, self.user, self.password, missing_message=self.missing_message)
        return self._driver

    def session(self, *, read_only: bool = False) -> Any:
        """A session on the configured database (the server default when none is configured).

        In a ``read_only`` session the server itself refuses every write.
        """

        session_kwargs = {"database": self.database} if self.database else {}
        if read_only:
            session_kwargs["default_access_mode"] = "READ"
        return self.driver().session(**session_kwargs)

    def close(self) -> None:
        close = getattr(self._driver, "close", None)
        if self._owns_driver and callable(close):
            close()


def consume(result: object) -> None:
    """Exhaust a Neo4j result so the write is committed before the next statement."""
    drain = getattr(result, "consume", None)
    if callable(drain):
        drain()
