"""Real tier: these tests call real local models and services; nothing is stubbed.

Run them with ``make test-real``. They are excluded from ``make test`` by the
``real`` marker. A missing model or service is a failure that names the command
that fixes it, not a skip, so a green real run means everything really ran.
"""

from __future__ import annotations

import json
import os
import urllib.request

import pytest

from knowledge_graphs.runtime.services import ServiceSettings

OLLAMA_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = os.environ.get("KG_REAL_OLLAMA_MODEL", "qwen3:1.7b-q4_K_M")


def pytest_collection_modifyitems(items):
    for item in items:
        if "tests/real/" in str(item.fspath):
            item.add_marker(pytest.mark.real)


def ollama_models() -> set[str]:
    try:
        with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=3) as response:
            return {m["name"] for m in json.load(response).get("models", [])}
    except OSError as exc:
        raise pytest.fail.Exception(f"Ollama is not reachable at {OLLAMA_URL} ({exc}). Fix: run `ollama serve`.") from exc


@pytest.fixture(scope="session")
def ollama_model() -> str:
    if OLLAMA_MODEL not in ollama_models():
        pytest.fail(f"Ollama model {OLLAMA_MODEL!r} is not pulled. Fix: run `ollama pull {OLLAMA_MODEL}`.")
    return OLLAMA_MODEL


@pytest.fixture(scope="session")
def ollama_llm(ollama_model):
    from knowledge_graphs.llm import LLM

    return LLM("ollama", ollama_model)


@pytest.fixture(scope="session")
def services() -> ServiceSettings:
    settings = ServiceSettings.from_environment()
    from neo4j import GraphDatabase

    try:
        with GraphDatabase.driver(
            settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
        ) as driver:
            driver.verify_connectivity()
    except Exception as exc:  # noqa: BLE001 - any connection failure has the same fix
        pytest.fail(
            f"Neo4j is not reachable at {settings.neo4j_uri} ({exc}). Fix: `docker compose up -d neo4j`."
        )
    return settings
