"""node2vec node embeddings: biased random walks plus a skip-gram trained in torch.

Walks are second-order (Grover & Leskovec): from node ``v`` reached via ``t``,
step back to ``t`` with weight ``1/p``, to a neighbour of ``t`` with weight 1,
and further out with weight ``1/q``. Low ``q`` explores outward (community
structure), low ``p`` stays local (structural roles). A skip-gram with negative
sampling then learns vectors that predict each node's walk context.
"""

from __future__ import annotations

import logging
import random
from dataclasses import dataclass

from knowledge_graphs.capabilities.graph_analytics.graph_ml import (
    _apply_node_properties,
    _undirected_adjacency,
)
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.graph_objects import PropertyGraph

log = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class Node2VecConfig:
    dimensions: int = 16
    walk_length: int = 20
    walks_per_node: int = 10
    window: int = 5
    p: float = 1.0
    q: float = 1.0
    negative_samples: int = 5
    epochs: int = 5
    learning_rate: float = 0.01
    batch_size: int = 1024
    seed: int = 13
    property_name: str = "node2vec_embedding"


@variant(
    "graph_analytics",
    "graph_ml_features",
    name="node2vec_embedder",
    role="enricher",
    kind="ml",
    requires=("torch",),
    sources=[
        "sf79ea72bc4a",  # KG2Vec: A node2vec-based vectorization model for knowledge graph (2021)
        "s93066a7703c",  # Link Prediction With node2vec in Physics Collaboration Network (2023)
        "s020bbdcb037",  # A federated learning framework integrating knowledge graphs and Node2Vec ... (2026)
    ],
)
class Node2VecEmbedder:
    """Learn node2vec vectors over the undirected graph and store one per node."""

    name = "node2vec_embedder"
    technique = "graph_ml_features"

    def __init__(self, config: Node2VecConfig | None = None) -> None:
        self.config = config or Node2VecConfig()

    def walks(self, graph: PropertyGraph) -> list[list[str]]:
        """``walks_per_node`` biased walks from every node."""

        adjacency = {node: sorted(neighbours) for node, neighbours in _undirected_adjacency(graph).items()}
        neighbour_sets = {node: set(neighbours) for node, neighbours in adjacency.items()}
        rng = random.Random(self.config.seed)  # noqa: S311 (seeded, for a reproducible sample; never a secret)
        p, q = self.config.p, self.config.q
        walks: list[list[str]] = []
        for _ in range(self.config.walks_per_node):
            starts = sorted(adjacency)
            rng.shuffle(starts)
            for start in starts:
                walk = [start]
                while len(walk) < self.config.walk_length:
                    current = walk[-1]
                    neighbours = adjacency[current]
                    if not neighbours:
                        break
                    if len(walk) == 1:
                        walk.append(rng.choice(neighbours))
                        continue
                    previous = walk[-2]
                    weights = [
                        1.0 / p if nxt == previous else 1.0 if nxt in neighbour_sets[previous] else 1.0 / q
                        for nxt in neighbours
                    ]
                    walk.append(rng.choices(neighbours, weights=weights, k=1)[0])
                walks.append(walk)
        return walks

    def encode(self, graph: PropertyGraph) -> dict[str, list[float]]:
        import torch

        walks = self.walks(graph)
        nodes = sorted({node for walk in walks for node in walk})
        if not nodes:
            return {}
        index = {node: i for i, node in enumerate(nodes)}
        centres: list[int] = []
        contexts: list[int] = []
        counts = [0] * len(nodes)
        for walk in walks:
            ids = [index[node] for node in walk]
            for i, centre in enumerate(ids):
                counts[centre] += 1
                for j in range(max(0, i - self.config.window), min(len(ids), i + self.config.window + 1)):
                    if j != i:
                        centres.append(centre)
                        contexts.append(ids[j])
        torch.manual_seed(self.config.seed)
        centre_t = torch.tensor(centres, dtype=torch.long)
        context_t = torch.tensor(contexts, dtype=torch.long)
        noise = torch.tensor(counts, dtype=torch.float) ** 0.75
        noise /= noise.sum()
        size = len(nodes)
        dims = self.config.dimensions
        inputs = torch.nn.Embedding(size, dims)
        outputs = torch.nn.Embedding(size, dims)
        torch.nn.init.uniform_(inputs.weight, -0.5 / dims, 0.5 / dims)
        torch.nn.init.zeros_(outputs.weight)
        optimiser = torch.optim.Adam([*inputs.parameters(), *outputs.parameters()], lr=self.config.learning_rate)
        loss_value = 0.0
        for epoch in range(self.config.epochs):
            order = torch.randperm(len(centre_t))
            total = 0.0
            for start in range(0, len(order), self.config.batch_size):
                batch = order[start : start + self.config.batch_size]
                c, o = inputs(centre_t[batch]), outputs(context_t[batch])
                negatives = outputs(torch.multinomial(noise, len(batch) * self.config.negative_samples, replacement=True))
                negatives = negatives.view(len(batch), self.config.negative_samples, dims)
                positive = torch.nn.functional.logsigmoid((c * o).sum(-1))
                negative = torch.nn.functional.logsigmoid(-(negatives @ c.unsqueeze(-1)).squeeze(-1)).sum(-1)
                loss = -(positive + negative).mean()
                optimiser.zero_grad()
                loss.backward()
                optimiser.step()
                total += loss.item() * len(batch)
            loss_value = total / len(order)
            log.debug("node2vec epoch %d/%d loss=%.4f", epoch + 1, self.config.epochs, loss_value)
        self.last_loss = loss_value
        vectors = torch.nn.functional.normalize(inputs.weight.detach(), dim=1)
        return {node: [round(float(v), 6) for v in vectors[i]] for node, i in index.items()}

    def enrich(self, graph: PropertyGraph) -> PropertyGraph:
        log.info("node2vec: %d nodes, p=%s q=%s, %d walks/node", len(graph.nodes), self.config.p, self.config.q, self.config.walks_per_node)
        embeddings = self.encode(graph)
        return _apply_node_properties(
            graph,
            {node: {self.config.property_name: vector} for node, vector in embeddings.items()},
            metadata={
                "node2vec": {
                    "dimensions": self.config.dimensions,
                    "p": self.config.p,
                    "q": self.config.q,
                    "walk_length": self.config.walk_length,
                    "walks_per_node": self.config.walks_per_node,
                    "final_loss": round(getattr(self, "last_loss", 0.0), 6),
                    "node_count": len(embeddings),
                },
                "enriched_by": self.name,
            },
        )


__all__ = ["Node2VecConfig", "Node2VecEmbedder"]
