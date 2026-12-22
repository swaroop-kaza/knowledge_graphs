"""PII redaction policy for logs, manifests, and source payloads."""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, ConfigDict

from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.models import JsonDict, SourceRecord


@variant(
    "privacy_federation",
    "privacy_preservation",
    name="pii_redaction_policy",
    role="operations",
    kind="rules",
    sources=[
        "sb7c7e276818",  # Social Network De-Anonymization and Privacy Inference with Knowledge Graph Model (2019)
        "sc0a27aa577e",  # Protecting Privacy in Knowledge Graphs With Personalized Anonymization (2024)
        "s1b4b828e06a",  # Ontology Alignment and PII for Financial Knowledge Graph Construction (2025)
    ],
)
class PIIRedactionPolicy(BaseModel):
    """Deterministic redaction rules for common sensitive values."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool = True
    replacement: str = "[REDACTED]"
    redact_emails: bool = True
    redact_phone_numbers: bool = True
    redact_ssn: bool = True
    redact_ip_addresses: bool = True
    redact_api_keys: bool = True
    transformation_version: str = "pii-redaction-v2"

    def redact_text(self, text: str) -> str:
        """Redact configured sensitive patterns from text."""

        if not self.enabled:
            return text

        redacted = text
        if self.redact_emails:
            redacted = re.sub(
                r"\b[\w.%+-]+@[\w.-]+\.[^\W\d_]{2,}\b",
                self.replacement,
                redacted,
            )
        if self.redact_phone_numbers:
            # With a country code any grouping is possible: +46 08-651 52 52, +351 (213) 466-111.
            redacted = re.sub(r"(?<![\w+])\+\d(?:[-.\s()/]*\d){8,14}(?!\d)", self.replacement, redacted)
            redacted = re.sub(
                r"(?<!\d)(?:\+?1[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}(?!\d)",
                self.replacement,
                redacted,
            )
        if self.redact_ssn:
            redacted = re.sub(r"\b\d{3}-\d{2}-\d{4}\b", self.replacement, redacted)
        if self.redact_ip_addresses:
            redacted = re.sub(
                r"\b(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}\b",
                self.replacement,
                redacted,
            )
        if self.redact_api_keys:
            redacted = re.sub(
                r"(?i)\b(api[_-]?key|token|secret|password)\s*[:=]\s*['\"]?[^'\"\s,;]+",
                lambda match: f"{match.group(1)}={self.replacement}",
                redacted,
            )
        return redacted

    def redact_value(self, value: Any) -> Any:
        """Recursively redact strings inside JSON-like values."""

        if isinstance(value, str):
            return self.redact_text(value)
        if isinstance(value, dict):
            return {key: self.redact_value(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self.redact_value(item) for item in value]
        if isinstance(value, tuple):
            return tuple(self.redact_value(item) for item in value)
        return value

    def redact_mapping(self, payload: JsonDict) -> JsonDict:
        """Return a redacted copy of a mapping."""

        return {key: self.redact_value(value) for key, value in payload.items()}

    def redact_source_record(self, source: SourceRecord) -> SourceRecord:
        """Return a redacted snapshot without reusing a mutated source version."""

        metadata = self.redact_mapping(source.metadata)
        redacted_content = (
            self.redact_text(source.content) if source.content is not None else None
        )
        redacted_records = [self.redact_mapping(row) for row in source.records]
        snapshot_mutated = (
            redacted_content != source.content or redacted_records != source.records
        )
        if self.enabled:
            # Mappers use this marker to avoid treating a shared replacement
            # value as an authoritative key. It contains no original PII.
            metadata["_pii_redaction"] = {
                "applied": True,
                "replacement": self.replacement,
                "identity_policy": "redacted_keys_require_row_scoped_fallback",
                "snapshot_mutated": snapshot_mutated,
                "transformation_version": self.transformation_version,
            }
        if snapshot_mutated:
            return source.derive_snapshot(
                content=redacted_content,
                records=redacted_records,
                metadata=metadata,
                transformation="pii_redaction",
                transformation_version=self.transformation_version,
            )
        return source.model_copy(
            update={
                "content": redacted_content,
                "records": redacted_records,
                "metadata": metadata,
            }
        )


__all__ = ["PIIRedactionPolicy"]
