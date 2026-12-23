"""``LLM``: ask any model, through any provider, one single-answer prompt at a time."""

from __future__ import annotations

import logging
import os
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from knowledge_graphs.runtime.services import DEFAULT_OLLAMA_MODEL

from .config import check_params, deep_merge, search_path
from .prompts import PromptSpec, load_prompt
from .providers.base import ProviderImplementation, Transport, set_path, stop_list
from .registry import get_implementation
from .specs import ModelProfile, ProviderSpec, load_provider_spec, profile_for
from .types import Answer, CallPlan, ConfigError, Message, OutputError, UnlistedLabel

log = logging.getLogger(__name__)

#: Reasoning text is never part of the answer, whatever the model family.
ALWAYS_STRIP = (r"<think>.*?(?:</think>|$)",)


class LLMConfig(BaseModel):
    """The YAML/JSON form of an :class:`LLM` (``llm:`` blocks in pipeline configs)."""

    model_config = ConfigDict(extra="forbid")

    provider: str = "ollama"
    model: str = DEFAULT_OLLAMA_MODEL
    base_url: str | None = None
    family: str | None = Field(default=None, description="force a model family instead of matching the model id")
    prompt_family: str | None = Field(default=None, description="use this family's prompts, keeping the model's own settings")
    sampling: dict[str, Any] = Field(default_factory=dict)
    connection: dict[str, Any] = Field(default_factory=dict)
    config_dirs: list[str] = Field(default_factory=list)
    strict_params: bool = False


class LLM:
    """A model reached through a provider, prompted the way its family needs.

    >>> llm = LLM("ollama", "qwen3:1.7b")                       # doctest: +SKIP
    >>> llm.ask("relation_type", text="Ada works at Acme.", source="Ada",
    ...         target="Acme", relation_types=["WORKS_AT", "OWNS"]).value   # doctest: +SKIP
    'WORKS_AT'

    Sampling parameters are resolved from (lowest to highest precedence):
    provider ``defaults`` < model-family ``sampling`` < prompt ``sampling`` <
    prompt ``providers.<provider>.sampling`` < model-family
    ``providers.<provider>.sampling`` < ``LLM(sampling=...)`` < per-call
    ``sampling`` < model-family ``force``. Then parameters the model family
    rejects are removed, mutually exclusive ones are reduced to the first, and
    the rest are spelled the provider's way; whatever the provider cannot take
    is dropped and listed in ``Answer.dropped_params``.
    """

    def __init__(
        self,
        provider: str = "ollama",
        model: str | None = None,
        *,
        base_url: str | None = None,
        family: str | None = None,
        prompt_family: str | None = None,
        sampling: Mapping[str, Any] | None = None,
        connection: Mapping[str, Any] | None = None,
        config_dirs: Sequence[str | Path] = (),
        strict_params: bool = False,
        transport: Transport | None = None,
        implementation: ProviderImplementation | None = None,
    ) -> None:
        self.roots = search_path(config_dirs)
        self.spec: ProviderSpec = load_provider_spec(provider, self.roots)
        resolved = dict(self.spec.connection)
        env_name = resolved.get("base_url_env")
        if env_name and os.environ.get(str(env_name)):
            resolved["base_url"] = os.environ[str(env_name)]
        resolved.update(dict(connection or {}))
        if base_url:
            resolved["base_url"] = base_url
        self.connection = resolved
        self.model = str(model or resolved.get("default_model") or "")
        if not self.model:
            raise ConfigError(f"{provider}: pass a model (the provider YAML has no default_model)")
        self.profile: ModelProfile = profile_for(self.model, self.roots, family=family)
        self.prompt_family = prompt_family or self.profile.family
        self.sampling = check_params("LLM(sampling=...)", sampling)
        self.strict_params = strict_params
        self.implementation = implementation or get_implementation(self.spec.implementation)(
            self.spec, resolved, transport=transport
        )

    @classmethod
    def from_config(
        cls,
        config: LLMConfig | Mapping[str, Any],
        *,
        transport: Transport | None = None,
        implementation: ProviderImplementation | None = None,
    ) -> LLM:
        config = config if isinstance(config, LLMConfig) else LLMConfig.model_validate(config)
        return cls(
            config.provider,
            config.model,
            base_url=config.base_url,
            family=config.family,
            prompt_family=config.prompt_family,
            sampling=config.sampling,
            connection=config.connection,
            config_dirs=config.config_dirs,
            strict_params=config.strict_params,
            transport=transport,
            implementation=implementation,
        )

    @property
    def provider(self) -> str:
        return self.spec.name

    def describe(self) -> dict[str, str]:
        """Provider/model/family, for run metadata."""
        return {"llm_provider": self.provider, "llm_model": self.model, "llm_family": self.profile.family}

    # ------------------------------------------------------------------ public calls
    def plan(self, task: str, /, *, sampling: Mapping[str, Any] | None = None, **variables: Any) -> CallPlan:
        """What :meth:`ask` would send, without sending it."""
        prompt = self.prompt(task)
        conversation = list(prompt.render(variables))
        params, native, _emulated, dropped = self._resolve(prompt, sampling)
        return CallPlan(
            provider=self.provider,
            model=self.model,
            family=self.profile.family,
            prompt=prompt.ref,
            messages=self._adapt(conversation),
            params=params,
            native_params=native,
            dropped_params=dropped,
        )

    def ask(self, task: str, /, *, sampling: Mapping[str, Any] | None = None, **variables: Any) -> Answer:
        """Run prompt ``task`` and return its single answer (retrying a malformed reply)."""
        prompt = self.prompt(task)
        conversation = list(prompt.render(variables))
        params, native, emulated, dropped = self._resolve(prompt, sampling)
        strip = (*ALWAYS_STRIP, *self.profile.strip)
        last_error: OutputError | None = None
        unlisted: str | None = None
        raw = ""

        def answer(value: str | float | bool | None, attempt: int) -> Answer:
            return Answer(
                value=value,
                raw=raw,
                task=task,
                prompt=prompt.ref,
                provider=self.provider,
                model=self.model,
                family=self.profile.family,
                params=params,
                dropped_params=dropped,
                attempts=attempt,
                unlisted=unlisted,
            )

        for attempt in range(1, prompt.attempts + 1):
            started = time.perf_counter()
            raw = self._complete(conversation, native, emulated)
            seconds = round(time.perf_counter() - started, 3)
            try:
                value = prompt.parse(raw, variables, strip=strip, answer_line=self.profile.answer_line)
            except OutputError as exc:
                last_error = exc
                if isinstance(exc, UnlistedLabel):
                    unlisted = exc.name
                if attempt == prompt.attempts and unlisted is not None and prompt.output.unlisted == "none":
                    return answer(None, attempt)
                log.debug(
                    "%s attempt %d unparseable after %.2fs: %r",
                    prompt.ref, attempt, seconds, raw[:120],
                    extra={"event": "llm_unparseable", "provider": self.provider, "model": self.model},
                )
                conversation += [Message("assistant", raw), Message("user", prompt.retry(variables))]
                continue
            log.debug(
                "%s -> %r in %.2fs",
                prompt.ref, value if not isinstance(value, str) else value[:120], seconds,
                extra={
                    "event": "llm_answer", "provider": self.provider, "model": self.model,
                    "attempt": attempt, "seconds": seconds,
                },
            )
            unlisted = None
            return answer(value, attempt)
        raise OutputError(
            f"{prompt.ref} via {self.provider}/{self.model}: no single valid answer after "
            f"{prompt.attempts} attempt(s): {last_error}; last reply {raw[:200]!r}"
        )

    def generate(self, messages: Sequence[Message], *, sampling: Mapping[str, Any] | None = None) -> str:
        """One completion for hand-built messages (no prompt YAML), adapted to the model family."""
        _params, native, emulated, _dropped = self._resolve(None, sampling)
        return self._complete(list(messages), native, emulated)

    def prompt(self, task: str) -> PromptSpec:
        return load_prompt(task, [self.prompt_family], self.roots)

    # ------------------------------------------------------------------ internals
    def _complete(self, conversation: list[Message], native: dict[str, Any], emulated: dict[str, Any]) -> str:
        extras = self.profile.for_provider(self.provider)
        raw = self.implementation.complete(
            self.model,
            self._adapt(conversation),
            native,
            template_kwargs=extras.get("chat_template_kwargs") or {},
        )
        for stop in stop_list(emulated.get("stop")):
            if stop and stop in raw:
                raw = raw[: raw.index(stop)]
        return raw

    def _adapt(self, conversation: Sequence[Message]) -> tuple[Message, ...]:
        """Apply the family's prompting rules: fold the system prompt into the user turn, add thinking switches."""
        messages = list(conversation)
        if not self.profile.system_role:
            system = "\n\n".join(m.content for m in messages if m.role == "system")
            messages = [m for m in messages if m.role != "system"]
            if system:
                index = next((i for i, m in enumerate(messages) if m.role == "user"), None)
                if index is None:
                    messages.insert(0, Message("user", system))
                else:
                    messages[index] = Message("user", f"{system}\n\n{messages[index].content}")
        if self.profile.user_suffix:
            index = max(i for i, m in enumerate(messages) if m.role == "user")
            messages[index] = Message("user", messages[index].content + self.profile.user_suffix)
        return tuple(messages)

    def _resolve(
        self, prompt: PromptSpec | None, sampling: Mapping[str, Any] | None
    ) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], tuple[str, ...]]:
        provider_extras = self.profile.for_provider(self.provider)
        layers: list[Mapping[str, Any]] = [self.spec.defaults, self.profile.sampling]
        if prompt is not None:
            layers += [prompt.sampling, prompt.providers.get(self.provider, {}).get("sampling", {})]
        layers += [
            provider_extras.get("sampling", {}),
            self.sampling,
            check_params("sampling=", sampling),
            self.profile.force,
        ]
        params: dict[str, Any] = {}
        for layer in layers:
            for name, value in layer.items():
                if value is None:
                    params.pop(name, None)
                else:
                    params[name] = value
        dropped: list[str] = []
        for name in self.profile.unsupported:
            if params.pop(name, None) is not None:
                dropped.append(name)
                log.debug("%s rejects %s; dropped", self.profile.family, name)
        for group in self.profile.exclusive:
            present = [name for name in group if name in params]
            for name in present[1:]:
                params.pop(name)
                dropped.append(name)
                log.debug("%s: %s is exclusive with %s; dropped", self.profile.family, name, present[0])
        for name, (low, high) in self.spec.ranges.items():
            value = params.get(name)
            if isinstance(value, int | float) and not low <= value <= high:
                raise ConfigError(f"{self.provider}: {name}={value} is outside [{low}, {high}]")
        native: dict[str, Any] = {}
        emulated: dict[str, Any] = {}
        for name, value in params.items():
            if name in self.spec.parameters:
                set_path(native, self.spec.parameters[name], value)
            elif name in self.spec.emulated:
                emulated[name] = value
            else:
                dropped.append(name)
                if self.strict_params:
                    raise ConfigError(f"{self.provider} has no {name!r} parameter (strict_params is on)")
                log.debug("%s has no %s parameter; dropped", self.provider, name)
        native = deep_merge(deep_merge(native, self.spec.fixed), provider_extras.get("fixed") or {})
        return params, native, emulated, tuple(dict.fromkeys(dropped))


__all__ = ["ALWAYS_STRIP", "LLM", "LLMConfig"]
