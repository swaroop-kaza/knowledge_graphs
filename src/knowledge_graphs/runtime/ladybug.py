"""Passing parameters to Ladybug so that they arrive as they are."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

# A parameter, or a stretch of the query in which `$name` is not one: text, a quoted name, a comment.
_PARAMETER = re.compile(
    r"""'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|`[^`]*`|//[^\n]*|/\*.*?\*/|\$(\w+)""", re.DOTALL
)


def parameter_names(query: str) -> set[str]:
    """The parameters ``query`` uses."""

    return {match[1] for match in _PARAMETER.finditer(query) if match[1]}


def exact_text_parameters(query: str, parameters: Mapping[str, Any]) -> tuple[str, dict[str, Any]]:
    """``query`` and ``parameters`` rewritten so that every text value arrives as it is.

    Ladybug 0.16 reads a text parameter that holds a JSON list or object as that list
    or object, so ``'["Entity"]'`` is stored as ``[Entity]``. Text inside a list is left
    alone, so such a value is sent as a list of one and ``$name`` becomes ``$name[1]``.
    Other values are sent as they are, which keeps the primary-key lookup fast.
    """

    wrapped = {name for name, value in parameters.items()
               if isinstance(value, str) and value.lstrip().startswith(("[", "{"))}
    if not wrapped:
        return query, dict(parameters)
    query = _PARAMETER.sub(lambda match: f"{match[0]}[1]" if match[1] in wrapped else match[0], query)
    return query, {name: [value] if name in wrapped else value for name, value in parameters.items()}


__all__ = ["exact_text_parameters", "parameter_names"]
