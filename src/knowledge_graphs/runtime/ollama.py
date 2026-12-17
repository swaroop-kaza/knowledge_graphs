"""Which models an Ollama server has installed (``kg-doctor`` uses it).

Every model call goes through :mod:`knowledge_graphs.llm` (provider ``ollama``). Models are
pulled by the user (``ollama pull <tag>``), never by this package.
"""

from __future__ import annotations

from knowledge_graphs.common.http import get_json
from knowledge_graphs.domain.models import JsonDict


def canonical_digest(value: object) -> str:
    """Ollama's raw 64-hex content hash in ``sha256:<hex>`` form."""
    digest = str(value or "").lower()
    if len(digest) == 64 and all(character in "0123456789abcdef" for character in digest):
        return f"sha256:{digest}"
    return digest


def ollama_tags(base_url: str, *, timeout: float = 10) -> dict[str, JsonDict]:
    """Installed models by name (``/api/tags``), each row with a canonical ``digest``."""
    payload = get_json(f"{base_url.rstrip('/')}/api/tags", timeout=timeout)
    if not isinstance(payload, dict) or not isinstance(payload.get("models", []), list):
        raise ValueError("Ollama /api/tags returned an invalid payload")
    rows: dict[str, JsonDict] = {}
    for row in payload.get("models", []):
        if isinstance(row, dict) and (row.get("name") or row.get("model")):
            rows[str(row.get("name") or row.get("model"))] = {
                **row,
                "digest": canonical_digest(row.get("digest")),
            }
    return rows


__all__ = ["canonical_digest", "ollama_tags"]
