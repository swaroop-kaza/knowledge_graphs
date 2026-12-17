"""YAML-driven configuration for product graph construction."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from knowledge_graphs.capabilities.privacy_federation.pii import PIIRedactionPolicy
from knowledge_graphs.capabilities.structured_mapping.source_catalog import TableModelling
from knowledge_graphs.llm import LLMConfig
from knowledge_graphs.runtime.model_factory import DEFAULT_ENTITY_LABELS, ModelSettings


class PipelineConfig(BaseModel):
    """Top-level pipeline execution settings."""

    model_config = ConfigDict(extra="forbid")

    name: str = "complete_data_to_kg"
    graph_model: Literal["hybrid"] = "hybrid"
    evidence_required: Literal[True] = True
    validation_required: Literal[True] = True
    validation_policy: Literal["reject"] = "reject"
    structured_mapping: Literal["semantic"] = "semantic"
    """The product mapping path.

    Direct table copying remains available as a research benchmark technique, but
    it is not a product-mode alternative to semantic, declaration-aware mapping.
    """
    schema_version: str = "v1"

    @field_validator("name", "schema_version")
    @classmethod
    def non_empty_identifier(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("value must not be empty")
        return stripped


class UnstructuredConstructionSettings(ModelSettings):
    """Which local models the ``model_backed`` text runtime loads, plus its review inputs.

    Every model is a Hugging Face repository id loaded from the local cache; a
    missing one fails with its ``hf download`` command. Set an
    optional model to ``null`` to leave that provider out. The LLM is the
    top-level ``llm:`` block. ``governed_schema_path`` replaces the packaged
    ontology with a reviewed one.
    """

    governed_schema_path: str | None = None
    nil_policy: Literal["retain_observed"] = "retain_observed"

    @field_validator("governed_schema_path")
    @classmethod
    def non_empty_reviewed_path(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("governed_schema_path must be null or a non-empty path")
        return stripped


class StructuredForeignKeyConfig(BaseModel):
    """One declared foreign key, including composite join columns."""

    model_config = ConfigDict(extra="forbid")

    columns: list[str]
    target_table: str
    target_key: list[str] = Field(default_factory=list)
    relationship_name: str

    @field_validator("columns", "target_key")
    @classmethod
    def non_empty_column_names(cls, values: list[str]) -> list[str]:
        if any(not value.strip() for value in values):
            raise ValueError("foreign-key column names must not be empty")
        return values

    @model_validator(mode="after")
    def join_arity_matches(self) -> StructuredForeignKeyConfig:
        if not self.columns:
            raise ValueError("foreign key must declare at least one source column")
        if self.target_key and len(self.columns) != len(self.target_key):
            raise ValueError("foreign-key source and target column counts must match")
        if len(self.columns) != len(set(self.columns)):
            raise ValueError("foreign-key source columns must be unique")
        if self.target_key and len(self.target_key) != len(set(self.target_key)):
            raise ValueError("foreign-key target columns must be unique")
        if not self.target_table.strip():
            raise ValueError("foreign-key target_table must not be empty")
        if not self.relationship_name.strip():
            raise ValueError("foreign-key relationship_name must not be empty")
        return self


class StructuredTableConfig(TableModelling):
    """Authoritative structured-table identity and relationship declaration."""

    table_name: str
    record_type: str
    primary_key: list[str]
    alternate_keys: list[list[str]] = Field(default_factory=list)
    foreign_keys: list[StructuredForeignKeyConfig] = Field(default_factory=list)

    @model_validator(mode="after")
    def primary_key_is_declared(self) -> StructuredTableConfig:
        if not self.table_name.strip():
            raise ValueError("structured table_name must not be empty")
        if not self.record_type.strip():
            raise ValueError("structured record_type must not be empty")
        if not self.primary_key or any(not item.strip() for item in self.primary_key):
            raise ValueError("a structured table must declare a non-empty primary key")
        if len(self.primary_key) != len(set(self.primary_key)):
            raise ValueError("structured table primary_key columns must be unique")
        if any(
            not key
            or any(not column.strip() for column in key)
            or len(key) != len(set(key))
            for key in self.alternate_keys
        ):
            raise ValueError(
                "structured table alternate keys must be non-empty and contain "
                "unique, non-empty columns"
            )
        key_signatures = [
            tuple(self.primary_key),
            *(tuple(key) for key in self.alternate_keys),
        ]
        if len(key_signatures) != len(set(key_signatures)):
            raise ValueError("structured table primary/alternate keys must be distinct")
        if self.table_kind == "edge" and not self.association_relationship_name:
            raise ValueError(
                "an edge table must declare association_relationship_name"
            )
        return self


class StructuredConstructionSettings(BaseModel):
    """Structured-pillar declarations used by the API and the CLI."""

    model_config = ConfigDict(extra="forbid")

    require_declarations: bool = False
    tables: list[StructuredTableConfig] = Field(default_factory=list)

    @model_validator(mode="after")
    def table_names_are_unique(self) -> StructuredConstructionSettings:
        names = [table.table_name for table in self.tables]
        if len(names) != len(set(names)):
            raise ValueError("structured table declarations must have unique table_name values")
        if self.require_declarations and not self.tables:
            raise ValueError(
                "structured.tables must not be empty when require_declarations=true"
            )
        if self.require_declarations:
            for table in self.tables:
                vocabularies = {
                    vocabulary.name
                    for vocabulary in table.controlled_vocabularies
                }
                bindings = {
                    mapping.controlled_vocabulary
                    for mapping in table.column_mappings.values()
                    if mapping.controlled_vocabulary
                }
                unbound = sorted(vocabularies - bindings)
                if unbound:
                    raise ValueError(
                        f"structured table {table.table_name!r} must explicitly "
                        "bind controlled vocabularies through column_mappings: "
                        f"{unbound}"
                    )
        return self


class LoggingSettings(BaseModel):
    """How ``kg-construct`` sets up logging (see ``knowledge_graphs.runtime.logs``).

    The library never configures logging itself; ``KG_LOG_LEVEL``, ``KG_LOG_FORMAT`` and the
    CLI's ``--log-level`` override these values.
    """

    model_config = ConfigDict(extra="forbid")

    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    format: Literal["text", "json"] = "text"
    redact_pii: bool = True


class RunManifestSettings(BaseModel):
    """Run manifest persistence settings."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool = False
    output_dir: str = "data/processed/manifests"


class IncrementalSyncSettings(BaseModel):
    """Incremental source processing settings."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool = False
    watermark_path: str = "data/processed/watermarks.json"
    watermark_field: str = "updated_at"


class ErrorQuarantineSettings(BaseModel):
    """Invalid source/candidate quarantine settings."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool = False
    path: str = "data/processed/quarantine.jsonl"


class HumanReviewQueueSettings(BaseModel):
    """Human review queue persistence settings."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool = False
    path: str = "data/processed/human_review_queue.json"


class ProductionSettings(BaseModel):
    """Production hardening settings around the construction workflow."""

    model_config = ConfigDict(extra="forbid")

    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    run_manifest: RunManifestSettings = Field(default_factory=RunManifestSettings)
    incremental_sync: IncrementalSyncSettings = Field(default_factory=IncrementalSyncSettings)
    error_quarantine: ErrorQuarantineSettings = Field(default_factory=ErrorQuarantineSettings)
    human_review_queue: HumanReviewQueueSettings = Field(default_factory=HumanReviewQueueSettings)
    pii_redaction: PIIRedactionPolicy = Field(default_factory=PIIRedactionPolicy)
    continue_on_error: bool = False

    @model_validator(mode="after")
    def validate_enabled_paths(self) -> ProductionSettings:
        path_settings = {
            "run_manifest.output_dir": (
                self.run_manifest.enabled,
                self.run_manifest.output_dir,
            ),
            "incremental_sync.watermark_path": (
                self.incremental_sync.enabled,
                self.incremental_sync.watermark_path,
            ),
            "error_quarantine.path": (
                self.error_quarantine.enabled,
                self.error_quarantine.path,
            ),
            "human_review_queue.path": (
                self.human_review_queue.enabled,
                self.human_review_queue.path,
            ),
        }
        for name, (enabled, path) in path_settings.items():
            if enabled and not path.strip():
                raise ValueError(f"{name} must be set when enabled")
        return self


# The model profiles' labels plus the operational types that logs and tickets mention.
_DEFAULT_ENTITY_LABELS: tuple[str, ...] = (*DEFAULT_ENTITY_LABELS, "System", "Service", "Incident")


class ExtractionConfig(BaseModel):
    """Select the deterministic or model-backed extraction profile.

    Individual providers are deliberately not runtime switches. The immutable
    model lock selects every platform-applicable provider (GLiNER, GLiNER RelEx,
    Transformers, spaCy, Ollama, and MLX on Apple Silicon), so a run cannot omit
    one provider or substitute an untracked model.
    """

    model_config = ConfigDict(extra="forbid")

    runtime_profile: Literal["deterministic", "model_backed"] = "deterministic"
    entity_labels: tuple[str, ...] = _DEFAULT_ENTITY_LABELS

    @field_validator("entity_labels")
    @classmethod
    def _unique_entity_labels(cls, values: tuple[str, ...]) -> tuple[str, ...]:
        normalized = tuple(value.strip() for value in values)
        if not normalized or any(not value for value in normalized):
            raise ValueError("entity_labels must contain non-empty labels")
        if len({value.casefold() for value in normalized}) != len(normalized):
            raise ValueError("entity_labels must be unique ignoring case")
        return normalized


class QualityThresholdOverride(BaseModel):
    """Override one formation/quality gate threshold by ``(family, metric)``."""

    model_config = ConfigDict(extra="forbid")

    family: str = Field(min_length=1)
    metric: str = Field(min_length=1)
    operator: Literal[">=", "<="]
    threshold: float


class EvaluationThresholdsConfig(BaseModel):
    """Configurable evaluation thresholds.

    ``convert`` reports these gates without authorizing publication. Every field
    maps directly to an executed quality-gate metric.
    """

    model_config = ConfigDict(extra="forbid")

    # supervised-quality floors (quality-gate families)
    ner_f1_min: float = Field(default=0.80, ge=0.0, le=1.0)
    span_f1_min: float = Field(default=0.80, ge=0.0, le=1.0)
    relation_f1_min: float = Field(default=0.80, ge=0.0, le=1.0)
    coreference_f1_min: float = Field(default=0.80, ge=0.0, le=1.0)
    linking_accuracy_min: float = Field(default=0.80, ge=0.0, le=1.0)
    query_accuracy_min: float = Field(default=0.80, ge=0.0, le=1.0)
    vector_recall_at_k_min: float = Field(default=0.70, ge=0.0, le=1.0)
    max_retry_rate: float = Field(default=0.05, ge=0.0, le=1.0)
    quality_overrides: tuple[QualityThresholdOverride, ...] = ()

    def floor_overrides(self) -> dict[tuple[str, str], float]:
        """Return ``(family, metric) -> threshold`` for the named floor knobs."""

        return {
            ("ner", "entity_f1"): self.ner_f1_min,
            ("ner", "span_f1"): self.span_f1_min,
            ("ner", "entity_gold_coverage"): self.ner_f1_min,
            ("ner", "span_gold_coverage"): self.span_f1_min,
            ("relation", "relation_f1"): self.relation_f1_min,
            ("relation", "relation_gold_coverage"): self.relation_f1_min,
            ("coreference", "coreference_b3_f1"): self.coreference_f1_min,
            ("linking", "entity_linking_accuracy"): self.linking_accuracy_min,
            ("query", "competency_question_accuracy"): self.query_accuracy_min,
            ("vector", "vector_recall_at_k"): self.vector_recall_at_k_min,
            ("operational", "retry_rate"): self.max_retry_rate,
        }


class DataToKGConfig(BaseModel):
    """Complete config file model."""

    model_config = ConfigDict(extra="forbid")

    pipeline: PipelineConfig = Field(default_factory=PipelineConfig)
    structured: StructuredConstructionSettings = Field(
        default_factory=StructuredConstructionSettings
    )
    unstructured: UnstructuredConstructionSettings = Field(
        default_factory=UnstructuredConstructionSettings
    )
    llm: LLMConfig = Field(default_factory=LLMConfig)
    extraction: ExtractionConfig = Field(default_factory=ExtractionConfig)
    evaluation_thresholds: EvaluationThresholdsConfig = Field(
        default_factory=EvaluationThresholdsConfig
    )
    evaluation_suite_path: str | None = None
    production: ProductionSettings = Field(default_factory=ProductionSettings)

    @field_validator("evaluation_suite_path")
    @classmethod
    def non_empty_evaluation_suite_path(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("evaluation_suite_path must be null or a non-empty path")
        if not stripped.endswith((".yaml", ".yml", ".json")):
            raise ValueError(
                "evaluation_suite_path must reference a YAML or JSON fixture"
            )
        return stripped

    @classmethod
    def from_yaml(cls, path: str | Path) -> DataToKGConfig:
        payload = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        return cls.model_validate(payload)


__all__ = [
    "DataToKGConfig",
    "ErrorQuarantineSettings",
    "EvaluationThresholdsConfig",
    "ExtractionConfig",
    "QualityThresholdOverride",
    "HumanReviewQueueSettings",
    "IncrementalSyncSettings",
    "PipelineConfig",
    "ProductionSettings",
    "RunManifestSettings",
    "StructuredConstructionSettings",
    "StructuredForeignKeyConfig",
    "LoggingSettings",
    "StructuredTableConfig",
    "UnstructuredConstructionSettings",
]
