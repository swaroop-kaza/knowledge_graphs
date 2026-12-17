"""GraphSAGE link prediction, trained and scored on held-out edges.

A two-layer GraphSAGE encoder (PyTorch Geometric ``SAGEConv``) turns each
node's structural features into a vector; the dot product of two vectors
scores a link. Training sees only the training edges, with as many sampled
non-edges; the held-out validation edges and non-edges give the AUC that says
whether the model learned anything. Because GraphSAGE aggregates neighbour
features instead of memorising node ids, it also scores nodes added later
(inductive link prediction).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from knowledge_graphs.capabilities.graph_analytics.graph_ml import (
    NodeEmbeddingConfig,
    _apply_node_properties,
    _spectral_embedding,
    _undirected_adjacency,
)
from knowledge_graphs.capabilities.link_prediction.split import (
    EdgeSplitConfig,
    GraphTrainValidationSplitter,
)
from knowledge_graphs.core.errors import AdapterNotConfigured
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.graph_objects import PropertyGraph
from knowledge_graphs.domain.models import JsonDict

log = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class GraphSAGEConfig:
    feature_dimensions: int = 16
    hidden_dimensions: int = 32
    output_dimensions: int = 16
    epochs: int = 200
    learning_rate: float = 0.01
    validation_fraction: float = 0.2
    max_predictions: int = 10
    seed: int = 13
    property_name: str = "graphsage_embedding"


@variant(
    "link_prediction",
    "inductive_lp",
    name="graphsage_link_predictor",
    role="enricher",
    kind="ml",
    requires=("torch", "torch_geometric"),
    sources=[
        "s4bb4f592d2c",  # Relational message passing with mutual information maximization for inductive link prediction (2025)
        "s01c27fded8f",  # Inductive Message Passing Over Hypergraph for Large-Scale Knowledge Graph Completion (2026)
        "sf9c8e7660a9",  # TranSage: a translation-based inductive model for KG completion (2023)
    ],
)
class GraphSAGELinkPredictor:
    """Train GraphSAGE on the graph's edges; store node vectors and the top unseen links."""

    name = "graphsage_link_predictor"
    technique = "inductive_lp"

    def __init__(self, config: GraphSAGEConfig | None = None) -> None:
        self.config = config or GraphSAGEConfig()

    def enrich(self, graph: PropertyGraph) -> PropertyGraph:
        try:
            import torch
            from torch_geometric.nn import SAGEConv
            from torch_geometric.utils import negative_sampling
        except ImportError as exc:  # pragma: no cover - both are dependencies
            raise AdapterNotConfigured("GraphSAGE needs torch and torch_geometric. Fix: `pip install -e .`") from exc

        node_ids = sorted(node.node_id for node in graph.nodes)
        index = {node_id: i for i, node_id in enumerate(node_ids)}
        split = GraphTrainValidationSplitter(
            EdgeSplitConfig(validation_fraction=self.config.validation_fraction, seed=self.config.seed)
        ).split(graph)
        train_pairs = [(index[s], index[t]) for s, t, _ in split.train_edges if s in index and t in index and s != t]
        if len(train_pairs) < 2:
            raise ValueError(f"GraphSAGE needs at least 2 training edges; this graph has {len(train_pairs)}")
        torch.manual_seed(self.config.seed)
        features = self._features(graph, node_ids)
        x = torch.tensor(features, dtype=torch.float)
        train = torch.tensor(train_pairs, dtype=torch.long).t()
        message_edges = torch.cat([train, train.flip(0)], dim=1)

        class Encoder(torch.nn.Module):
            def __init__(self, inputs: int, hidden: int, outputs: int) -> None:
                super().__init__()
                self.first = SAGEConv(inputs, hidden)
                self.second = SAGEConv(hidden, outputs)

            def forward(self, x, edges):
                return self.second(self.first(x, edges).relu(), edges)

        model = Encoder(x.shape[1], self.config.hidden_dimensions, self.config.output_dimensions)
        optimiser = torch.optim.Adam(model.parameters(), lr=self.config.learning_rate)
        loss_fn = torch.nn.BCEWithLogitsLoss()
        log.info(
            "training GraphSAGE: %d nodes, %d train edges, %d validation edges, %d epochs",
            len(node_ids), train.shape[1], len(split.validation_edges), self.config.epochs,
        )
        loss = torch.tensor(0.0)
        for epoch in range(self.config.epochs):
            model.train()
            optimiser.zero_grad()
            z = model(x, message_edges)
            negatives = negative_sampling(message_edges, num_nodes=len(node_ids), num_neg_samples=train.shape[1])
            logits = torch.cat([(z[train[0]] * z[train[1]]).sum(-1), (z[negatives[0]] * z[negatives[1]]).sum(-1)])
            labels = torch.cat([torch.ones(train.shape[1]), torch.zeros(negatives.shape[1])])
            loss = loss_fn(logits, labels)
            loss.backward()
            optimiser.step()
            if (epoch + 1) % 50 == 0:
                log.debug("GraphSAGE epoch %d/%d loss=%.4f", epoch + 1, self.config.epochs, loss.item())

        model.eval()
        with torch.no_grad():
            z = model(x, message_edges)
        report: JsonDict = {
            "epochs": self.config.epochs,
            "final_loss": round(float(loss), 6),
            "train_edges": int(train.shape[1]),
            "validation_edges": len(split.validation_edges),
        }
        positives = [(index[s], index[t]) for s, t, _ in split.validation_edges if s in index and t in index]
        negatives_v = [(index[s], index[t]) for s, t in split.negative_validation_edges if s in index and t in index]
        if positives and negatives_v:
            score = lambda pairs: [float((z[a] * z[b]).sum()) for a, b in pairs]  # noqa: E731
            report["validation_auc"] = round(_auc(score(positives), score(negatives_v)), 6)
        report["predictions"] = self._top_unseen(graph, node_ids, z)
        log.info("GraphSAGE done: loss=%s validation_auc=%s", report["final_loss"], report.get("validation_auc"))
        vectors = torch.nn.functional.normalize(z, dim=1)
        properties = {
            node_id: {self.config.property_name: [round(float(v), 6) for v in vectors[i]]} for node_id, i in index.items()
        }
        return _apply_node_properties(
            graph, properties, metadata={"graphsage_link_prediction": report, "enriched_by": self.name}
        )

    def _features(self, graph: PropertyGraph, node_ids: list[str]) -> list[list[float]]:
        """Spectral position plus log degree: structure only, so unseen nodes get features too."""

        import math

        spectral = _spectral_embedding(
            graph, config=NodeEmbeddingConfig(dimensions=self.config.feature_dimensions - 1, seed=self.config.seed)
        )
        adjacency = _undirected_adjacency(graph)
        return [[*spectral[n], math.log1p(len(adjacency.get(n, ())))] for n in node_ids]

    def _top_unseen(self, graph: PropertyGraph, node_ids: list[str], z) -> list[JsonDict]:
        import torch

        existing = {(e.source_id, e.target_id) for e in graph.edges} | {(e.target_id, e.source_id) for e in graph.edges}
        scores = torch.sigmoid(z @ z.t())
        names = {node.node_id: node.properties.get("name") for node in graph.nodes}
        ranked: list[JsonDict] = []
        for flat in torch.argsort(scores.flatten(), descending=True).tolist():
            a, b = divmod(flat, len(node_ids))
            if a >= b or (node_ids[a], node_ids[b]) in existing:
                continue
            ranked.append(
                {
                    "source_id": node_ids[a],
                    "target_id": node_ids[b],
                    "source_name": names.get(node_ids[a]),
                    "target_name": names.get(node_ids[b]),
                    "score": round(float(scores[a, b]), 6),
                    "requires_validation": True,
                }
            )
            if len(ranked) >= self.config.max_predictions:
                break
        return ranked


def _auc(positive: list[float], negative: list[float]) -> float:
    """Probability a held-out edge outscores a sampled non-edge (ties count half)."""

    wins = sum(1.0 if p > n else 0.5 if p == n else 0.0 for p in positive for n in negative)
    return wins / (len(positive) * len(negative))


__all__ = ["GraphSAGEConfig", "GraphSAGELinkPredictor"]
