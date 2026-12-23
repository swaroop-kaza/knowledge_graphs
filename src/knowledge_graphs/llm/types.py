"""Value types shared by the LLM layer: messages, answers and errors."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

Role = Literal["system", "user", "assistant"]

#: The sampling vocabulary every YAML file uses. Provider YAML maps each name to
#: that API's own spelling; a provider that lacks one drops it (and says so).
CANONICAL_PARAMS: tuple[str, ...] = (
    "temperature",
    "top_p",
    "top_k",
    "min_p",
    "max_tokens",
    "seed",
    "stop",
    "repeat_penalty",
    "presence_penalty",
    "frequency_penalty",
    "context_window",
)


@dataclass(frozen=True)
class Message:
    """One chat turn."""

    role: Role
    content: str


@dataclass(frozen=True)
class CallPlan:
    """Everything one call will send, resolved but not yet sent (see ``LLM.plan``)."""

    provider: str
    model: str
    family: str
    prompt: str
    messages: tuple[Message, ...]
    params: dict[str, Any]
    native_params: dict[str, Any]
    dropped_params: tuple[str, ...]


@dataclass(frozen=True)
class Answer:
    """The single value a prompt asked for, plus how it was obtained.

    ``value`` is ``None`` when the model answered the prompt's "none" token
    (for example ``NONE``: no entity, no relation). It is also ``None`` when the
    model named something that is not among the choices of a prompt that allows
    this (``unlisted: none``); ``unlisted`` then holds that name.
    """

    value: str | float | bool | None
    raw: str
    task: str
    prompt: str
    provider: str
    model: str
    family: str
    params: dict[str, Any] = field(default_factory=dict)
    dropped_params: tuple[str, ...] = ()
    attempts: int = 1
    unlisted: str | None = None


class LLMError(RuntimeError):
    """Base class for every error raised by the LLM layer."""


class ConfigError(LLMError):
    """A provider, model or prompt YAML file is missing or invalid."""


class ProviderUnavailable(LLMError):
    """The provider cannot run here: an optional package or an API key is missing."""


class OutputError(LLMError):
    """The model did not answer with one valid value."""


class UnlistedLabel(OutputError):
    """The model named one thing, clearly, but not one of the choices it was given."""

    def __init__(self, name: str, message: str) -> None:
        super().__init__(message)
        self.name = name


__all__ = [
    "CANONICAL_PARAMS",
    "Answer",
    "CallPlan",
    "ConfigError",
    "LLMError",
    "Message",
    "OutputError",
    "ProviderUnavailable",
    "Role",
    "UnlistedLabel",
]
