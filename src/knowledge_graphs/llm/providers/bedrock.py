"""AWS Bedrock through the Converse API (``boto3``): one request shape for every Bedrock model."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from ..config import deep_merge
from ..registry import provider_implementation
from ..types import LLMError, Message, ProviderUnavailable
from .base import ProviderImplementation, default_transport, split_system


@provider_implementation("bedrock_converse")
class BedrockConverse(ProviderImplementation):
    """``bedrock-runtime.converse``. Credentials and region come from the usual AWS configuration.

    An injected ``transport`` receives ``("bedrock:converse", request, {}, timeout)``
    instead of calling AWS, so the request can be tested offline.
    """

    def complete(
        self,
        model: str,
        messages: Sequence[Message],
        params: Mapping[str, Any],
        *,
        template_kwargs: Mapping[str, Any] | None = None,
    ) -> str:
        system, turns = split_system(messages)
        request: dict[str, Any] = {
            "modelId": model,
            "messages": [{"role": m.role, "content": [{"text": m.content}]} for m in turns],
        }
        if system:
            request["system"] = [{"text": system}]
        request = deep_merge(request, params)
        if self.transport is not default_transport:
            reply = self.transport("bedrock:converse", request, {}, float(self.connection.get("timeout_seconds", 120)))
        else:
            try:
                import boto3
            except ImportError as exc:
                raise ProviderUnavailable("bedrock: install boto3 and configure AWS credentials") from exc
            client = boto3.client("bedrock-runtime", region_name=self.connection.get("region"))
            reply = client.converse(**request)
        try:
            blocks = reply["output"]["message"]["content"]
        except (KeyError, TypeError):
            raise LLMError(f"bedrock: unexpected response shape: {str(reply)[:300]}") from None
        texts = [block["text"] for block in blocks if isinstance(block, dict) and "text" in block]
        if not texts:
            raise LLMError(f"bedrock: reply has no text (stopReason={reply.get('stopReason')!r})")
        return "".join(texts)


__all__ = ["BedrockConverse"]
