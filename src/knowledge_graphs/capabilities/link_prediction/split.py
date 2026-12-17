"""Train/validation/test edge splits for link prediction, with sampled non-edges."""

from __future__ import annotations

import random
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field

from knowledge_graphs.domain.graph_objects import PropertyGraph
from knowledge_graphs.domain.models import JsonDict


@dataclass(frozen=True, slots=True)
class EdgeSplitConfig:
    """Train/validation/test split configuration for link prediction/GNN work."""

    validation_fraction: float = 0.2
    test_fraction: float = 0.0
    seed: int = 13
    include_negative_edges: bool = True
    negative_ratio: float = 1.0


class EdgeSplit(BaseModel):
    """Deterministic edge split payload."""

    model_config = ConfigDict(extra="forbid")

    train_edges: list[tuple[str, str, str]] = Field(default_factory=list)
    validation_edges: list[tuple[str, str, str]] = Field(default_factory=list)
    test_edges: list[tuple[str, str, str]] = Field(default_factory=list)
    negative_validation_edges: list[tuple[str, str]] = Field(default_factory=list)
    metadata: JsonDict = Field(default_factory=dict)


class GraphTrainValidationSplitter:
    """Create deterministic train/validation/test edge splits."""

    name = "graph_train_validation_splitter"

    def __init__(self, config: EdgeSplitConfig | None = None) -> None:
        self.config = config or EdgeSplitConfig()

    def split(self, graph: PropertyGraph) -> EdgeSplit:
        rng = random.Random(self.config.seed)  # noqa: S311 (seeded, for a reproducible sample; never a secret)
        edges = sorted((edge.source_id, edge.target_id, edge.type) for edge in graph.edges)
        rng.shuffle(edges)
        validation_count = int(round(len(edges) * self.config.validation_fraction))
        test_count = int(round(len(edges) * self.config.test_fraction))
        validation_edges = edges[:validation_count]
        test_edges = edges[validation_count : validation_count + test_count]
        train_edges = edges[validation_count + test_count :]
        negatives = self._negative_edges(graph, len(validation_edges), rng) if self.config.include_negative_edges else []
        return EdgeSplit(
            train_edges=train_edges,
            validation_edges=validation_edges,
            test_edges=test_edges,
            negative_validation_edges=negatives,
            metadata={
                "seed": self.config.seed,
                "validation_fraction": self.config.validation_fraction,
                "test_fraction": self.config.test_fraction,
                "edge_count": len(edges),
            },
        )

    def _negative_edges(self, graph: PropertyGraph, positive_count: int, rng: random.Random) -> list[tuple[str, str]]:
        node_ids = sorted(node.node_id for node in graph.nodes)
        existing = {(edge.source_id, edge.target_id) for edge in graph.edges}
        target_count = int(round(positive_count * self.config.negative_ratio))
        negatives: list[tuple[str, str]] = []
        attempts = 0
        while len(negatives) < target_count and attempts < max(target_count * 20, 20):
            attempts += 1
            if len(node_ids) < 2:
                break
            source, target = rng.sample(node_ids, 2)
            pair = (source, target)
            if pair in existing or pair in negatives:
                continue
            negatives.append(pair)
        return negatives


__all__ = ["EdgeSplit", "EdgeSplitConfig", "GraphTrainValidationSplitter"]
