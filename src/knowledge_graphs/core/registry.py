"""The implementation registry: the one list of what this repository implements.

Every implementation is a *variant*: one class (or factory) registered once, under
one unique name, as a method for exactly one taxonomy *technique* of one taxonomy
*capability*. Benchmarks, tests, the CLI and the research atlas all read this
registry; nothing else lists techniques.

The registry refuses duplication it can detect:

- a second registration under a name that is already taken, and
- the same class registered under a second name (one class, many aliases).

Several variants may realise the same technique when they are different methods
(for example RapidFuzz and alias-table matching are both rule-based matching).
Domains, datasets and recipes are configuration, not variants.

    @variant(
        "entity_extraction", "zero_shot_ner",
        name="gliner_entity_extractor", role="extractor", kind="ml",
        inputs=("text",), requires=("gliner",), sources=["s1a2b3c4d5e6"],
    )
    class GlinerMentionDetector: ...
"""

from __future__ import annotations

import importlib
import pkgutil
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal

Backend = Literal["native", "adapter"]
Status = Literal["planned", "partial", "implemented"]
Kind = Literal["deterministic", "rules", "ontology", "nlp", "ml", "embedding", "llm", "hybrid", "human"]

# What a variant does in a construction run, and the port it must implement.
# ``None`` means the role has no shared interface (each class documents its own).
ROLES: dict[str, tuple[str, str] | None] = {
    "loader": ("knowledge_graphs.capabilities.document_ingestion.port", "SourceLoader"),
    "mapper": ("knowledge_graphs.capabilities.structured_mapping.port", "SourceMapper"),
    "extractor": ("knowledge_graphs.capabilities.entity_extraction.port", "EntityExtractor"),
    "mention_detector": ("knowledge_graphs.capabilities.construction_pipeline.unstructured_pipeline", "MentionDetector"),
    "resolver": ("knowledge_graphs.capabilities.entity_resolution.port", "EntityResolver"),
    "validator": ("knowledge_graphs.capabilities.validation_constraints.port", "GraphValidator"),
    "rdf_validator": None,
    "exporter": ("knowledge_graphs.capabilities.graph_storage.port", "GraphWriter"),
    "enricher": ("knowledge_graphs.capabilities.graph_analytics.port", "GraphEnricher"),
    "metric": ("knowledge_graphs.capabilities.evaluation_metrics.port", "MetricSuite"),
    "evaluator": None,
    "linker": None,
    "profiler": None,
    "schema": None,
    "graph_builder": None,
    "store": None,
    "retriever": None,
    "graph_retriever": ("knowledge_graphs.capabilities.graphrag.port", "GraphRetriever"),
    "question_answerer": ("knowledge_graphs.capabilities.kgqa.port", "QuestionAnswerer"),
    "preprocessor": ("knowledge_graphs.capabilities.document_ingestion.port", "SourcePreprocessor"),
    "dataset_loader": ("knowledge_graphs.capabilities.benchmark_datasets.port", "BenchmarkDatasets"),
    "query_engine": ("knowledge_graphs.capabilities.graph_query.port", "QueryEngine"),
    "reference_graph": ("knowledge_graphs.capabilities.open_knowledge_graphs.port", "ReferenceKG"),
    "ontology_projection": ("knowledge_graphs.capabilities.ontology_schema.port", "OntologyProjection"),
    "semantic_layer": ("knowledge_graphs.capabilities.semantic_layer_governance.port", "SemanticLayer"),
    "fact_verifier": ("knowledge_graphs.capabilities.fact_verification.port", "FactVerifier"),
    "agent_tools": ("knowledge_graphs.capabilities.agent_tool_interface.port", "GraphTools"),
    "memory": ("knowledge_graphs.capabilities.agent_memory.port", "Memory"),
    "pipeline": None,
    "operations": None,
}


class DuplicateImplementation(ValueError):
    """A name or class is already registered; extend that variant instead of adding another."""


class UnknownTaxonomyTerm(ValueError):
    """The capability or technique is not in catalog/taxonomy.yaml."""


@dataclass(frozen=True)
class VariantSpec:
    capability: str
    technique: str
    name: str
    backend: Backend
    factory: Callable[..., Any]
    sources: tuple[str, ...] = ()
    requires: tuple[str, ...] = ()
    module: str = ""
    role: str = "pipeline"
    kind: Kind = "deterministic"
    inputs: tuple[str, ...] = ()

    @property
    def qualname(self) -> str:
        return getattr(self.factory, "__qualname__", repr(self.factory))


@dataclass
class Registry:
    _variants: dict[str, VariantSpec] = field(default_factory=dict)

    def register(self, spec: VariantSpec) -> VariantSpec:
        existing = self._variants.get(spec.name)
        if existing is not None:
            if existing.factory is spec.factory:
                return existing  # the same module imported twice
            raise DuplicateImplementation(
                f"variant name {spec.name!r} is already taken by {existing.module}.{existing.qualname}; "
                f"choose another name or extend that variant instead of adding {spec.module}.{spec.qualname}"
            )
        for other in self._variants.values():
            if other.factory is spec.factory:
                raise DuplicateImplementation(
                    f"{spec.module}.{spec.qualname} is already registered as {other.name!r}; "
                    f"one class is one variant (do not register {spec.name!r} as an alias)"
                )
        if spec.role not in ROLES:
            raise ValueError(f"{spec.name}: unknown role {spec.role!r}; expected one of {sorted(ROLES)}")
        self._variants[spec.name] = spec
        return spec

    def variants(self, capability: str | None = None, *, technique: str | None = None) -> list[VariantSpec]:
        specs = sorted(self._variants.values(), key=lambda v: (v.capability, v.technique, v.name))
        return [
            v
            for v in specs
            if (capability is None or v.capability == capability) and (technique is None or v.technique == technique)
        ]

    def names(self) -> list[str]:
        return sorted(self._variants)

    def get(self, name: str) -> VariantSpec:
        try:
            return self._variants[name]
        except KeyError:
            raise KeyError(f"no variant named {name!r}; registered: {', '.join(self.names())}") from None

    def create(self, name: str, **kwargs: Any) -> Any:
        return self.get(name).factory(**kwargs)

    def by_role(self, role: str) -> list[VariantSpec]:
        return [v for v in self.variants() if v.role == role]

    def status(self, capability: str, techniques: list[str]) -> Status:
        done = {v.technique for v in self.variants(capability)}
        if not done:
            return "planned"
        return "implemented" if set(techniques) <= done else "partial"

    def check_against(self, capabilities: dict[str, list[str]]) -> list[str]:
        """Every registered variant must name a real capability and one of its techniques."""
        problems = []
        for spec in self._variants.values():
            if spec.capability not in capabilities:
                problems.append(f"{spec.module}.{spec.qualname}: unknown capability {spec.capability!r}")
            elif spec.technique not in capabilities[spec.capability]:
                problems.append(
                    f"{spec.module}.{spec.qualname}: technique {spec.technique!r} is not part of {spec.capability!r}"
                )
        return problems


REGISTRY = Registry()


def _snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z][a-z])|(?<=[a-z0-9])(?=[A-Z])", "_", name).lower()


def variant(
    capability: str,
    technique: str,
    *,
    name: str | None = None,
    role: str = "pipeline",
    kind: Kind = "deterministic",
    inputs: tuple[str, ...] | list[str] = (),
    backend: Backend = "native",
    sources: tuple[str, ...] | list[str] = (),
    requires: tuple[str, ...] | list[str] = (),
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Register a class or factory as one implementation of ``technique``.

    ``requires`` names what must be running or installed for a real run, such as
    ``"ollama"``, ``"neo4j"`` or a Hugging Face model id; the real-run test tier
    and ``kg-doctor`` read it.
    """

    def decorate(factory: Callable[..., Any]) -> Callable[..., Any]:
        REGISTRY.register(
            VariantSpec(
                capability=capability,
                technique=technique,
                name=name or _snake(getattr(factory, "__name__", repr(factory))),
                backend=backend,
                factory=factory,
                sources=tuple(sources),
                requires=tuple(requires),
                module=getattr(factory, "__module__", ""),
                role=role,
                kind=kind,
                inputs=tuple(inputs),
            )
        )
        return factory

    return decorate


def discover(package: str = "knowledge_graphs.capabilities") -> Registry:
    """Import every capability module so their ``@variant`` decorators run."""
    root = importlib.import_module(package)
    for info in pkgutil.walk_packages(root.__path__, prefix=f"{package}."):
        importlib.import_module(info.name)
    return REGISTRY
