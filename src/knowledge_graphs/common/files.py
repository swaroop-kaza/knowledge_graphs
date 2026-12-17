"""File digests and YAML mapping files."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import yaml

_CHUNK = 1024 * 1024


def file_digest(path: Path) -> tuple[str, int]:
    """(sha256 hex digest, size in bytes) of a file, streamed in 1 MiB chunks."""
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(_CHUNK), b""):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def file_sha256(path: Path) -> str:
    """sha256 hex digest of a file."""
    return file_digest(path)[0]


def load_mapping(path: Path, *, required: bool = False) -> dict[str, Any]:
    """Top-level mapping of a YAML file; ``{}`` if it is missing (unless ``required``) or not a mapping."""
    if not path.is_file():
        if required:
            raise FileNotFoundError(path)
        return {}
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    return payload if isinstance(payload, dict) else {}
