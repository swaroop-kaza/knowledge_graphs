"""Source loader plugin interface."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from knowledge_graphs.domain.models import SourceRecord


@runtime_checkable
class SourceLoader(Protocol):
    """Load raw data into normalized source records."""

    name: str
    source_type: str

    def load(self, path: str | Path) -> list[SourceRecord]:
        """Load source records from a path."""
        ...


@runtime_checkable
class SourcePreprocessor(Protocol):
    """Normalize, segment, clean, or enrich source records before extraction."""

    name: str

    def preprocess(self, source: SourceRecord) -> list[SourceRecord]:
        """Return preprocessed records."""
        ...
