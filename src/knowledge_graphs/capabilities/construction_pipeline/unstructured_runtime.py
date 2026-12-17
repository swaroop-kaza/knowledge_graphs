"""The model-backed runtime for unstructured text: models, LLM claims, ontology and SHACL.

``ModelBackedRuntime.from_settings(ModelSettings(), llm=LLM("ollama", "qwen3:1.7b"))``
wires the mention, claim and identity ensembles from local models, runs the
evidence-first pipeline, and publishes only what passes the governed ontology
and SHACL. ``evaluate_held_out()`` scores the runtime on the versioned held-out
claim set; benchmarks call it, ordinary runs do not.
"""

from __future__ import annotations

import hashlib
import json
from importlib.resources import files
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from knowledge_graphs.capabilities.construction_pipeline.unstructured_pipeline import (
    PipelineResult,
    RuntimeProfile,
    UnstructuredPipeline,
    UnstructuredPipelineConfig,
)
from knowledge_graphs.capabilities.entity_resolution.identity import (
    EmbeddingIdentityProvider,
)
from knowledge_graphs.capabilities.evaluation_metrics.claim_evaluations import (
    ClaimEvaluationSuite,
    HardCoverageReport,
    HardCoverageThresholds,
)
from knowledge_graphs.capabilities.ontology_schema.unstructured_governance import (
    FinalResourceShaclResult,
    GovernedResourceShaclGate,
    GovernedUnstructuredSchema,
)
from knowledge_graphs.domain.models import (
    ConstructionBatch,
    SourceRecord,
    canonical_sha256,
)
from knowledge_graphs.llm import LLM
from knowledge_graphs.runtime.model_factory import (
    DEFAULT_ENTITY_LABELS,
    ModelBackendOverrides,
    ModelSettings,
    ProviderBundle,
    build_model_providers,
)


class HeldOutClaimCase(BaseModel):
    """One immutable text/gold pair in the versioned benchmark contract."""

    model_config = ConfigDict(extra="allow", frozen=True)

    case_id: str = Field(min_length=1)
    source_name: str = Field(min_length=1)
    text: str = Field(min_length=1)

    def gold(self) -> dict[str, Any]:
        return self.model_dump(
            mode="json",
            exclude={"case_id", "source_name", "text"},
        )


class HeldOutClaimDataset(BaseModel):
    """Versioned, content-addressed held-out claim evaluation set."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    dataset_id: str = Field(min_length=1)
    version: str = Field(min_length=1)
    description: str = Field(min_length=1)
    thresholds: HardCoverageThresholds
    cases: tuple[HeldOutClaimCase, ...] = Field(min_length=1)
    sha256: str = Field(min_length=64, max_length=64)
    source_path: Path | None = None

    @classmethod
    def load(cls, path: Path | None = None) -> HeldOutClaimDataset:
        """Load either an explicitly reviewed path or the wheel-safe default."""

        if path is None:
            raw = files("knowledge_graphs").joinpath(
                "resources/unstructured_claims_gold_v1.json"
            ).read_bytes()
            source_path = None
        else:
            if not path.is_file():
                raise FileNotFoundError(f"held-out claim gold does not exist: {path}")
            raw = path.read_bytes()
            source_path = path.resolve()
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError("held-out claim gold must contain one JSON object")
        return cls.model_validate(
            {
                **payload,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "source_path": source_path,
            }
        )


class HeldOutClaimCaseReport(BaseModel):
    """Hard-gate result for one held-out case."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    case_id: str
    prediction_sha256: str = Field(min_length=64, max_length=64)
    required_provider_ids: tuple[str, ...]
    participating_provider_ids: tuple[str, ...]
    provider_participation_passed: bool
    result: HardCoverageReport


class HeldOutClaimEvaluationReport(BaseModel):
    """Conjunctive result for every case in one versioned held-out dataset."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    dataset_id: str
    dataset_version: str
    dataset_sha256: str
    model_versions: tuple[str, ...]
    cases: tuple[HeldOutClaimCaseReport, ...]
    passed: bool


class ModelBackedRuntime:
    """Compose local models, LLM claims, identity, linking, the ontology and SHACL."""

    name = "model_backed_unstructured_runtime"
    technique = "model_backed_unstructured_publication"
    schema_version = "v2"

    def __init__(
        self,
        *,
        pipeline: UnstructuredPipeline,
        providers: ProviderBundle,
        governed_schema: GovernedUnstructuredSchema,
    ) -> None:
        self.pipeline = pipeline
        self.providers = providers
        self.governed_schema = governed_schema
        self.claim_evaluator = ClaimEvaluationSuite()
        self.claim_evaluation_report: HeldOutClaimEvaluationReport | None = None
        self.final_resource_shacl_gate = GovernedResourceShaclGate(governed_schema)
        self.final_resource_shacl_result: FinalResourceShaclResult | None = None

    @classmethod
    def from_settings(
        cls,
        settings: ModelSettings | None = None,
        *,
        llm: LLM | None,
        governed_schema_path: Path | None = None,
        entity_labels: tuple[str, ...] = DEFAULT_ENTITY_LABELS,
        overrides: ModelBackendOverrides | None = None,
    ) -> ModelBackedRuntime:
        """Load the configured local models and wire the pipeline around them."""

        schema = (
            GovernedUnstructuredSchema.from_yaml(governed_schema_path)
            if governed_schema_path is not None
            else GovernedUnstructuredSchema.from_package_resource()
        )
        undeclared = set(entity_labels) - set(schema.entity_types)
        if undeclared:
            raise ValueError(f"entity labels are absent from the governed schema: {sorted(undeclared)}")
        providers = build_model_providers(
            settings,
            llm=llm,
            governed_schema=schema,
            entity_labels=entity_labels,
            overrides=overrides,
        )
        pipeline = UnstructuredPipeline(
            config=UnstructuredPipelineConfig(profile=RuntimeProfile.MODEL_BACKED),
            mention_detector=providers.mention_detector,
            claim_extractor=providers.claim_extractor,
            identity_resolver=providers.identity_resolver,
            governed_schema=schema,
        )
        return cls(pipeline=pipeline, providers=providers, governed_schema=schema)

    @property
    def provider_ids(self) -> tuple[str, ...]:
        return self.providers.participation_ids

    @property
    def pipeline_results(self) -> tuple[PipelineResult, ...]:
        return self.pipeline.pipeline_results

    @property
    def embedding_model(self) -> EmbeddingIdentityProvider:
        """The embedding model identity resolution already loaded."""

        for provider in self.providers.identity_resolver.providers:
            if isinstance(provider, EmbeddingIdentityProvider):
                return provider
        raise RuntimeError("the identity ensemble has no embedding model")

    def reset_results(self) -> None:
        """Clear per-run results; the held-out score describes the models and is kept."""

        self.pipeline.reset_results()
        self.final_resource_shacl_result = None

    def evaluate_held_out(self, gold: HeldOutClaimDataset | None = None) -> HeldOutClaimEvaluationReport:
        """Score this runtime on the versioned held-out claim set (default: the packaged one)."""

        dataset = gold or HeldOutClaimDataset.load()
        required = (
            *self.providers.mention_detector.provider_ids,
            *self.providers.claim_extractor.provider_ids,
            *self.providers.identity_resolver.provider_ids,
        )
        reports: list[HeldOutClaimCaseReport] = []
        for case in dataset.cases:
            source = SourceRecord.from_text(case.text, source_type="text", source_name=case.source_name)
            result = self.pipeline.run(source)
            gate = self.claim_evaluator.hard_gate(result, case.gold(), dataset.thresholds)
            participating = result.provider_participation_ids
            reports.append(
                HeldOutClaimCaseReport(
                    case_id=case.case_id,
                    prediction_sha256=canonical_sha256(result.model_dump(mode="json")),
                    required_provider_ids=required,
                    participating_provider_ids=participating,
                    provider_participation_passed=set(required) <= set(participating),
                    result=gate,
                )
            )
        self.claim_evaluation_report = HeldOutClaimEvaluationReport(
            dataset_id=dataset.dataset_id,
            dataset_version=dataset.version,
            dataset_sha256=dataset.sha256,
            model_versions=self.providers.model_versions,
            cases=tuple(reports),
            passed=all(item.result.passed and item.provider_participation_passed for item in reports),
        )
        return self.claim_evaluation_report

    def extract(self, source: SourceRecord) -> ConstructionBatch:
        """Run all components and return only ontology/SHACL-qualified output."""

        audit_batch = self.pipeline.extract(source)
        result = self.pipeline_results[-1]
        if (
            not result.shacl_executed
            or not result.shacl_conforms
            or result.governed_schema_sha256 != self.governed_schema.source_sha256
        ):
            raise RuntimeError(
                "unstructured source failed governed ontology/SHACL publication"
            )
        batch = _publication_only_batch(audit_batch)
        resolved = self.providers.resolution_ensemble.resolve(batch)
        resolution_participation = {
            str(row["provider_id"])
            for row in self.providers.resolution_ensemble.last_participation
            if row.get("executed") is True
        }
        participation = {
            *result.provider_participation_ids,
            *resolution_participation,
        }
        missing = set(self.provider_ids) - participation
        if missing:
            raise RuntimeError(f"configured providers did not run: {sorted(missing)}")
        _final_rdf_graph, final_shacl = self.final_resource_shacl_gate.validate(
            resolved
        )
        self.final_resource_shacl_result = final_shacl
        if (
            not final_shacl.executed
            or not final_shacl.conforms
            or final_shacl.schema_sha256 != self.governed_schema.source_sha256
            or final_shacl.shacl_contract_sha256
            != self.final_resource_shacl_gate.shacl_contract_sha256
        ):
            raise RuntimeError(
                "post-promotion RDF resource graph failed governed SHACL: "
                f"{final_shacl.results_text}"
            )
        serialized_final_shacl = final_shacl.model_dump(mode="json")
        return resolved.model_copy(
            update={
                "metadata": {
                    **resolved.metadata,
                    "final_resource_shacl": serialized_final_shacl,
                    "model_backed_runtime": {
                        "model_versions": list(self.providers.model_versions),
                        "provider_ids": list(self.provider_ids),
                        "participating_provider_ids": sorted(participation),
                        "claim_provider_diagnostics": list(
                            getattr(
                                self.providers.claim_extractor,
                                "last_provider_diagnostics",
                                (),
                            )
                        ),
                        "governed_schema_id": self.governed_schema.schema_id,
                        "governed_schema_version": self.governed_schema.version,
                        "governed_schema_sha256": self.governed_schema.source_sha256,
                        "source_shacl_executed": result.shacl_executed,
                        "source_shacl_conforms": result.shacl_conforms,
                        "final_resource_shacl_executed": final_shacl.executed,
                        "final_resource_shacl_conforms": final_shacl.conforms,
                        "final_rdf_graph_sha256": final_shacl.rdf_graph_sha256,
                        "final_shacl_contract_version": (
                            final_shacl.shacl_contract_version
                        ),
                        "final_shacl_contract_sha256": (
                            final_shacl.shacl_contract_sha256
                        ),
                        "final_resource_schema_sha256": final_shacl.schema_sha256,
                        "identity_nil_policy": result.identity_nil_policy,
                    },
                }
            }
        )


def _publication_only_batch(batch: ConstructionBatch) -> ConstructionBatch:
    """Exclude quarantined resources while preserving their audit metadata.

    ``UnstructuredPipeline.extract`` deliberately returns an inspection batch
    containing promoted and quarantined claim resources. The model-backed runtime
    publishes less: only promoted resources may reach external
    identity resolution, final SHACL, or published graph projections.
    """

    quarantined_ids = {
        entity.candidate_id
        for entity in batch.entities
        if entity.properties.get("promotion_status") == "quarantined"
    }
    retained_entities = [
        entity
        for entity in batch.entities
        if entity.candidate_id not in quarantined_ids
    ]
    retained_relations = [
        relation
        for relation in batch.relations
        if relation.source not in quarantined_ids
        and relation.target not in quarantined_ids
    ]
    retained_facts = [
        fact
        for fact in batch.facts
        if fact.subject not in quarantined_ids
        and fact.object not in quarantined_ids
    ]
    return batch.model_copy(
        update={
            "entities": retained_entities,
            "relations": retained_relations,
            "facts": retained_facts,
            "metadata": {
                **batch.metadata,
                "publication_resource_filter": {
                    "excluded_quarantined_entity_ids": sorted(
                        quarantined_ids
                    ),
                    "excluded_entity_count": (
                        len(batch.entities) - len(retained_entities)
                    ),
                    "excluded_relation_count": (
                        len(batch.relations) - len(retained_relations)
                    ),
                    "excluded_fact_count": (
                        len(batch.facts) - len(retained_facts)
                    ),
                },
            },
        }
    )


__all__ = [
    "HeldOutClaimCase",
    "HeldOutClaimCaseReport",
    "HeldOutClaimDataset",
    "HeldOutClaimEvaluationReport",
    "ModelBackedRuntime",
]
