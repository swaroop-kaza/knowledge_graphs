"""Service endpoints come from the environment, with local defaults."""

from __future__ import annotations

import pytest

from knowledge_graphs.runtime.services import (
    DEFAULT_NEO4J_URI,
    DEFAULT_OLLAMA_BASE_URL,
    DEFAULT_OLLAMA_MODEL,
    ServiceSettings,
)


def test_an_empty_environment_gives_the_local_defaults() -> None:
    settings = ServiceSettings.from_environment({})

    assert settings.neo4j_uri == DEFAULT_NEO4J_URI
    assert settings.ollama_base_url == DEFAULT_OLLAMA_BASE_URL
    assert settings.ollama_model == DEFAULT_OLLAMA_MODEL


def test_set_variables_override_and_empty_ones_keep_the_default() -> None:
    settings = ServiceSettings.from_environment(
        {"NEO4J_URI": "bolt://graph.internal:7687", "NEO4J_DATABASE": "  ", "OLLAMA_MODEL": "llama3.2:3b"}
    )

    assert settings.neo4j_uri == "bolt://graph.internal:7687"
    assert settings.neo4j_database == "neo4j"
    assert settings.ollama_model == "llama3.2:3b"
    assert settings.as_environment()["NEO4J_URI"] == "bolt://graph.internal:7687"


def test_a_malformed_endpoint_is_named() -> None:
    with pytest.raises(ValueError, match="NEO4J_URI"):
        ServiceSettings.from_environment({"NEO4J_URI": "http://graph.internal"})


def test_the_password_is_not_in_the_repr() -> None:
    assert "knowledge-graphs" not in repr(ServiceSettings())
