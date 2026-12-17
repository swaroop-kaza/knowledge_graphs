"""Provider implementations, by name: the plugin point of the LLM layer.

A provider YAML file names the implementation that runs it
(``implementation: openai_chat``). Implementations come from three places:

* the built-ins in :mod:`knowledge_graphs.llm.providers`;
* any package exposing an entry point in the ``knowledge_graphs.llm_providers``
  group (``name = "package.module:Class"``);
* code that calls :func:`provider_implementation` itself.

Many providers share one implementation: every OpenAI-compatible API (OpenAI,
Groq, vLLM, LM Studio, ...) is ``openai_chat`` with its own YAML.
"""

from __future__ import annotations

from collections.abc import Callable
from importlib import import_module
from importlib.metadata import entry_points
from typing import TypeVar

from .types import ConfigError

ENTRY_POINT_GROUP = "knowledge_graphs.llm_providers"

_IMPLEMENTATIONS: dict[str, type] = {}
_T = TypeVar("_T", bound=type)


def provider_implementation(name: str) -> Callable[[_T], _T]:
    """Register a class as the implementation called ``name``."""

    def register(cls: _T) -> _T:
        existing = _IMPLEMENTATIONS.get(name)
        if existing is not None and existing is not cls:
            raise ConfigError(f"provider implementation {name!r} is already registered by {existing.__qualname__}")
        _IMPLEMENTATIONS[name] = cls
        cls.implementation_name = name  # type: ignore[attr-defined]
        return cls

    return register


def get_implementation(name: str) -> type:
    """The implementation class called ``name`` (built-ins first, then entry points)."""
    import_module("knowledge_graphs.llm.providers")
    if name not in _IMPLEMENTATIONS:
        for entry in entry_points(group=ENTRY_POINT_GROUP):
            if entry.name == name:
                provider_implementation(name)(entry.load())
                break
    try:
        return _IMPLEMENTATIONS[name]
    except KeyError:
        raise ConfigError(
            f"no provider implementation named {name!r} (registered: {', '.join(sorted(_IMPLEMENTATIONS))}); "
            f"install a plugin exposing it in the {ENTRY_POINT_GROUP!r} entry-point group"
        ) from None


def implementation_names() -> list[str]:
    import_module("knowledge_graphs.llm.providers")
    names = set(_IMPLEMENTATIONS)
    names.update(entry.name for entry in entry_points(group=ENTRY_POINT_GROUP))
    return sorted(names)


__all__ = ["ENTRY_POINT_GROUP", "get_implementation", "implementation_names", "provider_implementation"]
