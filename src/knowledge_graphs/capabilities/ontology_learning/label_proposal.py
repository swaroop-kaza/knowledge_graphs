"""LLM entity-label proposal for GLiNER extraction, one label per single-answer call."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from knowledge_graphs.core.registry import variant
from knowledge_graphs.llm import LLM, OutputError

LabelReviewStatus = Literal["proposed", "approved", "rejected"]


class LabelProposalSettings(BaseModel):
    """YAML-configurable label proposal and filtering settings."""

    model_config = ConfigDict(extra="forbid")

    allowed_label_count: int = Field(default=8, ge=1, le=50)
    max_calls: int | None = Field(default=None, ge=1, description="entity_label calls; default 2 x allowed_label_count")
    default_confidence: float = Field(default=0.7, ge=0.0, le=1.0, description="the LLM gives no score; this is recorded")
    seed_labels: list[str] = Field(default_factory=list)
    include_patterns: list[str] = Field(default_factory=list)
    exclude_patterns: list[str] = Field(default_factory=lambda: ["^(thing|object|data|text|other|unknown)$"])
    min_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    auto_approve: bool = True


class ProposedEntityLabel(BaseModel):
    """One LLM-proposed candidate label."""

    model_config = ConfigDict(extra="forbid")

    name: str
    description: str = ""
    rationale: str = ""
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)
    status: LabelReviewStatus = "proposed"


class LabelProposalResult(BaseModel):
    """Labels the LLM proposed, and the same labels after review."""

    model_config = ConfigDict(extra="forbid")

    proposed_labels: list[ProposedEntityLabel] = Field(default_factory=list)
    reviewed_labels: list[ProposedEntityLabel] = Field(default_factory=list)
    prompt: str = Field(default="", description="prompt reference, e.g. entity_label@1/qwen3")
    provider: str = ""
    model: str = ""

    @property
    def reviewed_label_names(self) -> list[str]:
        """Return labels approved for GLiNER."""

        return [label.name for label in self.reviewed_labels if label.status == "approved"]


@variant(
    "ontology_learning",
    "llm_ontology_engineering",
    name="llm_label_proposal",
    role="schema",
    kind="llm",
    inputs=('text',),
    requires=('llm',),
    sources=[
        "s7990584ca18",  # semantic-swingers at LLMs4OL 2026 Tasks Flagship, Reuse, and Taxonomy: Retrieval, Fine-Tuning, (2026)
        "sa4d3ade1ceb",  # End-to-End Ontology Learning with Large Language Models (2024)
    ],
)
class LLMLabelProposalExtractor:
    """Ask an LLM (any provider) for one new entity label at a time, then review the set deterministically."""

    name = "llm_label_proposal_extractor"
    technique = "llm_label_proposal"

    def __init__(
        self,
        llm: LLM,
        *,
        settings: LabelProposalSettings | None = None,
    ) -> None:
        self.llm = llm
        self.settings = settings or LabelProposalSettings()

    @classmethod
    def from_yaml(
        cls,
        path: str | Path,
        *,
        llm: LLM,
    ) -> LLMLabelProposalExtractor:
        """Build a label proposal extractor from a YAML file."""

        payload = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        settings_payload = payload.get("label_proposal", payload)
        return cls(llm, settings=LabelProposalSettings.model_validate(settings_payload))

    def propose(self, text: str) -> LabelProposalResult:
        """Propose labels one ``entity_label`` call at a time, then review them."""

        proposed: list[ProposedEntityLabel] = []
        prompt_ref = ""
        calls = self.settings.max_calls or 2 * self.settings.allowed_label_count
        for _ in range(calls):
            try:
                answer = self.llm.ask(
                    "entity_label",
                    text=text,
                    seed_labels=self.settings.seed_labels,
                    proposed=[label.name for label in proposed],
                )
            except OutputError:
                break
            prompt_ref = answer.prompt
            if answer.value is None:
                break
            name = str(answer.value).strip()
            if normalize_label_name(name) in {normalize_label_name(label.name) for label in proposed}:
                break
            proposed.append(ProposedEntityLabel(name=name, confidence=self.settings.default_confidence))
            approved = [label for label in self.review(proposed) if label.status == "approved"]
            if len(approved) >= self.settings.allowed_label_count:
                break
        reviewed = self.review(proposed)
        return LabelProposalResult(
            proposed_labels=proposed,
            reviewed_labels=reviewed,
            prompt=prompt_ref or "entity_label",
            provider=self.llm.provider,
            model=self.llm.model,
        )

    def review(self, labels: list[ProposedEntityLabel]) -> list[ProposedEntityLabel]:
        """Apply deterministic review rules to proposed labels."""

        reviewed: list[ProposedEntityLabel] = []
        seen: set[str] = set()
        for label in labels:
            normalized = normalize_label_name(label.name)
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            status: LabelReviewStatus = "approved" if self.settings.auto_approve else "proposed"
            if not self._passes_filters(normalized, label.confidence):
                status = "rejected"
            reviewed.append(label.model_copy(update={"name": normalized, "status": status}))
            if len([item for item in reviewed if item.status == "approved"]) >= self.settings.allowed_label_count:
                break
        return reviewed

    def _passes_filters(self, label: str, confidence: float) -> bool:
        if confidence < self.settings.min_confidence:
            return False
        include_patterns = [re.compile(pattern, flags=re.IGNORECASE) for pattern in self.settings.include_patterns]
        exclude_patterns = [re.compile(pattern, flags=re.IGNORECASE) for pattern in self.settings.exclude_patterns]
        if include_patterns and not any(pattern.search(label) for pattern in include_patterns):
            return False
        return not any(pattern.search(label) for pattern in exclude_patterns)


def normalize_label_name(label: str) -> str:
    """Normalize labels into stable graph-friendly names."""

    cleaned = re.sub(r"[^A-Za-z0-9]+", " ", label).strip()
    if not cleaned:
        return ""
    parts = cleaned.split()
    return "".join(part[:1].upper() + part[1:] for part in parts)


__all__ = [
    "LabelProposalResult",
    "LabelProposalSettings",
    "LabelReviewStatus",
    "LLMLabelProposalExtractor",
    "ProposedEntityLabel",
    "normalize_label_name",
]
