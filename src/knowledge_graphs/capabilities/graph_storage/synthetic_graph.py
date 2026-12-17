"""A deterministic synthetic property graph for exercising batched store writes."""

from __future__ import annotations

from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode
from knowledge_graphs.domain.models import stable_id


def synthetic_property_graph(
    *,
    node_count: int = 1000,
    edge_factor: int = 3,
) -> PropertyGraph:
    """Return ``node_count`` nodes and ``node_count * edge_factor`` edges, the same on every call.

    Used to check that a store writes large graphs in batches without losing or
    duplicating anything. There are no self-loops.
    """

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
    for index in range(edge_count):
        source = f"synthetic_node_{index % node_count}"
        target = f"synthetic_node_{(index * 7 + 3) % node_count}"
        if source == target:
            target = f"synthetic_node_{(index + 1) % node_count}"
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
        },
    )


__all__ = ["synthetic_property_graph"]
