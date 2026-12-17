"""Standards-based RDF, JSON-LD, and virtual KG mapping adapters."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Literal

from knowledge_graphs.core.errors import AdapterNotConfigured
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.models import (
    ConstructionBatch,
    EvidenceRef,
    GraphFact,
    JsonDict,
    SourceRecord,
)


@dataclass(frozen=True, slots=True)
class JSONLDMappingConfig:
    """JSON-LD mapper configuration."""

    base_iri: str | None = None
    schema_version: str = "v1"
    named_graph: str | None = None


@variant(
    "structured_mapping",
    "json_xml_mapping",
    name="jsonld_mapper",
    role="mapper",
    kind="ontology",
    inputs=('jsonld',),
    sources=[
        "s18c4dce9366",  # Redis based NLP pipeline: end to end from JSON to Knowledge Graph (2020)
        "s12f8465e5df",  # Converting JSON into knowledge graphs
        "sc524159a943",  # Kùzu Inc. on LinkedIn: Turn your JSON data into a graph with Kùzu
    ],
)
class JSONLDMapper:
    """Expand JSON-LD and generate evidence-backed RDF graph facts."""

    name = "jsonld_mapper"
    technique = "jsonld_expansion_to_rdf_dataset"

    def __init__(self, config: JSONLDMappingConfig | None = None) -> None:
        self.config = config or JSONLDMappingConfig()

    def expand(self, payload: JsonDict | list[JsonDict]) -> Any:
        """Return standards-compliant JSON-LD expansion using mandatory PyLD."""

        try:
            from pyld import jsonld
        except ImportError as exc:
            raise AdapterNotConfigured(
                "JSON-LD expansion requires the mandatory pyld runtime dependency."
            ) from exc
        return jsonld.expand(payload)

    def map_source(self, source: SourceRecord) -> ConstructionBatch:
        payload = _payload_from_source(source)
        evidence = EvidenceRef.build(
            source,
            location={"kind": "jsonld_document"},
            text=source.content or json.dumps(payload, sort_keys=True),
            metadata={"standard": "JSON-LD"},
        )
        facts = self._facts_from_rdflib(payload, source, evidence)
        expanded = self.expand(payload)
        return ConstructionBatch(
            source_records=[source],
            facts=facts,
            metadata={
                "mapper": self.name,
                "standard": "JSON-LD",
                "expanded": expanded,
                "rdf_dataset_graph": self.config.named_graph,
                "generated_facts": len(facts),
            },
        )

    def _facts_from_rdflib(
        self,
        payload: JsonDict | list[JsonDict],
        source: SourceRecord,
        evidence: EvidenceRef,
    ) -> list[GraphFact]:
        try:
            from rdflib import ConjunctiveGraph
            from rdflib import Literal as RDFLiteral
        except ImportError as exc:
            raise AdapterNotConfigured("JSON-LD RDF dataset generation requires rdflib.") from exc

        graph = ConjunctiveGraph()
        graph.parse(data=json.dumps(payload), format="json-ld", publicID=self.config.base_iri)
        facts: list[GraphFact] = []
        for context in graph.contexts():
            graph_name = str(context.identifier)
            if graph_name.startswith("N"):
                graph_name = self.config.named_graph or "urn:kg:graph:jsonld"
            for subject, predicate, obj in context:
                object_type: Literal["iri", "literal"] = "literal" if isinstance(obj, RDFLiteral) else "iri"
                facts.append(
                    GraphFact.build(
                        subject=str(subject),
                        predicate=str(predicate),
                        object=str(obj),
                        evidence=[evidence],
                        extractor_name=self.name,
                        technique=self.technique,
                        schema_version=self.config.schema_version,
                        properties={
                            "rdf_subject_iri": str(subject),
                            "rdf_predicate_iri": str(predicate),
                            "rdf_object": str(obj),
                            "rdf_object_type": object_type,
                            "rdf_datatype": str(obj.datatype) if isinstance(obj, RDFLiteral) and obj.datatype else None,
                            "rdf_language": obj.language if isinstance(obj, RDFLiteral) else None,
                            "rdf_graph": graph_name,
                            "standard": "JSON-LD",
                        },
                        provenance_metadata={"standard": "JSON-LD", "source_name": source.source_name},
                    )
                )
        return facts


def _payload_from_source(source: SourceRecord) -> JsonDict | list[JsonDict]:
    if "json_payload" in source.metadata:
        payload = source.metadata["json_payload"]
    elif source.content:
        payload = json.loads(source.content)
    elif source.records:
        payload = source.records
    else:
        payload = {}
    if isinstance(payload, dict | list):
        return payload
    return {"value": payload}


__all__ = [
    "JSONLDMapper",
    "JSONLDMappingConfig",
]
