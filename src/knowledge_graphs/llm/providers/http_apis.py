"""Implementations for providers reached over HTTP. Each one is shared by every provider YAML that names it.

``ollama``       Ollama ``/api/chat``
``openai_chat``  OpenAI ``/chat/completions`` and every compatible API (Azure OpenAI, Groq,
                 Together, Fireworks, Mistral, DeepSeek, OpenRouter, xAI, Hugging Face,
                 vLLM, LM Studio, llama.cpp server, ...)
``anthropic``    Anthropic Messages API
``gemini``       Google Gemini ``generateContent``
``cohere``       Cohere v2 chat
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from ..config import deep_merge
from ..registry import provider_implementation
from ..types import LLMError, Message
from .base import HTTPProvider, first_text, split_system


def _turns(messages: Sequence[Message]) -> list[dict[str, str]]:
    return [{"role": m.role, "content": m.content} for m in messages]


@provider_implementation("ollama")
class OllamaChat(HTTPProvider):
    """Ollama's native chat API (``options`` carries the sampling parameters)."""

    def complete(
        self,
        model: str,
        messages: Sequence[Message],
        params: Mapping[str, Any],
        *,
        template_kwargs: Mapping[str, Any] | None = None,
    ) -> str:
        body = deep_merge({"model": model, "messages": _turns(messages)}, params)
        reply = self.post(f"{self.base_url()}/api/chat", body)
        return first_text(reply, ["message", "content"], provider=self.spec.name)


@provider_implementation("openai_chat")
class OpenAIChat(HTTPProvider):
    """OpenAI Chat Completions, and every API that copies it.

    ``connection.url_template`` changes the endpoint shape (Azure puts the
    deployment in the path and the API version in the query).
    """

    def complete(
        self,
        model: str,
        messages: Sequence[Message],
        params: Mapping[str, Any],
        *,
        template_kwargs: Mapping[str, Any] | None = None,
    ) -> str:
        template = str(self.connection.get("url_template") or "{base_url}/chat/completions")
        url = template.format(base_url=self.base_url(), model=model, **{
            k: v for k, v in self.connection.items() if isinstance(v, str | int | float) and k not in {"base_url", "model"}
        })
        body = deep_merge({"model": model, "messages": _turns(messages)}, params)
        reply = self.post(url, body)
        text = first_text(reply, ["choices", 0, "message", "content"], provider=self.spec.name) if _has_text(reply) else None
        if text is None:
            reason = _get(reply, ["choices", 0, "finish_reason"])
            raise LLMError(f"{self.spec.name}: the reply has no text (finish_reason={reason!r}); raise max_tokens?")
        return text


@provider_implementation("anthropic")
class AnthropicMessages(HTTPProvider):
    """Anthropic Messages API: the system prompt is a top-level field, ``max_tokens`` is required."""

    def complete(
        self,
        model: str,
        messages: Sequence[Message],
        params: Mapping[str, Any],
        *,
        template_kwargs: Mapping[str, Any] | None = None,
    ) -> str:
        system, turns = split_system(messages)
        body: dict[str, Any] = {"model": model, "messages": _turns(turns)}
        if system:
            body["system"] = system
        reply = self.post(f"{self.base_url()}/v1/messages", deep_merge(body, params))
        blocks = reply.get("content") if isinstance(reply, Mapping) else None
        texts = [b.get("text", "") for b in blocks or [] if isinstance(b, Mapping) and b.get("type") == "text"]
        if not texts:
            raise LLMError(f"{self.spec.name}: reply has no text block: {str(reply)[:300]}")
        return "".join(texts)


@provider_implementation("gemini")
class GeminiGenerateContent(HTTPProvider):
    """Google Gemini API: ``contents``/``parts``, assistant turns are role ``model``."""

    def complete(
        self,
        model: str,
        messages: Sequence[Message],
        params: Mapping[str, Any],
        *,
        template_kwargs: Mapping[str, Any] | None = None,
    ) -> str:
        system, turns = split_system(messages)
        body: dict[str, Any] = {
            "contents": [
                {"role": "model" if m.role == "assistant" else "user", "parts": [{"text": m.content}]} for m in turns
            ]
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        reply = self.post(f"{self.base_url()}/models/{model}:generateContent", deep_merge(body, params))
        parts = _get(reply, ["candidates", 0, "content", "parts"]) or []
        texts = [p.get("text", "") for p in parts if isinstance(p, Mapping) and not p.get("thought")]
        if not any(texts):
            reason = _get(reply, ["candidates", 0, "finishReason"])
            raise LLMError(f"{self.spec.name}: reply has no text (finishReason={reason!r})")
        return "".join(texts)


@provider_implementation("cohere")
class CohereChat(HTTPProvider):
    """Cohere v2 chat."""

    def complete(
        self,
        model: str,
        messages: Sequence[Message],
        params: Mapping[str, Any],
        *,
        template_kwargs: Mapping[str, Any] | None = None,
    ) -> str:
        body = deep_merge({"model": model, "messages": _turns(messages)}, params)
        reply = self.post(f"{self.base_url()}/v2/chat", body)
        return first_text(reply, ["message", "content", 0, "text"], provider=self.spec.name)


def _get(value: Any, path: Sequence[str | int]) -> Any:
    for step in path:
        try:
            value = value[step]
        except (KeyError, IndexError, TypeError):
            return None
    return value


def _has_text(reply: Any) -> bool:
    return isinstance(_get(reply, ["choices", 0, "message", "content"]), str)


__all__ = ["AnthropicMessages", "CohereChat", "GeminiGenerateContent", "OllamaChat", "OpenAIChat"]
