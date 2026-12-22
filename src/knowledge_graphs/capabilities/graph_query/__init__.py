"""``graph_query``: read-only questions to a graph, in SPARQL or Cypher.

Every engine implements :class:`~knowledge_graphs.capabilities.graph_query.port.QueryEngine`
and answers with the same :class:`~knowledge_graphs.capabilities.graph_query.port.ResultSet`,
so an answer from one can be compared with an answer from another. Writing a query
from a question in plain words is another capability (``kgqa``).
"""

from knowledge_graphs.capabilities.graph_query.port import (
    QueryEngine,
    QueryError,
    QueryInvalid,
    QueryLimits,
    QueryPlan,
    QueryRefused,
    QueryTimeout,
    ResultSet,
)

__all__ = [
    "QueryEngine",
    "QueryError",
    "QueryInvalid",
    "QueryLimits",
    "QueryPlan",
    "QueryRefused",
    "QueryTimeout",
    "ResultSet",
]
