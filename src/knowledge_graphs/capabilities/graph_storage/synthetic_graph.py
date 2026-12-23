"""A deterministic synthetic property graph for exercising batched store writes."""

from __future__ import annotations

import random

from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode
from knowledge_graphs.domain.models import stable_id


def synthetic_property_graph(
    *,
    node_count: int = 1000,
    edge_factor: int = 3,
    seed: int | None = None,
) -> PropertyGraph:
    """Return ``node_count`` nodes and ``node_count * edge_factor`` edges, the same on every call.

    Used to check that a store writes large graphs in batches without losing or
    duplicating anything. There are no self-loops. Without a ``seed`` a node's edges
    all lead to one neighbour, which is enough for writing. With one, their targets are
    drawn at random and some nodes are much better connected than others, as in real
    graphs, so that paths and neighbourhoods mean something. No node links to another one
    twice, because RDF would keep only one of the two.
    """

    if seed is not None and edge_factor >= node_count:
        raise ValueError(f"{node_count} nodes cannot each link to {edge_factor} different others")
    nodes = [
        PropertyNode(
            node_id=f"synthetic_node_{index}",
            labels=["Entity", "SyntheticNode"],
            properties={"name": f"Synthetic Node {index}", "partition": index % 10},
        )
        for index in range(node_count)
    ]
    edge_count = max(node_count * edge_factor, 0)
    edges: list[PropertyEdge] = []
    linked: set[tuple[str, str]] = set()
    draw = None if seed is None else random.Random(seed)  # noqa: S311 (a reproducible sample, never a secret)
    for index in range(edge_count):
        source = f"synthetic_node_{index % node_count}"
        chosen = (index * 7 + 3) % node_count if draw is None else int(node_count * draw.random() ** 2)
        target = f"synthetic_node_{chosen}"
        if source == target:
            target = f"synthetic_node_{(index + 1) % node_count}"
        while draw is not None and (source == target or (source, target) in linked):
            target = f"synthetic_node_{draw.randrange(node_count)}"
        linked.add((source, target))
        edges.append(
            PropertyEdge(
                edge_id=stable_id("synthetic_edge", index, source, target),
                source_id=source,
                target_id=target,
                type="SYNTHETIC_LINK",
                properties={"weight": (index % 100) / 100},
            )
        )
    return PropertyGraph(
        nodes=nodes,
        edges=edges,
        metadata={
            "fixture": "synthetic_property_graph",
            "node_count": node_count,
            "edge_count": len(edges),
            "edge_factor": edge_factor,
            **({} if seed is None else {"seed": seed}),
        },
    )


__all__ = ["synthetic_property_graph"]
