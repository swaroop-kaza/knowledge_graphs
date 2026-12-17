"""Extensible loader adapters for optional data sources."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from knowledge_graphs.capabilities.document_ingestion.common import (
    attach_source_evidence,
    file_location,
    normalize_rows,
)
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.models import SourceRecord


@variant(
    "document_ingestion",
    "source_connectors",
    name="jsonld_loader",
    role="loader",
    kind="ontology",
    inputs=('jsonld',),
)
class JSONLDLoader:
    name = "jsonld_loader"
    source_type = "jsonld"

    def load(self, path: str | Path) -> list[SourceRecord]:
        jsonld_path = Path(path)
        payload = json.loads(jsonld_path.read_text(encoding="utf-8"))
        source = SourceRecord.from_json(
            payload,
            source_name=str(jsonld_path),
            metadata={
                "loader": self.name,
                "jsonld_context": payload.get("@context") if isinstance(payload, dict) else None,
                "jsonld_payload": payload,
            },
        ).model_copy(update={"source_type": self.source_type})
        attach_source_evidence(
            source,
            location=file_location(jsonld_path, kind="jsonld_document"),
            text=f"{jsonld_path.name}: JSON-LD document",
        )
        return [source]


@variant(
    "document_ingestion",
    "source_connectors",
    name="event_payload_loader",
    role="loader",
    kind="deterministic",
    inputs=('event_payload',),
)
class EventPayloadLoader:
    name = "event_payload_loader"
    source_type = "event_payload"

    def load(self, path: str | Path) -> list[SourceRecord]:
        event_path = Path(path)
        payload = json.loads(event_path.read_text(encoding="utf-8"))
        records = _event_records(payload)
        source = SourceRecord.from_rows(
            normalize_rows(records),
            source_type=self.source_type,
            source_name=str(event_path),
            metadata={
                "loader": self.name,
                "event_count": len(records),
                "json_payload": payload,
                "stream_name": payload.get("stream") if isinstance(payload, dict) else None,
            },
        )
        attach_source_evidence(
            source,
            location=file_location(event_path, kind="event_payload_file", event_count=len(records)),
            text=f"{event_path.name}: {len(records)} event payloads",
        )
        return [source]


def _event_records(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [dict(item) for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        for key in ("events", "data", "records", "items"):
            value = payload.get(key)
            if isinstance(value, list):
                return [dict(item) for item in value if isinstance(item, dict)]
        return [payload]
    return [{"value": payload}]


__all__ = [
    "EventPayloadLoader",
    "JSONLDLoader",
]
