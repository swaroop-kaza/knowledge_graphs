"""Offline stand-ins for tests, notebooks and dry runs: no model, no network.

    llm = scripted_llm(lambda messages: "WORKS_AT")
    llm = scripted_llm(sequence_reply(["Person", "Organization", "NONE"]))

The client still resolves the real provider/model/prompt YAML (so the request a
real provider would get can be inspected through ``implementation.calls``); only
the final call is replaced by the reply function.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any

from .client import LLM
from .providers.base import ProviderImplementation
from .specs import ProviderSpec
from .types import Message

Reply = Callable[[Sequence[Message]], str]


class ScriptedProvider(ProviderImplementation):
    """A provider implementation whose replies come from a Python function."""

    implementation_name = "scripted"

    def __init__(self, reply: Reply) -> None:
        super().__init__(ProviderSpec(name="scripted", implementation="scripted"), {})
        self.reply = reply
        self.calls: list[tuple[tuple[Message, ...], dict[str, Any]]] = []

    def complete(
        self,
        model: str,
        messages: Sequence[Message],
        params: Mapping[str, Any],
        *,
        template_kwargs: Mapping[str, Any] | None = None,
    ) -> str:
        self.calls.append((tuple(messages), dict(params)))
        return self.reply(messages)


def scripted_llm(reply: Reply, *, provider: str = "ollama", model: str = "offline-model", **kwargs: Any) -> LLM:
    """An :class:`LLM` that resolves ``provider``'s YAML but answers with ``reply``."""
    return LLM(provider, model, implementation=ScriptedProvider(reply), **kwargs)


def sequence_reply(replies: Iterable[str], *, then: str = "NONE") -> Reply:
    """Reply with each item in turn, then ``then`` forever."""
    iterator = iter(list(replies))

    def reply(_messages: Sequence[Message]) -> str:
        return next(iterator, then)

    return reply


def question(messages: Sequence[Message]) -> str:
    """The last user turn (the question actually being asked)."""
    return next(m.content for m in reversed(messages) if m.role == "user")


def field_value(messages: Sequence[Message], name: str) -> str:
    """A ``Name: value`` line from the question (``Source``, ``Target``, ``Mention``)."""
    match = re.search(rf"^{re.escape(name)}:\s*(.+)$", question(messages), flags=re.MULTILINE)
    return match.group(1).strip() if match else ""


def task_of(messages: Sequence[Message]) -> str:
    """Which packaged task a default-family prompt is (for writing reply functions)."""
    text = question(messages)
    for marker, task in _MARKERS.items():
        if marker in text:
            return task
    return ""


def by_task(replies: Mapping[str, Reply | str]) -> Reply:
    """Dispatch on :func:`task_of`; a string value is returned as is. Unknown tasks answer NONE."""

    def reply(messages: Sequence[Message]) -> str:
        handler = replies.get(task_of(messages), "NONE")
        return handler if isinstance(handler, str) else handler(messages)

    return reply


_MARKERS = {
    "Which one statement does the text say is true": "relation_statement",
    "Which one relationship type": "relation_type",
    "Which one entity type": "entity_type",
    "Name one more entity type": "entity_label",
    "Copy one more named entity": "next_entity",
    "What are these facts about, and what connects the things in them?": "community_summary",
    "Words of the question that the graph stores as values:": "text_to_query",
    "Answer in as few words as possible": "answer_from_context",
    "Answer from memory, in as few words as possible": "answer_from_memory",
    "Write the request in one line": "term_request",
    "How do the facts bear on the claim?": "claim_verdict",
    "Is the statement true from then on?": "fact_still_true",
}

__all__ = ["Reply", "ScriptedProvider", "by_task", "field_value", "question", "scripted_llm", "sequence_reply", "task_of"]
