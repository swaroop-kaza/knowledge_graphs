"""Local service endpoints (Neo4j, Memgraph, Ollama), read from the environment.

Every value has a default that matches the local stack: ``docker compose up -d``
starts Neo4j with the credentials below (see ``compose.yaml``), and
``ollama serve`` listens on port 11434. To point elsewhere, set the variable,
for example ``NEO4J_URI=bolt://graph.internal:7687``.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field

DEFAULT_NEO4J_URI = "bolt://localhost:7687"
DEFAULT_NEO4J_USER = "neo4j"
DEFAULT_NEO4J_PASSWORD = "knowledge-graphs"  # noqa: S105 (the local development default, like .env.example)
DEFAULT_NEO4J_DATABASE = "neo4j"
DEFAULT_MEMGRAPH_URI = "bolt://localhost:7688"
DEFAULT_OLLAMA_BASE_URL = "http://localhost:11434"
DEFAULT_OLLAMA_MODEL = "qwen3:1.7b-q4_K_M"


@dataclass(frozen=True, slots=True)
class ServiceSettings:
    """Where the local graph stores and Ollama run, for one process."""

    neo4j_uri: str = DEFAULT_NEO4J_URI
    neo4j_user: str = DEFAULT_NEO4J_USER
    neo4j_password: str = field(default=DEFAULT_NEO4J_PASSWORD, repr=False)
    neo4j_database: str = DEFAULT_NEO4J_DATABASE
    memgraph_uri: str = DEFAULT_MEMGRAPH_URI
    ollama_base_url: str = DEFAULT_OLLAMA_BASE_URL
    ollama_model: str = DEFAULT_OLLAMA_MODEL

    def __post_init__(self) -> None:
        if not self.neo4j_uri.startswith(("bolt://", "neo4j://", "neo4j+s://", "bolt+s://")):
            raise ValueError(f"NEO4J_URI must be a bolt:// or neo4j:// URI, got {self.neo4j_uri!r}")
        if not self.ollama_base_url.startswith(("http://", "https://")):
            raise ValueError(f"OLLAMA_BASE_URL must be an http(s) URL, got {self.ollama_base_url!r}")

    @classmethod
    def from_environment(cls, environ: Mapping[str, str] | None = None) -> ServiceSettings:
        """Read ``NEO4J_*``, ``MEMGRAPH_URI`` and ``OLLAMA_*``; unset or empty means the default."""

        env = os.environ if environ is None else environ
        values = {name: env.get(name, "").strip() for name in _VARIABLES}
        return cls(
            **{attr: values[name] for name, attr in _VARIABLES.items() if values[name]},
        )

    def as_environment(self) -> dict[str, str]:
        """The variables a child process needs to reach the same services."""

        return {name: getattr(self, attr) for name, attr in _VARIABLES.items()}


_VARIABLES = {
    "NEO4J_URI": "neo4j_uri",
    "NEO4J_USER": "neo4j_user",
    "NEO4J_PASSWORD": "neo4j_password",
    "NEO4J_DATABASE": "neo4j_database",
    "MEMGRAPH_URI": "memgraph_uri",
    "OLLAMA_BASE_URL": "ollama_base_url",
    "OLLAMA_MODEL": "ollama_model",
}


__all__ = [
    "DEFAULT_MEMGRAPH_URI",
    "DEFAULT_NEO4J_DATABASE",
    "DEFAULT_NEO4J_PASSWORD",
    "DEFAULT_NEO4J_URI",
    "DEFAULT_NEO4J_USER",
    "DEFAULT_OLLAMA_BASE_URL",
    "DEFAULT_OLLAMA_MODEL",
    "ServiceSettings",
]
