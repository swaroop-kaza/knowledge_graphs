"""The one HTTP client (stdlib only): LLM providers, Ollama tooling, entity linkers and web loaders.

No other module opens a URL. :func:`request` is the single place ``urlopen`` is
called; :func:`get_json` and :func:`post_json` are its JSON shorthands.
"""

from __future__ import annotations

import json
import ssl
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


class HTTPError(RuntimeError):
    """A non-2xx response, with the server's own message attached.

    ``retry_after`` is the number of seconds the server asks a client to wait, when it says so.
    """

    def __init__(self, url: str, status: int, body: str, *, retry_after: float | None = None) -> None:
        super().__init__(f"HTTP {status} from {url}: {body[:500]}")
        self.url = url
        self.status = status
        self.body = body
        self.retry_after = retry_after


@dataclass(frozen=True)
class Response:
    """A completed response: the final URL after redirects, its status, content type and body."""

    url: str
    status: int | None
    content_type: str
    charset: str | None
    body: bytes

    def text(self, *, errors: str = "strict") -> str:
        """The body decoded with the charset the server declared, else UTF-8."""

        return self.body.decode(self.charset or "utf-8", errors=errors)

    def json(self) -> Any:
        return json.loads(self.text())


def verified_tls_context() -> ssl.SSLContext:
    """TLS that checks certificates against the certifi trust store (for public web services)."""

    import certifi

    return ssl.create_default_context(cafile=certifi.where())


def request(
    url: str,
    *,
    method: str = "GET",
    params: Mapping[str, Any] | None = None,
    headers: Mapping[str, str] | None = None,
    data: bytes | None = None,
    timeout: float = 60,
    tls_context: ssl.SSLContext | None = None,
) -> Response:
    """Send one request and return the whole response; a non-2xx status raises :class:`HTTPError`.

    ``params`` are URL-encoded onto the query string.
    """

    if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
        raise ValueError(f"only http and https addresses can be requested, not {url!r}")
    target = url
    if params:
        separator = "&" if "?" in target else "?"
        target = f"{target}{separator}{urllib.parse.urlencode(params)}"
    outgoing = urllib.request.Request(target, data=data, headers=dict(headers or {}), method=method)  # noqa: S310 (checked above)
    try:
        with urllib.request.urlopen(outgoing, timeout=timeout, context=tls_context) as response:  # noqa: S310
            return Response(
                url=response.geturl(),
                status=getattr(response, "status", None),
                content_type=response.headers.get("Content-Type", ""),
                charset=response.headers.get_content_charset(),
                body=response.read(),
            )
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        wait = (exc.headers.get("Retry-After") or "") if exc.headers else ""
        raise HTTPError(target, exc.code, body, retry_after=float(wait) if wait.isdigit() else None) from exc


def get_json(url: str, *, headers: Mapping[str, str] | None = None, timeout: float = 60) -> Any:
    """GET ``url`` and return the decoded JSON response."""
    return request(url, headers=headers, timeout=timeout).json()


def post_json(
    url: str,
    payload: object,
    *,
    headers: Mapping[str, str] | None = None,
    timeout: float = 60,
) -> Any:
    """POST ``payload`` as JSON and return the decoded JSON response."""
    return request(
        url,
        method="POST",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **dict(headers or {})},
        timeout=timeout,
    ).json()


__all__ = ["HTTPError", "Response", "get_json", "post_json", "request", "verified_tls_context"]
