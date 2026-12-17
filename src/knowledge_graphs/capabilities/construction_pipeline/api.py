"""Canonical construction API for loading data and building knowledge graphs.

Two workflow builders share one assembly: ``draft_workflow_for_source_type`` returns a
draft (always returns the graph and every metric) and ``default_workflow_for_source_type``
returns the publishing workflow (returns the graph only when the publication gate passes).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, ClassVar, TypeAlias, TypeGuard, cast

from knowledge_graphs.capabilities.construction_pipeline.config import DataToKGConfig
from knowledge_graphs.capabilities.construction_pipeline.profiling import (
    DatasetProfile,
    DatasetProfiler,
)
from knowledge_graphs.capabilities.construction_pipeline.unstructured_pipeline import (
    UnstructuredPipeline,
)
from knowledge_graphs.capabilities.construction_pipeline.unstructured_runtime import (
    ModelBackedRuntime,
)
from knowledge_graphs.capabilities.construction_pipeline.workflow import (
    ConstructionResult,
    ConstructionWorkflow,
    DraftConstructionWorkflow,
)
from knowledge_graphs.capabilities.document_ingestion.csv_loader import CsvLoader
from knowledge_graphs.capabilities.document_ingestion.enterprise import (
    APIResponseLoader,
    ChatTranscriptLoader,
    EmailLoader,
    ExcelLoader,
    HTMLLoader,
    LogLoader,
    MarkdownLoader,
    PDFLoader,
    ReportLoader,
    ScientificPaperLoader,
    SQLDatabaseLoader,
    WebPageLoader,
    XMLLoader,
)
from knowledge_graphs.capabilities.document_ingestion.json_loader import JsonLoader
from knowledge_graphs.capabilities.document_ingestion.payload_loaders import (
    EventPayloadLoader,
    JSONLDLoader,
)
from knowledge_graphs.capabilities.document_ingestion.text_loader import TextLoader
from knowledge_graphs.capabilities.entity_resolution.exact import ExactKeyEntityResolver
from knowledge_graphs.capabilities.entity_resolution.neural_matching import EmbeddingResolver
from knowledge_graphs.capabilities.evaluation_metrics.graph_bound_suite import (
    GraphBoundIntendedUseEvaluator,
    GraphWorkloadRunner,
    Neo4jVectorWorkloadBackend,
    VersionedGraphEvaluationSuite,
)
from knowledge_graphs.capabilities.evaluation_metrics.neo4j_workload_backend import (
    Neo4jGraphWorkloadBackend,
    Neo4jGraphWorkloadConfig,
)
from knowledge_graphs.capabilities.evaluation_metrics.quality_gates import (
    KnowledgeGraphQualityEvaluator,
    VersionedQualityThresholds,
)
from knowledge_graphs.capabilities.graphrag.vector_store import (
    Neo4jVectorStoreAdapter,
    Neo4jVectorStoreConfig,
)
from knowledge_graphs.capabilities.structured_mapping.direct_table_mapper import (
    DirectTableMapper,
)
from knowledge_graphs.capabilities.structured_mapping.jsonld_mapper import JSONLDMapper
from knowledge_graphs.capabilities.structured_mapping.semi_structured import (
    DottedPathJsonMapper,
    EventGraphMapper,
    HTMLMetadataMapper,
    JsonPathMapper,
    LogEventMapper,
)
from knowledge_graphs.capabilities.structured_mapping.source_catalog import (
    CatalogTableMapper,
    DeclaredForeignKey,
    SourceCatalog,
    TableDeclaration,
)
from knowledge_graphs.capabilities.validation_constraints.validation import (
    EvidenceRequiredValidator,
)
from knowledge_graphs.domain.models import ConstructionBatch, SourceRecord
from knowledge_graphs.llm import LLM
from knowledge_graphs.runtime.model_contracts import LocalModel
from knowledge_graphs.runtime.services import ServiceSettings

PathLike: TypeAlias = str | Path
SourceInput: TypeAlias = PathLike | SourceRecord | Sequence[SourceRecord]
ConfigInput: TypeAlias = DataToKGConfig | PathLike | None
EvaluationSuiteInput: TypeAlias = VersionedGraphEvaluationSuite | PathLike | None

_DIRECTORY_SUFFIXES = {
    ".chat",
    ".csv",
    ".db",
    ".eml",
    ".htm",
    ".html",
    ".jats",
    ".json",
    ".jsonld",
    ".log",
    ".markdown",
    ".md",
    ".pdf",
    ".report",
    ".sqlite",
    ".tei",
    ".txt",
    ".xlsm",
    ".xlsx",
    ".xml",
}

_SOURCE_TYPE_ALIASES = {
    "api": "api_response",
    "api_response": "api_response",
    "chat": "chat_transcript",
    "chat_transcript": "chat_transcript",
    "csv": "csv",
    "db": "sql",
    "email": "email",
    "eml": "email",
    "event": "event_payload",
    "event_payload": "event_payload",
    "events": "event_payload",
    "excel": "excel",
    "htm": "html",
    "html": "html",
    "jats": "scientific_paper",
    "json": "json",
    "jsonld": "jsonld",
    "log": "logs",
    "logs": "logs",
    "markdown": "markdown",
    "md": "markdown",
    "pdf": "pdf",
    "report": "report",
    "scientific_paper": "scientific_paper",
    "sqlite": "sql",
    "sql": "sql",
    "structured_api": "structured_api",
    "tei": "scientific_paper",
    "text": "text",
    "transcript": "chat_transcript",
    "txt": "text",
    "web": "webpage",
    "webpage": "webpage",
    "xlsm": "excel",
    "xlsx": "excel",
    "xml": "xml",
}

_TECHNIQUES_BY_SOURCE_TYPE: dict[str, frozenset[str]] = {
    "api_response": frozenset({"dotted_path_json_mapper", "jsonpath_mapper"}),
    "csv": frozenset({"direct_table_mapper", "semantic_table_mapper"}),
    "event_payload": frozenset({"event_graph_mapper"}),
    "excel": frozenset({"direct_table_mapper", "semantic_table_mapper"}),
    "html": frozenset({"html_metadata_mapper"}),
    "json": frozenset({"dotted_path_json_mapper", "jsonpath_mapper"}),
    "jsonld": frozenset({"jsonld_mapper"}),
    "logs": frozenset({"log_event_mapper"}),
    "sql": frozenset({"direct_table_mapper", "semantic_table_mapper"}),
    "structured_api": frozenset({"direct_table_mapper", "semantic_table_mapper"}),
    "webpage": frozenset({"html_metadata_mapper"}),
    "xml": frozenset({"direct_table_mapper"}),
}
_UNSTRUCTURED_TECHNIQUES = frozenset({"evidence_first_unstructured_pipeline"})
_TEXT_SOURCE_TYPES = frozenset(
    {
        "chat_transcript",
        "email",
        "markdown",
        "pdf",
        "report",
        "scientific_paper",
        "text",
    }
)


def load_sources(
    input_data: SourceInput,
    *,
    source_type: str | None = None,
    source_name: str | None = None,
) -> list[SourceRecord]:
    """Load data into evidence-backed ``SourceRecord`` objects.

    ``input_data`` can be a file path, directory path, one ``SourceRecord``, a
    sequence of ``SourceRecord`` objects, or raw text when ``source_type="text"``
    or the string does not point to an existing file.

    ``source_name`` names raw text only. A file is named by its path as given, and
    source ids hash that name with the content, so ``examples/x.csv`` and its absolute
    path are different sources. Pass paths the way the evaluation suite was sealed
    (repository-relative, run from the repository root).
    """

    if isinstance(input_data, SourceRecord):
        return [input_data]
    if _is_source_record_sequence(input_data):
        return list(input_data)
    if not isinstance(input_data, str | Path):
        raise TypeError(
            "input_data must be a path, raw text string, SourceRecord, "
            "or sequence of SourceRecord objects."
        )

    path_or_text = Path(input_data)
    normalized_type = _normalize_source_type(source_type, require_supported=True)
    if path_or_text.exists():
        if source_name is not None:
            raise ValueError(
                f"source_name={source_name!r} cannot rename the file {str(input_data)!r}: a file "
                "is named by its path, and its source id hashes that name. Fix: pass the path "
                "itself in the form you want recorded (for example repository-relative, from "
                "the repository root), and drop source_name."
            )
        if path_or_text.is_dir():
            return _load_directory(path_or_text)
        return _load_file(path_or_text, normalized_type)

    if normalized_type in {None, "text"} and isinstance(input_data, str):
        return [
            SourceRecord.from_text(
                input_data,
                source_type="text",
                source_name=source_name or "memory://kg-construction/text",
            )
        ]

    raise FileNotFoundError(f"Input path does not exist: {input_data}")


def profile_dataset(
    input_data: SourceInput,
    *,
    source_type: str | None = None,
) -> DatasetProfile:
    """Profile a dataset before choosing construction techniques."""

    if isinstance(input_data, str | Path) and Path(input_data).exists():
        return DatasetProfiler().profile_path(input_data, source_type=source_type)
    sources = load_sources(input_data, source_type=source_type)
    input_path = str(input_data) if isinstance(input_data, str | Path) else None
    return DatasetProfiler().profile_sources(sources, input_path=input_path)


def construct_kg(
    input_data: SourceInput,
    *,
    source_type: str | None = None,
    config: ConfigInput = None,
    source_name: str | None = None,
    source_catalog: SourceCatalog | None = None,
    technique: str | None = None,
    evaluation_suite_path: PathLike | None = None,
) -> ConstructionResult:
    """Build a draft knowledge graph from ``input_data``, with every computed metric.

    Returns a :class:`~knowledge_graphs.capabilities.construction_pipeline.workflow.ConstructionResult`
    holding the property, RDF, and evidence graphs together with all evaluation
    metrics (formation quality, schema quality, intended-use, validation, and
    extraction coverage).

    Thresholds are reported on ``result.quality_report`` and
    ``result.publication_gate`` but do not authorize publication; the governed
    :class:`ConstructionWorkflow` makes that decision.

    ``source_type`` is one of the loader formats (``csv``, ``excel``, ``sql``,
    ``json``, ``xml``, ``jsonld``, ``text``, ``logs``, ``event_payload``,
    ``html`` …). ``technique`` selects the converter — for example
    ``"semantic_table_mapper"``, ``"direct_table_mapper"``, ``"jsonpath_mapper"``,
    ``"dotted_path_json_mapper"``, or ``"evidence_first_unstructured_pipeline"``.
    When omitted, the governed default technique for the format is used. The
    deterministic and model-backed profiles are distinct explicit runtime
    profiles; an explicitly requested model-backed run never silently degrades to
    deterministic extraction.

    ``evaluation_suite_path`` (or the config's ``evaluation_suite_path``) names a
    sealed YAML/JSON suite. It is executed against the constructed graph and
    contributes graph-bound formation, extraction, and intended-use metrics. A
    failed metric remains visible in this draft result. Only
    ``default_workflow_for_source_type`` (the publishing workflow, which replays
    the build to prove idempotence and reads the graph back from Neo4j) decides
    whether the graph may be published.
    """

    sources = load_sources(input_data, source_type=source_type, source_name=source_name)
    resolved_config = _data_config(config)
    primary_format = _primary_source_type(sources, source_type)
    suite = _evaluation_suite(
        evaluation_suite_path if evaluation_suite_path is not None else resolved_config.evaluation_suite_path
    )
    workflow = draft_workflow_for_source_type(
        primary_format,
        resolved_config,
        technique=technique,
        source_catalog=source_catalog,
        graph_evaluation_suite=suite,
    )
    return workflow.run(sources)


def _assemble_workflow(
    source_format: str | None,
    config: DataToKGConfig | None = None,
    *,
    workflow_class: type[ConstructionWorkflow],
    technique: str | None = None,
    source_catalog: SourceCatalog | None = None,
    graph_evaluation_suite: VersionedGraphEvaluationSuite | None = None,
    service_runtime: ServiceSettings | None = None,
    production_kwargs: dict[str, Any] | None = None,
) -> ConstructionWorkflow:
    """The one place a construction workflow is assembled from a format, technique and config.

    Draft and publishing runs get the same mappers, resolvers, validators, PII policy and
    quality thresholds. Publishing (``ConstructionWorkflow``) adds two things: the live
    graph-bound evaluator (Neo4j read-back) and the model-backed text runtime, because the
    held-out claim gate needs that runtime's evaluation. ``production_kwargs`` override any
    workflow argument (watermark store, dead-letter queue, retry policy ...).
    """

    if workflow_class not in {ConstructionWorkflow, DraftConstructionWorkflow}:
        raise TypeError("workflow_class must be a governed construction workflow")
    resolved = config or DataToKGConfig()
    fmt = _normalize_source_type(source_format) or "text"
    publishing = workflow_class is ConstructionWorkflow

    def text_extractor() -> Any:
        return _model_backed_runtime(resolved) if publishing else _text_extractor(resolved)

    if fmt == "mixed":
        if technique is not None:
            raise ValueError(
                "mixed-source conversion uses source-routed defaults and does not "
                "accept one technique for every source"
            )
        mappers: list[Any] = [_DefaultSourceMapperRouter(resolved, source_catalog=source_catalog)]
        extractors: list[Any] = [_DefaultSourceExtractorRouter(text_extractor())]
    else:
        mappers, extractors = _technique_components(fmt, technique, resolved, source_catalog, text_extractor)
    kwargs: dict[str, Any] = {
        "mappers": mappers,
        "extractors": extractors,
        "resolvers": [] if fmt in _TEXT_SOURCE_TYPES or fmt in {"html", "webpage"} else [ExactKeyEntityResolver()],
        "validators": [EvidenceRequiredValidator(resolved.pipeline.validation_policy)],
        "quality_evaluator": _quality_evaluator_for(resolved),
        "graph_evaluation_suite": graph_evaluation_suite,
        "pii_policy": resolved.production.pii_redaction,
        "pipeline_name": resolved.pipeline.name,
        "config_payload": resolved.model_dump(mode="json"),
    }
    if publishing:
        kwargs["graph_bound_evaluator"] = _live_graph_bound_evaluator(
            resolved, service_runtime or ServiceSettings.from_environment()
        )
    kwargs.update(production_kwargs or {})
    return workflow_class(**kwargs)


def _technique_components(
    source_format: str,
    technique: str | None,
    config: DataToKGConfig,
    source_catalog: SourceCatalog | None,
    text_extractor: Callable[[], Any],
) -> tuple[list[Any], list[Any]]:
    """Map ``(format, technique)`` to the ``(mappers, extractors)`` that convert it.

    ``text_extractor`` is called only for formats that carry prose, so a CSV run never
    loads a text model.
    """

    tech = _validated_technique(source_format, technique)
    if source_format in {"csv", "excel", "sql", "structured_api"}:
        if tech == "direct_table_mapper":
            return [DirectTableMapper()], []
        return _structured_mappers(config, source_catalog), []
    if source_format == "xml":
        return [DirectTableMapper()], []
    if source_format in {"json", "api_response"}:
        if tech == "dotted_path_json_mapper":
            return [DottedPathJsonMapper()], []
        return [JsonPathMapper()], []
    if source_format == "jsonld":
        return [JSONLDMapper()], []
    if source_format == "event_payload":
        return [EventGraphMapper()], []
    if source_format == "logs":
        return [LogEventMapper()], []
    if source_format in {"html", "webpage"}:
        return [HTMLMetadataMapper()], [text_extractor()]
    if source_format in _TEXT_SOURCE_TYPES:
        return [], [text_extractor()]
    raise ValueError(f"unsupported source format for construction: {source_format!r}")


def _text_extractor(config: DataToKGConfig) -> Any:
    """Return the text extractor for the configured extraction runtime profile.

    ``deterministic`` runs the evidence-first rule pipeline. ``model_backed``
    loads the configured local models and the ``llm:`` model. Provider failures
    propagate; silently changing extraction would make the resulting metrics
    and provenance misleading.
    """

    if config.extraction.runtime_profile == "model_backed":
        return _model_backed_runtime(config)
    return UnstructuredPipeline()


def _quality_evaluator_for(config: DataToKGConfig) -> KnowledgeGraphQualityEvaluator:
    """Build the quality evaluator honouring ``config.evaluation_thresholds``.

    Thresholds are reported, never enforced: they only change what the returned
    quality report calls pass vs. fail.
    """

    thresholds_config = config.evaluation_thresholds
    floors = thresholds_config.floor_overrides()
    overrides = {
        (item.family, item.metric): (item.operator, item.threshold)
        for item in thresholds_config.quality_overrides
    }
    default = VersionedQualityThresholds()
    known_keys = {(item.family, item.metric) for item in default.thresholds}
    unknown_keys = sorted(set(overrides) - known_keys)
    if unknown_keys:
        rendered = ", ".join(
            f"{family}.{metric}" for family, metric in unknown_keys
        )
        raise ValueError(f"unknown quality threshold override(s): {rendered}")
    adjusted = []
    for item in default.thresholds:
        key = (item.family, item.metric)
        if key in overrides:
            operator, threshold = overrides[key]
            adjusted.append(
                item.model_copy(update={"operator": operator, "threshold": threshold})
            )
        elif key in floors:
            adjusted.append(item.model_copy(update={"threshold": floors[key]}))
        else:
            adjusted.append(item)
    if adjusted == default.thresholds:
        return KnowledgeGraphQualityEvaluator(thresholds=default)
    return KnowledgeGraphQualityEvaluator(
        thresholds=VersionedQualityThresholds(
            version=f"{default.version}+user",
            thresholds=adjusted,
        )
    )


def _structured_mappers(
    config: DataToKGConfig,
    source_catalog: SourceCatalog | None = None,
) -> list[Any]:
    """Return the declaration-aware semantic mapper used by product construction."""
    catalog = source_catalog or _catalog_from_config(config)
    if config.structured.require_declarations and not catalog.declarations:
        raise ValueError(
            "structured.require_declarations=true but no structured.tables were declared"
        )
    return [
        CatalogTableMapper(
            catalog,
            require_declarations=config.structured.require_declarations,
        )
    ]


def draft_workflow_for_source_type(
    source_type: str | None,
    config: DataToKGConfig | None = None,
    *,
    technique: str | None = None,
    source_catalog: SourceCatalog | None = None,
    graph_evaluation_suite: VersionedGraphEvaluationSuite | None = None,
    service_runtime: ServiceSettings | None = None,
    production_kwargs: dict[str, Any] | None = None,
) -> DraftConstructionWorkflow:
    """Create a draft workflow: it returns the graph and every metric, and never publishes."""

    return cast(
        DraftConstructionWorkflow,
        _assemble_workflow(
            source_type,
            config,
            workflow_class=DraftConstructionWorkflow,
            technique=technique,
            source_catalog=source_catalog,
            graph_evaluation_suite=graph_evaluation_suite,
            service_runtime=service_runtime,
            production_kwargs=production_kwargs,
        ),
    )


def default_workflow_for_source_type(
    source_type: str | None,
    config: DataToKGConfig | None = None,
    *,
    source_catalog: SourceCatalog | None = None,
    graph_evaluation_suite: VersionedGraphEvaluationSuite | None = None,
    service_runtime: ServiceSettings | None = None,
    production_kwargs: dict[str, Any] | None = None,
) -> ConstructionWorkflow:
    """Create a workflow whose publication decision cannot be disabled."""

    return _assemble_workflow(
        source_type,
        config,
        workflow_class=ConstructionWorkflow,
        source_catalog=source_catalog,
        graph_evaluation_suite=graph_evaluation_suite,
        service_runtime=service_runtime,
        production_kwargs=production_kwargs,
    )


def _load_directory(path: Path) -> list[SourceRecord]:
    """Load every inventoried file or fail with the unprocessed paths."""

    sources: list[SourceRecord] = []
    unprocessed: list[str] = []
    supported_files: list[Path] = []
    for child in sorted(path.rglob("*")):
        relative = str(child.relative_to(path))
        if child.is_symlink():
            unprocessed.append(f"{relative} (symbolic link)")
        elif child.is_dir():
            continue
        elif not child.is_file():
            unprocessed.append(f"{relative} (unsupported filesystem entry)")
        elif child.suffix.lower() not in _DIRECTORY_SUFFIXES:
            unprocessed.append(f"{relative} (unsupported suffix)")
        else:
            supported_files.append(child)
    if unprocessed:
        raise ValueError(
            "directory ingestion is incomplete; every input must be processed "
            "or removed under a reviewed exclusion policy. Unprocessed: "
            + ", ".join(unprocessed)
        )
    if not supported_files:
        raise ValueError(f"directory contains no supported input files: {path}")
    for child in supported_files:
        sources.extend(_load_file(child, None))
    return sources


def _load_file(path: Path, source_type: str | None) -> list[SourceRecord]:
    normalized_type = source_type or _infer_source_type(path)
    if normalized_type == "csv":
        return CsvLoader().load(path)
    if normalized_type == "excel":
        return ExcelLoader().load(path)
    if normalized_type == "sql":
        return SQLDatabaseLoader().load(path)
    if normalized_type == "json":
        return JsonLoader().load(path)
    if normalized_type == "jsonld":
        return JSONLDLoader().load(path)
    if normalized_type == "api_response":
        return APIResponseLoader().load(path)
    if normalized_type == "structured_api":
        return APIResponseLoader(source_type="structured_api").load(path)
    if normalized_type == "xml":
        return XMLLoader().load(path)
    if normalized_type == "markdown":
        return MarkdownLoader().load(path)
    if normalized_type == "pdf":
        return PDFLoader().load(path)
    if normalized_type == "report":
        return ReportLoader().load(path)
    if normalized_type == "email":
        return EmailLoader().load(path)
    if normalized_type == "chat_transcript":
        return ChatTranscriptLoader().load(path)
    if normalized_type == "html":
        return HTMLLoader().load(path)
    if normalized_type == "webpage":
        return WebPageLoader().load(path)
    if normalized_type == "logs":
        return LogLoader().load(path)
    if normalized_type == "event_payload":
        return EventPayloadLoader().load(path)
    if normalized_type == "scientific_paper":
        return ScientificPaperLoader().load(path)
    if normalized_type == "text":
        return TextLoader().load(path)
    raise ValueError(f"unsupported source type for file loading: {normalized_type!r}")


def _infer_source_type(path: Path) -> str:
    suffix = path.suffix.lower().lstrip(".")
    return _normalize_source_type(suffix) or "text"


def _normalize_source_type(
    source_type: str | None,
    *,
    require_supported: bool = False,
) -> str | None:
    if source_type is None:
        return None
    normalized = source_type.strip().lower().replace("-", "_")
    canonical = _SOURCE_TYPE_ALIASES.get(normalized)
    if canonical is not None:
        return canonical
    if require_supported:
        supported = ", ".join(sorted(_SOURCE_TYPE_ALIASES))
        raise ValueError(
            f"unsupported source type {source_type!r}; supported values: {supported}"
        )
    return normalized


def _primary_source_type(sources: list[SourceRecord], source_type: str | None) -> str:
    explicit = _normalize_source_type(source_type, require_supported=True)
    if explicit:
        return explicit
    if not sources:
        return "text"
    source_types = {
        _normalize_source_type(source.source_type, require_supported=True)
        or source.source_type
        for source in sources
    }
    if len(source_types) == 1:
        return next(iter(source_types))
    return "mixed"


class _DefaultSourceMapperRouter:
    """Dispatch each source in a heterogeneous batch to its matching mapper."""

    name = "default_source_mapper_router"
    technique = "source_type_routed_mapping"

    def __init__(
        self,
        config: DataToKGConfig,
        *,
        source_catalog: SourceCatalog | None = None,
    ) -> None:
        direct = DirectTableMapper()
        semantic = _structured_mappers(config, source_catalog)[0]
        self._delegates: dict[str, Any] = {
            "api_response": JsonPathMapper(),
            "csv": semantic,
            "event_payload": EventGraphMapper(),
            "excel": semantic,
            "html": HTMLMetadataMapper(),
            "json": JsonPathMapper(),
            "jsonld": JSONLDMapper(),
            "logs": LogEventMapper(),
            "sql": semantic,
            "structured_api": semantic,
            "webpage": HTMLMetadataMapper(),
            "xml": direct,
        }

    def prepare_sources(self, sources: list[SourceRecord]) -> None:
        """Prepare each unique delegate once with only its applicable sources."""

        delegates = {id(delegate): delegate for delegate in self._delegates.values()}
        for delegate in delegates.values():
            prepare = getattr(delegate, "prepare_sources", None)
            if not callable(prepare):
                continue
            applicable = [
                source
                for source in sources
                if self._delegates.get(
                    _normalize_source_type(source.source_type) or source.source_type
                )
                is delegate
            ]
            prepare(applicable)

    def map_source(self, source: SourceRecord) -> ConstructionBatch:
        source_type = _normalize_source_type(source.source_type) or source.source_type
        delegate = self._delegates.get(source_type)
        if delegate is None:
            return ConstructionBatch(
                source_records=[source],
                metadata={"mapper_router": self.name, "mapper_route": "none"},
            )
        result = delegate.map_source(source)
        return result.model_copy(
            update={
                "metadata": {
                    **result.metadata,
                    "mapper_router": self.name,
                    "mapper_route": delegate.name,
                }
            }
        )


class _DefaultSourceExtractorRouter:
    """Run text extraction only for source types with meaningful text content."""

    name = "default_source_extractor_router"
    technique = "source_type_routed_extraction"

    _TEXT_SOURCE_TYPES: ClassVar[frozenset[str]] = frozenset(
        {
        "chat_transcript",
        "email",
        "html",
        "markdown",
        "pdf",
        "report",
        "scientific_paper",
        "text",
        "webpage",
        }
    )

    def __init__(self, delegate: Any) -> None:
        self._delegate = delegate

    def reset_results(self) -> None:
        self._delegate.reset_results()

    @property
    def claim_evaluation_report(self):
        return getattr(self._delegate, "claim_evaluation_report", None)

    def evaluate_held_out(self):
        return self._delegate.evaluate_held_out()

    @property
    def pipeline_results(self):
        return self._delegate.pipeline_results

    def extract(self, source: SourceRecord) -> ConstructionBatch:
        source_type = _normalize_source_type(source.source_type) or source.source_type
        if source_type not in self._TEXT_SOURCE_TYPES:
            return ConstructionBatch(
                source_records=[source],
                metadata={"extractor_router": self.name, "extractor_route": "none"},
            )
        result = self._delegate.extract(source)
        return result.model_copy(
            update={
                "metadata": {
                    **result.metadata,
                    "extractor_router": self.name,
                    "extractor_route": self._delegate.name,
                }
            }
        )


def _model_backed_runtime(config: DataToKGConfig) -> ModelBackedRuntime:
    """The text runtime over the configured local models and the ``llm:`` model."""

    settings = config.unstructured
    return ModelBackedRuntime.from_settings(
        settings,
        llm=LLM.from_config(config.llm),
        governed_schema_path=(
            Path(settings.governed_schema_path).expanduser() if settings.governed_schema_path else None
        ),
        entity_labels=config.extraction.entity_labels,
    )


def _data_config(config: ConfigInput) -> DataToKGConfig:
    if config is None:
        return DataToKGConfig()
    if isinstance(config, DataToKGConfig):
        return config
    return DataToKGConfig.from_yaml(config)


def _live_graph_bound_evaluator(
    config: DataToKGConfig,
    runtime: ServiceSettings,
) -> GraphBoundIntendedUseEvaluator:
    """Build the embedding + live-Neo4j workload evaluator."""

    artifact = LocalModel.resolve(
        config.unstructured.embedding, backend="sentence-transformers", device=config.unstructured.device
    )
    embedding_model = EmbeddingResolver.from_local_model(artifact)
    store = Neo4jVectorStoreAdapter(
        Neo4jVectorStoreConfig(
            uri=runtime.neo4j_uri,
            user=runtime.neo4j_user,
            password=runtime.neo4j_password,
            database=runtime.neo4j_database,
            index_name="kg_publication_vector_index",
            node_label="KGPublicationVector",
            dimensions=384,
        )
    )
    vector_backend = Neo4jVectorWorkloadBackend(
        store=store,
        embedding_model=embedding_model,
        model_id=artifact.model_version,
    )
    graph_backend = Neo4jGraphWorkloadBackend(
        Neo4jGraphWorkloadConfig(
            uri=runtime.neo4j_uri,
            user=runtime.neo4j_user,
            password=runtime.neo4j_password,
            database=runtime.neo4j_database,
            snapshot_namespace="kg_publication",
        )
    )
    return GraphBoundIntendedUseEvaluator(
        runner=GraphWorkloadRunner(
            graph_backend=graph_backend,
            vector_backend=vector_backend,
        )
    )


def _catalog_from_config(config: DataToKGConfig) -> SourceCatalog:
    catalog = SourceCatalog()
    for table in config.structured.tables:
        catalog.declare(
            TableDeclaration(
                table_name=table.table_name,
                record_type=table.record_type,
                primary_key=list(table.primary_key),
                alternate_keys=[
                    list(key) for key in table.alternate_keys
                ],
                foreign_keys=[
                    DeclaredForeignKey(
                        columns=list(foreign_key.columns),
                        target_table=foreign_key.target_table,
                        target_key=list(foreign_key.target_key),
                        relationship_name=foreign_key.relationship_name,
                    )
                    for foreign_key in table.foreign_keys
                ],
                **table.modelling(),
                origin="user",
            )
        )
    return catalog


def _evaluation_suite(
    suite: EvaluationSuiteInput,
) -> VersionedGraphEvaluationSuite | None:
    """Resolve one sealed graph-bound suite without changing its trust status."""

    if suite is None:
        return None
    if isinstance(suite, VersionedGraphEvaluationSuite):
        return suite
    return VersionedGraphEvaluationSuite.from_path(suite)


def _validated_technique(source_format: str, technique: str | None) -> str | None:
    """Validate technique names instead of silently selecting another mapper."""

    normalized = (technique or "").strip().lower() or None
    allowed = _TECHNIQUES_BY_SOURCE_TYPE.get(
        source_format,
        _UNSTRUCTURED_TECHNIQUES if source_format in _TEXT_SOURCE_TYPES else frozenset(),
    )
    if normalized is not None and normalized not in allowed:
        raise ValueError(
            f"technique {technique!r} is not valid for {source_format!r}; "
            f"allowed values: {', '.join(sorted(allowed)) or '(none)'}"
        )
    return normalized


def _is_source_record_sequence(value: object) -> TypeGuard[Sequence[SourceRecord]]:
    if isinstance(value, str | Path):
        return False
    return isinstance(value, Sequence) and all(isinstance(item, SourceRecord) for item in value)


__all__ = [
    "construct_kg",
    "default_workflow_for_source_type",
    "draft_workflow_for_source_type",
    "load_sources",
    "profile_dataset",
]
