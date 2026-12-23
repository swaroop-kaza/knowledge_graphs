"""The agent tool port: what an agent may do with a graph, described so that a model can choose, and carried out within bounds."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

from knowledge_graphs.domain.models import JsonDict


@dataclass(frozen=True, slots=True)
class ToolDescription:
    """One tool. ``parameters`` is the JSON Schema of its arguments."""

    name: str
    description: str
    parameters: JsonDict
    writes: bool = False


@dataclass(frozen=True, slots=True)
class ToolResult:
    """What a call gave. ``error`` says what was wrong with it, for the model to do better; nothing was done then.

    ``truncated`` means that there was more than the bounds allow; ``content["note"]`` says how much is missing.
    """

    tool: str
    content: JsonDict = field(default_factory=dict)
    truncated: bool = False
    error: str = ""


@runtime_checkable
class GraphTools(Protocol):
    """Tools over one graph for one agent. A call never raises for what an agent sends."""

    @property
    def name(self) -> str:
        """The name it is registered under."""

    def describe(self) -> tuple[ToolDescription, ...]:
        """The tools this agent may use."""

    def call(self, tool: str, arguments: Mapping[str, Any] | None = None) -> ToolResult:
        """Run one tool. What went wrong is in the result's ``error``."""


__all__ = ["GraphTools", "ToolDescription", "ToolResult"]
