"""JSON source loader."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from knowledge_graphs.capabilities.document_ingestion.common import (
    attach_source_evidence,
    file_location,
)
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.models import SourceRecord


@variant(
    "document_ingestion",
    "source_connectors",
    name="json_loader",
    role="loader",
    kind="deterministic",
    inputs=('json',),
)
class JsonLoader:
    """Load JSON files into source records."""

    name = "json_loader"
    source_type = "json"

    def load(self, path: str | Path) -> list[SourceRecord]:
        json_path = Path(path)
        with json_path.open(encoding="utf-8") as handle:
            payload: Any = json.load(handle)
        source = SourceRecord.from_json(
            payload,
            source_name=str(json_path),
            metadata={"loader": self.name},
        )
        attach_source_evidence(
            source,
            location=file_location(json_path, kind="json_file"),
            text=json_path.name,
            metadata={
                "payload_type": type(payload).__name__,
                "record_count": len(payload) if isinstance(payload, list) else None,
            },
        )
        return [source]
