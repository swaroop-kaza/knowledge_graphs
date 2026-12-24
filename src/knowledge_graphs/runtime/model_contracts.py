"""Local model resolution and the output types every model-backed provider shares.

Models load from the local Hugging Face cache by repository id (see
:class:`LocalModel`); nothing downloads during a run. Providers return
:class:`MentionInference` or :class:`RelationInference`, whose offsets must match
the source text exactly.
"""

from __future__ import annotations

import functools
import logging
import os
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, Field, model_validator

from knowledge_graphs.runtime.logs import step

log = logging.getLogger(__name__)


class ModelProviderError(RuntimeError):
    """Base exception for mandatory model provider failures."""


class ModelNotAvailable(ModelProviderError):
    """A model is not on this machine; the message says how to get it."""


class OfflineArtifactError(ModelProviderError):
    """Raised when a local model artifact is absent or inconsistent."""


class ProviderOutputError(ModelProviderError):
    """Raised when a provider returns invalid or ungrounded output."""


class MandatoryProviderError(ModelProviderError):
    """Raised after every mandatory provider ran and at least one failed."""

    def __init__(self, stage: str, failures: Mapping[str, BaseException]) -> None:
        self.stage = stage
        self.failures = dict(failures)
        detail = "; ".join(
            f"{name}: {type(error).__name__}: {error}"
            for name, error in sorted(self.failures.items())
        )
        super().__init__(f"mandatory {stage} providers failed: {detail}")


class LocalModel(BaseModel):
    """A Hugging Face model already in the local cache, ready to load from disk.

    ``LocalModel.resolve("dslim/bert-base-NER")`` finds the cached snapshot and
    never downloads; a model that is not cached fails with the command that
    fetches it. Loading from the snapshot directory keeps runs offline and
    records exactly which revision produced the output.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(min_length=1)
    repo_id: str = Field(min_length=1)
    revision: str = Field(min_length=1)
    backend: str = Field(min_length=1)
    device: str = Field(min_length=1)
    local_path: Path

    @classmethod
    def resolve(
        cls,
        repo_id: str,
        *,
        backend: str,
        name: str | None = None,
        device: str | None = None,
    ) -> LocalModel:
        path = local_snapshot(repo_id)
        return cls(
            name=name or repo_id,
            repo_id=repo_id,
            revision=path.name,
            backend=backend,
            device=device or default_device(),
            local_path=path,
        )

    @property
    def model_version(self) -> str:
        return f"{self.repo_id}@{self.revision}"


def local_snapshot(repo_id: str) -> Path:
    """The cached snapshot directory of ``repo_id``; never downloads."""

    enforce_offline_model_environment()
    try:
        from huggingface_hub import snapshot_download
        from huggingface_hub.errors import LocalEntryNotFoundError
    except ImportError as exc:  # pragma: no cover - huggingface_hub is a dependency
        raise ModelNotAvailable("huggingface_hub is not installed. Fix: `pip install -e .`") from exc
    try:
        return Path(snapshot_download(repo_id, local_files_only=True)).resolve()
    except LocalEntryNotFoundError as exc:
        # Snapshots fetched by pinned revision have no ``refs/main`` pointer; use what is on disk.
        snapshots = huggingface_cache_root() / ("models--" + repo_id.replace("/", "--")) / "snapshots"
        candidates = sorted(
            (path for path in snapshots.glob("*") if path.is_dir()),
            key=lambda path: path.stat().st_mtime,
        )
        if candidates:
            return candidates[-1].resolve()
        raise ModelNotAvailable(
            f"{repo_id} is not in the Hugging Face cache ({huggingface_cache_root()}). "
            f"Fix: `hf download {repo_id}`"
        ) from exc


def requirement_repo(requirement: str) -> str | None:
    """The Hugging Face repo a variant's ``requires`` entry names, or ``None`` for anything else.

    ``hf:<repo>`` is a Hub model and ``spacy:<package>`` a spaCy pipeline, which
    the Hub publishes as ``spacy/<package>``. Other entries (``ollama``, ``neo4j``)
    are services, not cached models.
    """

    kind, _, name = requirement.partition(":")
    if not name:
        return None
    return {"hf": name, "spacy": f"spacy/{name}"}.get(kind)


def local_model_path(name_or_path: str) -> str:
    """A local directory as given, else the cached snapshot of a Hub id (never downloads)."""

    path = Path(name_or_path).expanduser()
    return str(path.resolve()) if path.is_dir() else str(local_snapshot(name_or_path))


def default_device() -> str:
    """``mps`` on Apple silicon, ``cuda`` with an NVIDIA GPU, else ``cpu``."""

    try:
        import torch
    except ImportError:  # pragma: no cover - torch is a dependency
        return "cpu"
    if torch.backends.mps.is_available():
        return "mps"
    return "cuda" if torch.cuda.is_available() else "cpu"


class ModelProviderConfig(BaseModel):
    """Immutable provenance and threshold policy for one model provider (mentions or relations)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    extractor: str = Field(min_length=1)
    provider: str = Field(min_length=1)
    model_version: str = Field(min_length=1)
    configuration_id: str = Field(min_length=1)
    minimum_confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class ProviderAgreement(BaseModel):
    """Agreement evidence retained for one conservative ensemble item."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    item_key: str = Field(min_length=1)
    agreeing_providers: tuple[str, ...] = Field(min_length=1)
    total_mandatory_providers: int = Field(gt=0)
    ratio: float = Field(ge=0.0, le=1.0)
    participating_providers: tuple[str, ...] = ()
    selected_type: str | None = None
    provider_types: dict[str, str] = Field(default_factory=dict)
    provider_confidences: dict[str, float] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _ratio_matches_counts(self) -> ProviderAgreement:
        expected = len(self.agreeing_providers) / self.total_mandatory_providers
        if abs(expected - self.ratio) > 1e-12:
            raise ValueError("agreement ratio must match provider counts")
        participants = self.participating_providers or self.agreeing_providers
        if len(participants) != len(set(participants)):
            raise ValueError("participating provider IDs must be unique")
        if not set(self.agreeing_providers) <= set(participants):
            raise ValueError("agreeing providers must have participated")
        if self.selected_type is None:
            if self.provider_types or self.provider_confidences:
                raise ValueError(
                    "provider type votes require a selected mention type"
                )
            return self
        if not self.selected_type.strip():
            raise ValueError("selected mention type must not be blank")
        if set(self.provider_types) != set(participants):
            raise ValueError("provider type votes must cover every participant")
        if set(self.provider_confidences) != set(participants):
            raise ValueError(
                "provider type confidences must cover every participant"
            )
        selected = self.selected_type.casefold()
        expected_agreeing = {
            provider_id
            for provider_id, entity_type in self.provider_types.items()
            if entity_type.casefold() == selected
        }
        if expected_agreeing != set(self.agreeing_providers):
            raise ValueError(
                "agreeing providers must be exactly the selected-type voters"
            )
        if any(
            confidence < 0.0 or confidence > 1.0
            for confidence in self.provider_confidences.values()
        ):
            raise ValueError("provider type confidences must be in [0, 1]")
        return self


class ExactSpanOutput(BaseModel):
    """An exact end-exclusive span required in structured model output."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    start: int = Field(ge=0)
    end: int = Field(gt=0)
    text: str = Field(min_length=1)

    @model_validator(mode="after")
    def _valid_width(self) -> ExactSpanOutput:
        if self.end <= self.start:
            raise ValueError("span end must be greater than start")
        if self.end - self.start != len(self.text):
            raise ValueError("span width must equal the text's Unicode code-point length")
        return self

    def is_exact_in(self, text: str) -> bool:
        return self.end <= len(text) and text[self.start : self.end] == self.text


class MentionInference(BaseModel):
    """Backend-neutral token-classification output."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    start: int = Field(ge=0)
    end: int = Field(gt=0)
    text: str = Field(min_length=1)
    entity_type: str = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)

    @model_validator(mode="after")
    def _valid_width(self) -> MentionInference:
        if self.end <= self.start:
            raise ValueError("mention end must be greater than start")
        if self.end - self.start != len(self.text):
            raise ValueError("mention offsets must have the same width as mention text")
        return self


class RelationInference(BaseModel):
    """Backend-neutral relation output with exact argument spans."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    subject_span: ExactSpanOutput
    predicate: str = Field(min_length=1, pattern=r"^[a-z][a-z0-9_]*$")
    object_span: ExactSpanOutput
    confidence: float = Field(ge=0.0, le=1.0)


class MentionInferenceBackend(Protocol):
    """Injectable client used by model-specific mention detectors."""

    def infer(self, text: str) -> tuple[MentionInference, ...]:
        """Run the model on ``text`` and return the mentions it detects."""


class RelationInferenceBackend(Protocol):
    """Injectable client used by model-specific relation extractors."""

    def infer(self, text: str) -> tuple[RelationInference, ...]:
        """Run the model on ``text`` and return the relations it extracts."""


def require_local_directory(path: Path, *, model_name: str) -> None:
    """Hard-fail instead of allowing a model library to interpret a Hub ID."""

    if not path.is_absolute() or not path.is_dir():
        raise ModelNotAvailable(f"{model_name} is not a local directory: {path}")


def enforce_offline_model_environment() -> None:
    """Force supported model libraries into offline mode before importing them."""

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    # huggingface_hub reads the variable once, at import; flip the constant if it is loaded already.
    constants = sys.modules.get("huggingface_hub.constants")
    if constants is not None:
        setattr(constants, "HF_HUB_OFFLINE", True)  # noqa: B010 - the module is untyped here


def huggingface_cache_root() -> Path:
    try:
        from huggingface_hub.constants import HF_HUB_CACHE

        return Path(HF_HUB_CACHE)
    except ImportError:
        explicit = os.environ.get("HF_HUB_CACHE")
        if explicit:
            return Path(explicit)
        return Path.home() / ".cache" / "huggingface" / "hub"


def _display_name(name_or_path: str) -> str:
    """``org/name`` for a path inside the Hugging Face cache, else the value as given."""

    for part in Path(name_or_path).parts:
        if part.startswith("models--"):
            return part.removeprefix("models--").replace("--", "/", 1)
    return name_or_path


@functools.lru_cache(maxsize=8)
def load_sentence_transformer(name_or_path: str, device: str | None = None) -> Any:
    """The one SentenceTransformer loader: cached per process, local files only, and checked on Apple's graphics chip."""

    from sentence_transformers import SentenceTransformer

    from knowledge_graphs.runtime.checked_models import CheckedEncoder

    return _load("embedding model", SentenceTransformer, CheckedEncoder, load_sentence_transformer, name_or_path, device)


@functools.lru_cache(maxsize=8)
def load_cross_encoder(name_or_path: str, device: str | None = None) -> Any:
    """The one CrossEncoder loader: cached per process, local files only, and checked on Apple's graphics chip."""

    from sentence_transformers import CrossEncoder

    from knowledge_graphs.runtime.checked_models import CheckedCrossEncoder

    return _load("cross-encoder", CrossEncoder, CheckedCrossEncoder, load_cross_encoder, name_or_path, device)


def _load(what: str, model: Callable[..., Any], checked: Callable[..., Any], loader: Callable[..., Any],
          name_or_path: str, device: str | None) -> Any:
    device = device or default_device()
    on_chip = device == "mps"
    with step(log, f"load {what}", model=_display_name(name_or_path), device=device):
        enforce_offline_model_environment()
        loaded = model(local_model_path(name_or_path), device="cpu" if on_chip else device, local_files_only=True)
        return checked(loaded, lambda: loader(name_or_path, "cpu")) if on_chip else loaded


__all__ = [
    "ExactSpanOutput",
    "MandatoryProviderError",
    "MentionInference",
    "LocalModel",
    "MentionInferenceBackend",
    "ModelNotAvailable",
    "ModelProviderConfig",
    "ModelProviderError",
    "OfflineArtifactError",
    "ProviderAgreement",
    "ProviderOutputError",
    "RelationInference",
    "RelationInferenceBackend",
    "default_device",
    "enforce_offline_model_environment",
    "load_cross_encoder",
    "load_sentence_transformer",
    "local_model_path",
    "local_snapshot",
    "require_local_directory",
    "requirement_repo",
]


def provider_id(provider: object) -> str:
    """A model provider's stable id: its ``provider_id`` attribute, else its class name."""
    return str(getattr(provider, "provider_id", provider.__class__.__name__))
