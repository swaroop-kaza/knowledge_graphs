"""Build a registered technique and call it through its own role's interface.

A benchmark task needs one shape of output (for ``entity_spans``: typed
character spans of the input text). Each registry role already has one
interface, so this module only adapts between the two; the technique's model is
loaded by the technique itself.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, cast, get_args, get_type_hints

from pydantic import BaseModel

from knowledge_graphs.capabilities.evaluation_metrics.accuracy_metrics import TypedSpan
from knowledge_graphs.core import discover
from knowledge_graphs.core.registry import VariantSpec
from knowledge_graphs.domain.claim import DocumentRef
from knowledge_graphs.domain.models import SourceRecord
from knowledge_graphs.runtime.model_contracts import (
    LocalModel,
    ModelNotAvailable,
    local_snapshot,
    requirement_repo,
)

SpanPredictor = Callable[[str], list[TypedSpan]]
ENTITY_SPAN_ROLES = ("mention_detector", "extractor")


@dataclass(frozen=True)
class TechniqueCheck:
    """What a dry run found for one technique: its models' revisions, or what is missing."""

    name: str
    models: dict[str, str] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)


def variant_for(name: str, task: str) -> VariantSpec:
    """The registered variant ``name``, if it can run ``task``."""

    variant = discover().get(name)
    if task == "entity_spans" and (variant.capability != "entity_extraction" or variant.role not in ENTITY_SPAN_ROLES):
        raise ValueError(
            f"{name} is a {variant.capability} {variant.role}; entity_spans needs an entity_extraction "
            f"variant with role {' or '.join(ENTITY_SPAN_ROLES)}"
        )
    return variant


def check_technique(name: str, task: str) -> TechniqueCheck:
    """Resolve ``name`` in the registry and find each model it requires in the local cache."""

    try:
        variant = variant_for(name, task)
    except (KeyError, ValueError) as exc:
        return TechniqueCheck(name, problems=[str(exc.args[0])])
    models: dict[str, str] = {}
    problems: list[str] = []
    for requirement in variant.requires:
        repo = requirement_repo(requirement)
        if repo is None:
            continue
        try:
            models[repo] = local_snapshot(repo).name
        except ModelNotAvailable as exc:
            problems.append(str(exc))
    return TechniqueCheck(name, models, problems)


def build_span_predictor(name: str, config: Mapping[str, Any]) -> SpanPredictor:
    """``text -> [(start, end, type)]`` for the registered entity technique ``name``."""

    variant = variant_for(name, "entity_spans")
    if variant.role == "mention_detector":
        detector = variant.factory(_model_for(variant), **config)

        def detect(text: str) -> list[TypedSpan]:
            document = DocumentRef.from_source(SourceRecord.from_text(text))
            mentions = detector.detect(document, text, ())
            return [(m.evidence.span.start, m.evidence.span.end, m.entity_type) for m in mentions]

        return detect

    extractor = _construct(variant, config)

    def extract(text: str) -> list[TypedSpan]:
        batch = extractor.extract(SourceRecord.from_text(text))
        return [
            (int(evidence.location["start"]), int(evidence.location["end"]), entity.entity_type)
            for entity in batch.entities
            for evidence in entity.evidence
            if evidence.location.get("kind") == "span"
        ]

    return extract


def _model_for(variant: VariantSpec) -> LocalModel:
    repos = [repo for repo in map(requirement_repo, variant.requires) if repo]
    backend = getattr(variant.factory, "artifact_backend", None)
    if len(repos) != 1 or backend is None:
        raise ValueError(f"{variant.name} must require exactly one model and declare its artifact_backend")
    return LocalModel.resolve(repos[0], backend=backend)


def _construct(variant: VariantSpec, config: Mapping[str, Any]) -> Any:
    """``factory(Config(**config))`` when the factory takes a pydantic ``config``, else ``factory(**config)``."""

    hint = get_type_hints(variant.factory.__init__).get("config")
    for candidate in (hint, *get_args(hint)):
        if isinstance(candidate, type) and issubclass(candidate, BaseModel):
            return variant.factory(cast(type[BaseModel], candidate).model_validate(dict(config)))
    return variant.factory(**config)


__all__ = ["ENTITY_SPAN_ROLES", "SpanPredictor", "TechniqueCheck", "build_span_predictor", "check_technique", "variant_for"]
