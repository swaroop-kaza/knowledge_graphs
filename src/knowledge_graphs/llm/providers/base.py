"""What every provider implementation does: turn chat messages + native parameters into one reply."""

from __future__ import annotations

import os
import urllib.error
from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from knowledge_graphs.common.http import HTTPError, post_json

from ..specs import ProviderSpec
from ..types import LLMError, Message, OutputError, ProviderUnavailable

#: ``(url, payload, headers, timeout) -> decoded JSON``; inject one to test without a network.
Transport = Callable[[str, dict[str, Any], dict[str, str], float], Any]


def default_transport(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: float) -> Any:
    return post_json(url, payload, headers=headers, timeout=timeout)


def set_path(target: dict[str, Any], dotted: str, value: Any) -> None:
    """``set_path(d, "options.top_k", 20)`` -> ``d["options"]["top_k"] = 20``."""
    *parents, leaf = dotted.split(".")
    node = target
    for part in parents:
        node = node.setdefault(part, {})
    node[leaf] = value


class ProviderImplementation(ABC):
    """One way of calling a model. Subclasses register with ``@provider_implementation``."""

    implementation_name = ""

    def __init__(self, spec: ProviderSpec, connection: Mapping[str, Any], *, transport: Transport | None = None) -> None:
        self.spec = spec
        self.connection = dict(connection)
        self.transport = transport or default_transport

    @abstractmethod
    def complete(
        self,
        model: str,
        messages: Sequence[Message],
        params: Mapping[str, Any],
        *,
        template_kwargs: Mapping[str, Any] | None = None,
    ) -> str:
        """Return the text of one completion. ``params`` are already in the provider's own spelling."""


class HTTPProvider(ProviderImplementation):
    """Shared plumbing for providers reached over HTTP: base URL, API key header, timeout."""

    def base_url(self) -> str:
        url = str(self.connection.get("base_url") or "")
        if not url:
            raise ProviderUnavailable(f"{self.spec.name}: no base_url configured")
        return url.rstrip("/")

    def headers(self) -> dict[str, str]:
        headers = {str(k): str(v) for k, v in dict(self.connection.get("headers") or {}).items()}
        env = self.connection.get("api_key_env")
        if not env:
            return headers
        key = os.environ.get(str(env), "")
        if not key:
            if self.connection.get("api_key_required", True):
                raise ProviderUnavailable(f"{self.spec.name}: set the {env} environment variable to an API key")
            return headers
        header = str(self.connection.get("auth_header", "Authorization"))
        scheme = str(self.connection.get("auth_scheme", "Bearer"))
        headers[header] = f"{scheme} {key}".strip()
        return headers

    def post(self, url: str, payload: dict[str, Any]) -> Any:
        timeout = float(self.connection.get("timeout_seconds", 120))
        try:
            return self.transport(url, payload, self.headers(), timeout)
        except HTTPError as exc:
            raise self._explain(exc, payload) from exc
        except (urllib.error.URLError, ConnectionError) as exc:
            reason = getattr(exc, "reason", exc)
            start = "`ollama serve`" if self.spec.name == "ollama" else "the server"
            raise ProviderUnavailable(
                f"{self.spec.name}: cannot reach {url} ({reason}). Fix: start {start}, or set base_url"
            ) from exc

    def _explain(self, exc: HTTPError, payload: Mapping[str, Any]) -> LLMError:
        """Turn the HTTP errors people actually hit into one line that says what to do."""

        model = str(payload.get("model") or "")
        if exc.status == 404 and model and "not found" in exc.body.lower():
            fix = f"`ollama pull {model}`" if self.spec.name == "ollama" else "use a model id this provider serves"
            return ProviderUnavailable(f"{self.spec.name}: model {model!r} is not available. Fix: {fix}")
        if exc.status in {401, 403}:
            env = self.connection.get("api_key_env") or "the API key variable"
            return ProviderUnavailable(f"{self.spec.name}: the API key was refused (HTTP {exc.status}). Fix: check {env}")
        if exc.status == 429:
            return ProviderUnavailable(f"{self.spec.name}: rate limited (HTTP 429). Fix: wait, or lower the request rate")
        if "token repeat limit" in exc.body:  # Ollama stops a model that repeats itself; that is a bad answer, not a bad server
            return OutputError(f"{self.spec.name}: {model} kept repeating itself and was stopped")
        return LLMError(f"{self.spec.name}: {exc}")


def first_text(value: Any, path: Sequence[str | int], *, provider: str) -> str:
    """Follow ``path`` into a decoded response and return the text there."""
    node = value
    for step in path:
        try:
            node = node[step]
        except (KeyError, IndexError, TypeError):
            raise LLMError(f"{provider}: unexpected response shape (no {list(path)}): {str(value)[:300]}") from None
    if not isinstance(node, str):
        raise LLMError(f"{provider}: expected text at {list(path)}, got {type(node).__name__}")
    return node


def split_system(messages: Sequence[Message]) -> tuple[str, list[Message]]:
    """System text (joined) and the remaining turns, for APIs that take the system prompt separately."""
    system = "\n\n".join(m.content for m in messages if m.role == "system")
    return system, [m for m in messages if m.role != "system"]


def stop_list(value: Any) -> list[str]:
    if value is None:
        return []
    return [value] if isinstance(value, str) else [str(item) for item in value]


__all__ = [
    "HTTPProvider",
    "ProviderImplementation",
    "Transport",
    "default_transport",
    "first_text",
    "set_path",
    "split_system",
    "stop_list",
]
