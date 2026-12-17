"""Provider specs and model-family profiles, loaded from YAML.

* ``providers/<name>.yaml`` – one per provider: which implementation runs it,
  how to connect, and how each canonical sampling parameter is spelled in that
  API (``top_k`` is ``options.top_k`` for Ollama, ``generationConfig.topK`` for
  Gemini, ``k`` for Cohere, and absent for OpenAI).
* ``models/<family>.yaml`` – one per model family: how to recognise its model
  ids and how it must be prompted (system role, thinking control, recommended
  sampling, parameters it rejects, per-provider extras).
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import Any

from .config import check_params, find_file, iter_files, load_yaml
from .types import CANONICAL_PARAMS, ConfigError


@dataclass(frozen=True)
class ProviderSpec:
    """How to call one provider's API."""

    name: str
    implementation: str
    description: str = ""
    connection: dict[str, Any] = field(default_factory=dict)
    parameters: dict[str, str] = field(default_factory=dict)
    fixed: dict[str, Any] = field(default_factory=dict)
    defaults: dict[str, Any] = field(default_factory=dict)
    ranges: dict[str, tuple[float, float]] = field(default_factory=dict)
    emulated: tuple[str, ...] = ()

    @classmethod
    def from_mapping(cls, payload: Mapping[str, Any], *, where: str) -> ProviderSpec:
        name = str(payload.get("provider") or "")
        implementation = str(payload.get("implementation") or "")
        if not name or not implementation:
            raise ConfigError(f"{where}: 'provider' and 'implementation' are required")
        parameters = {str(k): str(v) for k, v in dict(payload.get("parameters") or {}).items()}
        emulated = tuple(str(item) for item in payload.get("emulated") or ())
        unknown = sorted((set(parameters) | set(emulated)) - set(CANONICAL_PARAMS))
        if unknown:
            raise ConfigError(f"{where}: unknown canonical parameter(s) {unknown}")
        overlap = sorted(set(parameters) & set(emulated))
        if overlap:
            raise ConfigError(f"{where}: {overlap} cannot be both native and emulated")
        ranges: dict[str, tuple[float, float]] = {}
        for key, bounds in dict(payload.get("ranges") or {}).items():
            if not isinstance(bounds, Sequence) or len(bounds) != 2:
                raise ConfigError(f"{where}: range for {key!r} must be [low, high]")
            ranges[str(key)] = (float(bounds[0]), float(bounds[1]))
        return cls(
            name=name,
            implementation=implementation,
            description=str(payload.get("description") or ""),
            connection=dict(payload.get("connection") or {}),
            parameters=parameters,
            fixed=dict(payload.get("fixed") or {}),
            defaults=check_params(f"{where} defaults", payload.get("defaults")),
            ranges=ranges,
            emulated=emulated,
        )


@dataclass(frozen=True)
class ModelProfile:
    """How one model family must be prompted, whatever the provider."""

    family: str
    description: str = ""
    match: tuple[str, ...] = ()
    priority: int = 0
    system_role: bool = True
    user_suffix: str = ""
    strip: tuple[str, ...] = ()
    answer_line: str = "first"
    sampling: dict[str, Any] = field(default_factory=dict)
    force: dict[str, Any] = field(default_factory=dict)
    unsupported: tuple[str, ...] = ()
    exclusive: tuple[tuple[str, ...], ...] = ()
    providers: dict[str, dict[str, Any]] = field(default_factory=dict)

    @classmethod
    def from_mapping(cls, payload: Mapping[str, Any], *, where: str) -> ModelProfile:
        family = str(payload.get("family") or "")
        if not family:
            raise ConfigError(f"{where}: 'family' is required")
        answer_line = str(payload.get("answer_line") or "first")
        if answer_line not in {"first", "last"}:
            raise ConfigError(f"{where}: answer_line must be 'first' or 'last'")
        thinking = dict(payload.get("thinking") or {})
        unsupported = tuple(str(item) for item in payload.get("unsupported") or ())
        exclusive = tuple(tuple(str(name) for name in group) for group in payload.get("exclusive") or ())
        unknown = sorted((set(unsupported) | {n for g in exclusive for n in g}) - set(CANONICAL_PARAMS))
        if unknown:
            raise ConfigError(f"{where}: unknown canonical parameter(s) {unknown}")
        providers: dict[str, dict[str, Any]] = {}
        for provider, extra in dict(payload.get("providers") or {}).items():
            extra = dict(extra or {})
            bad = sorted(set(extra) - {"sampling", "fixed", "chat_template_kwargs"})
            if bad:
                raise ConfigError(f"{where}: providers.{provider} has unknown key(s) {bad}")
            if "sampling" in extra:
                extra["sampling"] = check_params(f"{where} providers.{provider}.sampling", extra["sampling"])
            providers[str(provider)] = extra
        return cls(
            family=family,
            description=str(payload.get("description") or ""),
            match=tuple(str(item) for item in payload.get("match") or ()),
            priority=int(payload.get("priority") or 0),
            system_role=bool(payload.get("system_role", True)),
            user_suffix=str(thinking.get("user_suffix") or ""),
            strip=tuple(str(item) for item in thinking.get("strip") or ()),
            answer_line=answer_line,
            sampling=check_params(f"{where} sampling", payload.get("sampling")),
            force=check_params(f"{where} force", payload.get("force")),
            unsupported=unsupported,
            exclusive=exclusive,
            providers=providers,
        )

    def matches(self, model_id: str) -> bool:
        return any(re.search(pattern, model_id.lower()) for pattern in self.match)

    def for_provider(self, provider: str) -> dict[str, Any]:
        return self.providers.get(provider, {})


def load_provider_spec(name: str, roots: Sequence[Traversable | Path]) -> ProviderSpec:
    path = find_file(roots, "providers", f"{name}.yaml")
    if path is None:
        raise ConfigError(
            f"no provider named {name!r}; add providers/{name}.yaml to a config directory "
            f"(known: {', '.join(provider_names(roots))})"
        )
    spec = ProviderSpec.from_mapping(load_yaml(path), where=str(path))
    if spec.name != name:
        raise ConfigError(f"{path}: file is named {name!r} but declares provider {spec.name!r}")
    return spec


def provider_names(roots: Sequence[Traversable | Path]) -> list[str]:
    return [entry.name.removesuffix(".yaml") for entry in iter_files(roots, "providers")]


def model_profiles(roots: Sequence[Traversable | Path]) -> list[ModelProfile]:
    """Every model-family profile, highest priority first."""
    profiles = [
        ModelProfile.from_mapping(load_yaml(entry), where=str(entry))
        for entry in iter_files(roots, "models")
    ]
    return sorted(profiles, key=lambda profile: (-profile.priority, profile.family))


def profile_for(model_id: str, roots: Sequence[Traversable | Path], *, family: str | None = None) -> ModelProfile:
    """The profile whose ``match`` patterns fit ``model_id`` (or the named ``family``); else ``default``."""
    profiles = model_profiles(roots)
    if family is not None:
        for profile in profiles:
            if profile.family == family:
                return profile
        raise ConfigError(f"no model family named {family!r}")
    for profile in profiles:
        if profile.family != "default" and profile.matches(model_id):
            return profile
    for profile in profiles:
        if profile.family == "default":
            return profile
    raise ConfigError("models/default.yaml is missing from every config directory")


__all__ = [
    "ModelProfile",
    "ProviderSpec",
    "load_provider_spec",
    "model_profiles",
    "profile_for",
    "provider_names",
]
