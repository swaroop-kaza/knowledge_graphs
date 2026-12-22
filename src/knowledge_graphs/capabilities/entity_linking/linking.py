"""External entity linking and semantic entity resolution adapters."""

from __future__ import annotations

import json
import os
import urllib.parse
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field

from knowledge_graphs.capabilities.entity_resolution.common import (
    MergeDecision,
    apply_merge_decisions,
    current_canonical_name,
    resolution_key,
)
from knowledge_graphs.capabilities.open_knowledge_graphs.port import ReferenceKG
from knowledge_graphs.common.http import request, verified_tls_context
from knowledge_graphs.common.numbers import unit_score
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.models import ConstructionBatch, EntityCandidate, JsonDict

_HTTP_USER_AGENT = os.environ.get("KG_HTTP_USER_AGENT", "knowledge-graphs-research/0.1 (entity linking)")


class JsonTransport(Protocol):
    """Minimal injectable JSON transport for external linking services."""

    def __call__(
        self,
        url: str,
        *,
        params: JsonDict | None = None,
        method: str = "GET",
        headers: dict[str, str] | None = None,
        body: bytes | None = None,
        timeout_seconds: float = 30.0,
    ) -> JsonDict:
        """Return decoded JSON for an HTTP-like request."""


class WikidataLinkerConfig(BaseModel):
    """Configuration for Wikidata wbsearchentities linking."""

    model_config = ConfigDict(extra="forbid")

    endpoint_url: str = "https://www.wikidata.org/w/api.php"
    language: str = "en"
    limit: int = Field(default=5, ge=1, le=50)
    min_confidence: float = Field(default=0.72, ge=0.0, le=1.0)
    review_threshold: float = Field(default=0.90, ge=0.0, le=1.0)
    timeout_seconds: float = Field(default=30.0, gt=0.0)


class DBpediaLinkerConfig(BaseModel):
    """Configuration for DBpedia Lookup linking."""

    model_config = ConfigDict(extra="forbid")

    endpoint_url: str = "https://lookup.dbpedia.org/api/search"
    limit: int = Field(default=5, ge=1, le=50)
    min_confidence: float = Field(default=0.70, ge=0.0, le=1.0)
    review_threshold: float = Field(default=0.88, ge=0.0, le=1.0)
    timeout_seconds: float = Field(default=30.0, gt=0.0)


class OpenRefineReconcilerConfig(BaseModel):
    """Configuration for an OpenRefine Reconciliation API v0.2 service."""

    model_config = ConfigDict(extra="forbid")

    endpoint_url: str = "https://wikidata-reconciliation.wmcloud.org/en/api"
    limit: int = Field(default=3, ge=1, le=50)
    type_map: dict[str, str] = Field(default_factory=dict)
    min_confidence: float = Field(default=0.75, ge=0.0, le=1.0)
    review_threshold: float = Field(default=0.92, ge=0.0, le=1.0)
    timeout_seconds: float = Field(default=30.0, gt=0.0)
    merge_on_match: bool = True


class _LinkerConfig(Protocol):
    @property
    def min_confidence(self) -> float:
        """Candidates scoring below this are dropped."""

    @property
    def review_threshold(self) -> float:
        """Links scoring below this are marked for human review."""


class _KnowledgeBaseLinker:
    """The one ``resolve`` of every knowledge-base linker; each knowledge base supplies only its lookup.

    A linker sets ``name``, ``technique``, ``knowledge_base`` and a ``config``
    with ``min_confidence`` and ``review_threshold``, and implements ``_search``
    (the raw hits for a name) and ``_candidate`` (one hit as a candidate record).
    """

    name: str
    technique: str
    knowledge_base: str
    config: _LinkerConfig

    def resolve(self, batch: ConstructionBatch) -> ConstructionBatch:
        linked_entities: list[EntityCandidate] = []
        audit: list[JsonDict] = []
        for entity in batch.entities:
            results = self._search(current_canonical_name(entity))
            candidates = [self._candidate(entity, item) for item in results]
            candidates = [item for item in candidates if item["confidence"] >= self.config.min_confidence]
            linked_entities.append(
                _attach_external_link(entity, self.knowledge_base, candidates, self.name, self.technique)
            )
            if candidates:
                audit.append(
                    _external_link_audit(entity, candidates[0], self.knowledge_base, self.name, self.technique)
                )
        return _batch_with_external_audit(batch, linked_entities, audit, self.name)

    def _search(self, text: str) -> list[JsonDict]:
        raise NotImplementedError

    def _candidate(self, entity: EntityCandidate, item: JsonDict) -> JsonDict:
        raise NotImplementedError

    def _candidate_record(
        self,
        entity: EntityCandidate,
        item: JsonDict,
        *,
        identifier: str,
        label: str,
        description: str,
        url: str,
    ) -> JsonDict:
        confidence = _label_confidence(entity.name, label)
        return {
            "id": identifier,
            "label": label,
            "description": description,
            "url": url,
            "confidence": confidence,
            "review_required": confidence < self.config.review_threshold,
            "raw": item,
        }


@variant(
    "entity_linking",
    "candidate_generation",
    name="wikidata_linker",
    role="linker",
    kind="rules",
    requires=('network',),
    sources=[
        "sbfe81b55876",  # Encoding Knowledge Graph Entity Aliases in Attentive Neural Network for Wikidata Entity Linking (2019)
        "sd7326579d82",  # Entity Linking as a Population Mechanism for Skill Ontologies: Evaluating the Use of ESCO and W (2021)
        "sf07668daf6b",  # Context-aware Entity Linking with Attentive Neural Networks on Wikidata Knowledge Graph (2019)
    ],
)
class WikidataLinker(_KnowledgeBaseLinker):
    """Attach Wikidata candidate links to entity candidates.

    With a ``reference`` graph the candidates come from that local copy and nothing is sent
    anywhere: the same names always get the same answer, which the live search does not promise.
    """

    name = "wikidata_linker"
    technique = "wikidata_external_kb_linking"
    knowledge_base = "wikidata"
    config: WikidataLinkerConfig

    def __init__(
        self,
        config: WikidataLinkerConfig | None = None,
        *,
        transport: JsonTransport | None = None,
        reference: ReferenceKG | None = None,
    ) -> None:
        self.config = config or WikidataLinkerConfig()
        self.transport = transport or http_json_transport
        self.reference = reference

    def _search(self, text: str) -> list[JsonDict]:
        if self.reference is not None:
            return [
                {
                    "id": match.entity.entity_id,
                    "label": match.entity.label,
                    "description": match.entity.description,
                    "concepturi": match.entity.iri,
                    "match": {"type": match.kind, "text": match.matched},
                }
                for match in self.reference.lookup(text, limit=self.config.limit)
            ]
        payload = self.transport(
            self.config.endpoint_url,
            params={
                "action": "wbsearchentities",
                "format": "json",
                "language": self.config.language,
                "uselang": self.config.language,
                "type": "item",
                "limit": self.config.limit,
                "search": text,
            },
            timeout_seconds=self.config.timeout_seconds,
        )
        results = payload.get("search", [])
        return [dict(item) for item in results if isinstance(item, dict)]

    def _candidate(self, entity: EntityCandidate, item: JsonDict) -> JsonDict:
        label = str(item.get("label") or item.get("title") or "")
        identifier = str(item.get("id") or item.get("title") or "")
        url = str(item.get("concepturi") or item.get("url") or f"https://www.wikidata.org/wiki/{identifier}")
        return self._candidate_record(
            entity, item, identifier=identifier, label=label, description=str(item.get("description", "")), url=url
        )


@variant(
    "entity_linking",
    "candidate_generation",
    name="dbpedia_linker",
    role="linker",
    kind="rules",
    requires=('network',),
    sources=[
        "sf260af3f531",  # anas-azdad/DBpedia-Spotlight-Tutorial
        "saa954812308",  # Mohamed-Elsafty23/DBpedia_KGQA
    ],
)
class DBpediaLinker(_KnowledgeBaseLinker):
    """Attach DBpedia Lookup candidate links to entity candidates."""

    name = "dbpedia_linker"
    technique = "dbpedia_external_kb_linking"
    knowledge_base = "dbpedia"
    config: DBpediaLinkerConfig

    def __init__(
        self,
        config: DBpediaLinkerConfig | None = None,
        *,
        transport: JsonTransport | None = None,
    ) -> None:
        self.config = config or DBpediaLinkerConfig()
        self.transport = transport or http_json_transport

    def _search(self, text: str) -> list[JsonDict]:
        payload = self.transport(
            self.config.endpoint_url,
            params={
                "query": text,
                "maxResults": self.config.limit,
                "format": "json",
            },
            headers={"Accept": "application/json"},
            timeout_seconds=self.config.timeout_seconds,
        )
        if isinstance(payload.get("docs"), list):
            return [dict(item) for item in payload["docs"] if isinstance(item, dict)]
        if isinstance(payload.get("results"), list):
            return [dict(item) for item in payload["results"] if isinstance(item, dict)]
        return []

    def _candidate(self, entity: EntityCandidate, item: JsonDict) -> JsonDict:
        label = _first_value(item.get("label") or item.get("label.value") or item.get("name"))
        resource = _first_value(item.get("resource") or item.get("uri") or item.get("id"))
        comment = _first_value(item.get("comment") or item.get("description"))
        return self._candidate_record(entity, item, identifier=resource, label=label, description=comment, url=resource)


@variant(
    "entity_linking",
    "candidate_generation",
    name="openrefine_reconciler",
    role="linker",
    kind="human",
    requires=('network',),
    sources=[
        "se2721efc043",  # amundfr/bert_ned
        "s074a011418d",  # Nasser-Alkhulaifi/uncertainty-aware-cti-linking
    ],
)
class OpenRefineReconciler:
    """Reconcile entities through an OpenRefine/W3C reconciliation service."""

    name = "openrefine_reconciler"
    technique = "openrefine_style_reconciliation"

    def __init__(
        self,
        config: OpenRefineReconcilerConfig | None = None,
        *,
        transport: JsonTransport | None = None,
    ) -> None:
        self.config = config or OpenRefineReconcilerConfig()
        self.transport = transport or http_json_transport

    def resolve(self, batch: ConstructionBatch) -> ConstructionBatch:
        query_index: dict[str, EntityCandidate] = {}
        queries: JsonDict = {}
        for index, entity in enumerate(batch.entities):
            query_id = f"q{index}"
            query_index[query_id] = entity
            query: JsonDict = {
                "query": current_canonical_name(entity),
                "limit": self.config.limit,
            }
            semantic_type = (
                str(entity.properties.get("semantic_entity_type", ""))
                if entity.entity_type == "CanonicalEntity"
                else entity.entity_type
            )
            if type_id := self.config.type_map.get(semantic_type):
                query["type"] = type_id
            queries[query_id] = query

        payload = self.transport(
            self.config.endpoint_url,
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"},
            body=urllib.parse.urlencode({"queries": json.dumps(queries)}).encode("utf-8"),
            timeout_seconds=self.config.timeout_seconds,
        )

        prelinked_entities: list[EntityCandidate] = []
        decisions: dict[str, MergeDecision] = {}
        audit: list[JsonDict] = []
        for query_id, entity in query_index.items():
            result_payload = payload.get(query_id, {})
            results = result_payload.get("result", []) if isinstance(result_payload, dict) else []
            candidates = [
                self._candidate(entity, item)
                for item in results
                if isinstance(item, dict)
            ]
            candidates = [item for item in candidates if item["confidence"] >= self.config.min_confidence]
            prelinked_entities.append(
                _attach_external_link(entity, "openrefine", candidates, self.name, self.technique)
            )
            if not candidates:
                continue
            best = candidates[0]
            audit.append(_external_link_audit(entity, best, "openrefine", self.name, self.technique))
            if self.config.merge_on_match:
                decisions[entity.candidate_id] = MergeDecision(
                    candidate_id=entity.candidate_id,
                    canonical_key=f"openrefine:{best['id']}",
                    canonical_name=str(best["label"] or entity.name),
                    confidence=float(best["confidence"]),
                    review_required=bool(best["review_required"]),
                    reason="openrefine_reconciliation_match",
                )

        prelinked_batch = batch.model_copy(
            update={
                "entities": prelinked_entities,
                "metadata": {
                    **batch.metadata,
                    "external_linking_audit": [*list(batch.metadata.get("external_linking_audit", [])), *audit],
                    "resolver": self.name,
                },
            }
        )
        if decisions:
            return apply_merge_decisions(
                prelinked_batch,
                decisions,
                resolver_name=self.name,
                resolver_technique=self.technique,
            )
        return prelinked_batch

    def _candidate(self, entity: EntityCandidate, item: JsonDict) -> JsonDict:
        label = str(item.get("name") or item.get("label") or "")
        identifier = str(item.get("id") or item.get("identifier") or "")
        raw_score = item.get("score", 0.0)
        score = unit_score(raw_score)
        confidence = max(score, _label_confidence(entity.name, label) if label else 0.0)
        return {
            "id": identifier,
            "label": label,
            "description": str(item.get("description", "")),
            "type": item.get("type", []),
            "url": str(item.get("url", "")),
            "confidence": confidence,
            "review_required": confidence < self.config.review_threshold or not bool(item.get("match", False)),
            "match": bool(item.get("match", False)),
            "raw": item,
        }


def http_json_transport(
    url: str,
    *,
    params: JsonDict | None = None,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
    timeout_seconds: float = 30.0,
) -> JsonDict:
    """The external linkers' JSON transport: the shared HTTP client, certifi-verified TLS, a polite User-Agent."""

    return request(
        url,
        method=method,
        params=params,
        headers={"Accept": "application/json", "User-Agent": _HTTP_USER_AGENT, **(headers or {})},
        data=body,
        timeout=timeout_seconds,
        tls_context=verified_tls_context(),
    ).json()


def _attach_external_link(
    entity: EntityCandidate,
    provider: str,
    candidates: list[JsonDict],
    resolver_name: str,
    resolver_technique: str,
) -> EntityCandidate:
    if not candidates:
        return entity
    best = candidates[0]
    existing_links = list(entity.properties.get("external_links", []))
    properties = {
        **entity.properties,
        "external_links": [
            *existing_links,
            {
                "provider": provider,
                "id": best["id"],
                "label": best["label"],
                "url": best.get("url", ""),
                "confidence": round(float(best["confidence"]), 6),
                "review_required": bool(best["review_required"]),
                "candidates": candidates,
            },
        ],
        f"{provider}_id": best["id"],
        f"{provider}_label": best["label"],
        f"{provider}_url": best.get("url", ""),
        f"{provider}_confidence": round(float(best["confidence"]), 6),
        f"{provider}_review_required": bool(best["review_required"]),
        "resolver": resolver_name,
        "resolution_method": resolver_technique,
    }
    return entity.model_copy(update={"properties": properties})


def _batch_with_external_audit(
    batch: ConstructionBatch,
    entities: list[EntityCandidate],
    audit: list[JsonDict],
    resolver_name: str,
) -> ConstructionBatch:
    return batch.model_copy(
        update={
            "entities": entities,
            "metadata": {
                **batch.metadata,
                "external_linking_audit": [*list(batch.metadata.get("external_linking_audit", [])), *audit],
                "resolver": resolver_name,
            },
        }
    )


def _external_link_audit(
    entity: EntityCandidate,
    best: JsonDict,
    provider: str,
    resolver_name: str,
    technique: str,
) -> JsonDict:
    return {
        "candidate_id": entity.candidate_id,
        "entity_name": entity.name,
        "provider": provider,
        "external_id": best.get("id", ""),
        "external_label": best.get("label", ""),
        "external_url": best.get("url", ""),
        "confidence": round(float(best.get("confidence", 0.0)), 6),
        "review_required": bool(best.get("review_required", True)),
        "resolver": resolver_name,
        "method": technique,
    }


def _first_value(value: object) -> str:
    if isinstance(value, list):
        return str(value[0]) if value else ""
    if isinstance(value, dict):
        return str(value.get("value", ""))
    return str(value or "")


def _label_confidence(left: str, right: str) -> float:
    left_key = resolution_key(left)
    right_key = resolution_key(right)
    if not left_key or not right_key:
        return 0.0
    if left_key == right_key:
        return 1.0
    try:
        from rapidfuzz import fuzz
    except ImportError:
        left_tokens = set(left_key.split())
        right_tokens = set(right_key.split())
        overlap = len(left_tokens & right_tokens) / max(1, len(left_tokens | right_tokens))
        contains = 0.9 if left_key in right_key or right_key in left_key else 0.0
        return max(overlap, contains)
    return float(fuzz.WRatio(left_key, right_key)) / 100.0


__all__ = [
    "DBpediaLinker",
    "DBpediaLinkerConfig",
    "JsonTransport",
    "OpenRefineReconciler",
    "OpenRefineReconcilerConfig",
    "WikidataLinker",
    "WikidataLinkerConfig",
    "http_json_transport",
]
