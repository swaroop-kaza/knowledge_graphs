"""Topological link prediction: score node pairs that share neighbours but no edge.

Every score is a classical similarity index (resource allocation, Jaccard,
common neighbours, preferential attachment) or their blend with the cosine of a
node embedding already on the graph. No training; predictions are suggestions
marked ``requires_validation``.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from itertools import combinations
from math import sqrt
from typing import Any, Literal

from knowledge_graphs.capabilities.graph_analytics.graph_ml import (
    _node_lookup,
    _round,
    _undirected_adjacency,
)
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph
from knowledge_graphs.domain.models import JsonDict, stable_id

LinkPredictionMethod = Literal[
    "resource_allocation",
    "jaccard",
    "common_neighbors",
    "preferential_attachment",
    "hybrid",
]




@dataclass(frozen=True, slots=True)
class LinkPredictionConfig:
    """Configuration for topology and embedding-based link prediction."""

    method: LinkPredictionMethod = "hybrid"
    max_predictions: int = 10
    max_candidate_pairs: int = 5000
    min_score: float = 0.0
    only_with_common_neighbors: bool = True
    add_edges: bool = False
    edge_type: str = "PREDICTED_LINK"
    embedding_property_name: str = "node_embedding"
    precision: int = 6




def _embedding_cosine(left: Iterable[Any] | None, right: Iterable[Any] | None) -> float | None:
    if left is None or right is None:
        return None
    try:
        left_values = [float(value) for value in left]
        right_values = [float(value) for value in right]
    except (TypeError, ValueError):
        return None
    if len(left_values) != len(right_values) or not left_values:
        return None
    left_norm = sqrt(sum(value * value for value in left_values))
    right_norm = sqrt(sum(value * value for value in right_values))
    if left_norm <= 0 or right_norm <= 0:
        return None
    return sum(a * b for a, b in zip(left_values, right_values, strict=True)) / (
        left_norm * right_norm
    )


def _candidate_pairs(
    node_ids: list[str],
    adjacency: dict[str, set[str]],
    *,
    config: LinkPredictionConfig,
) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for left, right in combinations(sorted(node_ids), 2):
        if right in adjacency[left]:
            continue
        if config.only_with_common_neighbors and not adjacency[left].intersection(adjacency[right]):
            continue
        pairs.append((left, right))
        if len(pairs) >= config.max_candidate_pairs:
            break
    return pairs


def _normalizer(values: Iterable[float]) -> float:
    return max([abs(value) for value in values] or [1.0]) or 1.0


@variant(
    "link_prediction",
    "transductive_lp",
    name="link_prediction_enricher",
    role="enricher",
    kind="deterministic",
    sources=[
        "s17ff2336624",  # SynergyKGC: Reconciling Topological Heterogeneity in Knowledge Graph Completion via Topology-Aware Synergy (2026)
        "s117bdc9ea4c",  # Path and Structural Features Enhanced Reinforcement Learning for Knowledge Graph Completion (2026)
        "s93066a7703c",  # Link Prediction With node2vec in Physics Collaboration Network (2023)
    ],
)
class LinkPredictionEnricher:
    """Score missing links by topology (common neighbours, Jaccard, resource allocation) and embedding cosine."""

    name = "link_prediction_enricher"
    technique = "topology_link_prediction"

    def __init__(self, config: LinkPredictionConfig | None = None) -> None:
        self.config = config or LinkPredictionConfig()

    def enrich(self, graph: PropertyGraph) -> PropertyGraph:
        adjacency = _undirected_adjacency(graph)
        node_lookup = _node_lookup(graph)
        candidates = _candidate_pairs(list(node_lookup), adjacency, config=self.config)
        raw_predictions: list[JsonDict] = []
        for source_id, target_id in candidates:
            source_neighbors = adjacency[source_id]
            target_neighbors = adjacency[target_id]
            common = source_neighbors.intersection(target_neighbors)
            union = source_neighbors.union(target_neighbors)
            resource_allocation = sum(1.0 / max(len(adjacency[neighbor]), 1) for neighbor in common)
            jaccard = len(common) / len(union) if union else 0.0
            preferential = len(source_neighbors) * len(target_neighbors)
            cosine = _embedding_cosine(
                node_lookup[source_id].properties.get(self.config.embedding_property_name),
                node_lookup[target_id].properties.get(self.config.embedding_property_name),
            )
            raw_predictions.append(
                {
                    "source_id": source_id,
                    "target_id": target_id,
                    "source_name": node_lookup[source_id].properties.get("name"),
                    "target_name": node_lookup[target_id].properties.get("name"),
                    "common_neighbor_count": len(common),
                    "common_neighbors": sorted(common),
                    "resource_allocation": resource_allocation,
                    "jaccard": jaccard,
                    "preferential_attachment": preferential,
                    "embedding_cosine": cosine,
                }
            )

        ra_norm = _normalizer(item["resource_allocation"] for item in raw_predictions)
        cn_norm = _normalizer(item["common_neighbor_count"] for item in raw_predictions)
        pa_norm = _normalizer(item["preferential_attachment"] for item in raw_predictions)
        predictions: list[JsonDict] = []
        for item in raw_predictions:
            cosine = item["embedding_cosine"]
            cosine_score = 0.0 if cosine is None else (float(cosine) + 1.0) / 2.0
            if self.config.method == "resource_allocation":
                score = float(item["resource_allocation"]) / ra_norm
            elif self.config.method == "jaccard":
                score = float(item["jaccard"])
            elif self.config.method == "common_neighbors":
                score = float(item["common_neighbor_count"]) / cn_norm
            elif self.config.method == "preferential_attachment":
                score = float(item["preferential_attachment"]) / pa_norm
            else:
                score = (
                    0.35 * (float(item["resource_allocation"]) / ra_norm)
                    + 0.25 * float(item["jaccard"])
                    + 0.20 * (float(item["common_neighbor_count"]) / cn_norm)
                    + 0.20 * cosine_score
                )
            if score < self.config.min_score:
                continue
            predictions.append(
                {
                    **item,
                    "score": _round(score, self.config.precision),
                    "method": self.config.method,
                    "requires_validation": True,
                    "evidence_type": "topology_and_embedding_features",
                }
            )

        predictions.sort(
            key=lambda item: (-float(item["score"]), str(item["source_id"]), str(item["target_id"]))
        )
        predictions = predictions[: self.config.max_predictions]

        edges = list(graph.edges)
        if self.config.add_edges:
            for prediction in predictions:
                edge_id = stable_id(
                    "predicted_edge",
                    prediction["source_id"],
                    self.config.edge_type,
                    prediction["target_id"],
                    self.config.method,
                )
                edges.append(
                    PropertyEdge(
                        edge_id=edge_id,
                        source_id=str(prediction["source_id"]),
                        target_id=str(prediction["target_id"]),
                        type=self.config.edge_type,
                        properties={
                            "prediction_score": prediction["score"],
                            "prediction_method": self.config.method,
                            "requires_validation": True,
                            "is_inferred": True,
                            "common_neighbors": prediction["common_neighbors"],
                            "resource_allocation": _round(
                                float(prediction["resource_allocation"]), self.config.precision
                            ),
                            "jaccard": _round(float(prediction["jaccard"]), self.config.precision),
                        },
                    )
                )

        return graph.model_copy(
            update={
                "edges": edges,
                "metadata": {
                    **graph.metadata,
                    "link_prediction": {
                        "method": self.config.method,
                        "candidate_pair_count": len(candidates),
                        "prediction_count": len(predictions),
                        "predictions": predictions,
                        "added_edges": self.config.add_edges,
                    },
                    "enriched_by": self.name,
                },
            }
        )


__all__ = ["LinkPredictionConfig", "LinkPredictionEnricher", "LinkPredictionMethod"]
