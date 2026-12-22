"""The projection port: one ontology, written in the vocabulary language a consumer needs."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from knowledge_graphs.domain.modeling import OntologySchema


@runtime_checkable
class OntologyProjection(Protocol):
    """Writes the part of an ontology its language can express, and nothing the ontology does not say."""

    name: str

    def project(self, ontology: OntologySchema) -> str:
        """``ontology`` as Turtle, the same text for the same ontology."""


__all__ = ["OntologyProjection"]
