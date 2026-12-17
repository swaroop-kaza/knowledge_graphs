"""Finding and loading the LLM YAML files.

Files are looked up along a search path, first match wins:

1. directories passed to ``LLM(config_dirs=...)``;
2. directories in the ``KG_LLM_CONFIG_PATH`` environment variable (``os.pathsep``-separated);
3. the packaged defaults in ``knowledge_graphs/resources/llm``.

Each directory has the same layout: ``providers/<name>.yaml``,
``models/<family>.yaml`` and ``prompts/<task>/<family>.yaml``. So a project can
add a provider, a model family or a prompt variant, or replace a packaged file,
without editing this package.
"""

from __future__ import annotations

import os
from collections.abc import Iterator, Mapping, Sequence
from importlib.resources import files
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import Any

import yaml

from .types import CANONICAL_PARAMS, ConfigError

ENV_VAR = "KG_LLM_CONFIG_PATH"


def packaged_root() -> Traversable:
    """The packaged ``resources/llm`` directory."""
    return files("knowledge_graphs") / "resources" / "llm"


def search_path(extra: Sequence[str | Path] = ()) -> list[Traversable | Path]:
    """Config roots in lookup order (user directories first, packaged defaults last)."""
    roots: list[Traversable | Path] = [Path(item) for item in extra]
    roots += [Path(item) for item in os.environ.get(ENV_VAR, "").split(os.pathsep) if item]
    roots.append(packaged_root())
    return roots


def find_file(roots: Sequence[Traversable | Path], *parts: str) -> Traversable | Path | None:
    """The first ``root/parts...`` that exists."""
    for root in roots:
        candidate = root.joinpath(*parts)
        if candidate.is_file():
            return candidate
    return None


def iter_files(roots: Sequence[Traversable | Path], *parts: str) -> Iterator[Traversable | Path]:
    """Every ``*.yaml`` in ``root/parts`` across roots; an earlier root hides a later file of the same name."""
    seen: set[str] = set()
    for root in roots:
        directory = root.joinpath(*parts)
        if not directory.is_dir():
            continue
        for entry in sorted(directory.iterdir(), key=lambda item: item.name):
            if entry.name.endswith(".yaml") and entry.name not in seen:
                seen.add(entry.name)
                yield entry


def iter_dirs(roots: Sequence[Traversable | Path], *parts: str) -> Iterator[str]:
    """Names of subdirectories of ``root/parts`` across roots (prompt task names)."""
    seen: set[str] = set()
    for root in roots:
        directory = root.joinpath(*parts)
        if not directory.is_dir():
            continue
        for entry in sorted(directory.iterdir(), key=lambda item: item.name):
            if entry.is_dir() and entry.name not in seen:
                seen.add(entry.name)
                yield entry.name


def load_yaml(path: Traversable | Path) -> dict[str, Any]:
    """Parse one YAML mapping, naming the file in any error."""
    try:
        payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path}: invalid YAML: {exc}") from exc
    if not isinstance(payload, dict):
        raise ConfigError(f"{path}: expected a mapping at the top level")
    return payload


def deep_merge(base: Mapping[str, Any], override: Mapping[str, Any]) -> dict[str, Any]:
    """``override`` on top of ``base``; nested mappings merge, everything else replaces."""
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, Mapping) and isinstance(merged.get(key), Mapping):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def check_params(where: str, params: Mapping[str, Any] | None) -> dict[str, Any]:
    """A sampling block, rejecting names outside the canonical vocabulary (typos fail loudly)."""
    params = dict(params or {})
    unknown = sorted(set(params) - set(CANONICAL_PARAMS))
    if unknown:
        raise ConfigError(
            f"{where}: unknown sampling parameter(s) {unknown}; use the canonical names {list(CANONICAL_PARAMS)}"
        )
    return params


__all__ = [
    "ENV_VAR",
    "check_params",
    "deep_merge",
    "find_file",
    "iter_dirs",
    "iter_files",
    "load_yaml",
    "packaged_root",
    "search_path",
]
