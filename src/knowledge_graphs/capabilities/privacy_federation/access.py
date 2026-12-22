"""What a role may see of a graph: a copy without the rest."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import cache

from knowledge_graphs.capabilities.graph_data_model.knowledge_view import knowledge_view, local_name
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode
from knowledge_graphs.domain.models import JsonDict
from knowledge_graphs.domain.policy import Policy, Principal, ruling


@variant(
    "privacy_federation",
    "access_control",
    name="role_graph_view",
    role="operations",
    kind="rules",
    sources=[
        "s7c6cdf8eca7",  # A Fine-grained Access Control Model for Knowledge Graphs (2020)
        "s56290ce0f1a",  # SBAC: A Shape-Based Access Control Model for Knowledge Graphs (2026)
        "s1123a88bb04",  # Views, Semantic Data Catalog and Role-Based Access Control for Ontologies and Knowledge Graphs (2024)
    ],
)
class RoleGraphView:
    """Leaves out of a graph everything its reader may not read, before any engine loads it.

    Checking each query instead would have to foresee every way to ask: a count, a filter
    or a sort can give away a value it never returns. What is not in the copy cannot be
    counted. The copy starts from the knowledge view, because the pipeline's records quote
    whole source rows. Node ids stay as they are, so do not build them from private values.
    """

    name = "role_graph_view"

    def __init__(self, policies: Sequence[Policy]) -> None:
        self.policies = tuple(policies)

    def view(self, graph: PropertyGraph, principal: Principal) -> PropertyGraph:
        """The part of ``graph``'s knowledge that ``principal`` may read."""

        @cache
        def allowed(target: str) -> bool:
            return ruling(self.policies, principal, "read", target).effect == "permit"

        whole = knowledge_view(graph)
        nodes = [self._node(node, allowed) for node in whole.nodes
                 if all(allowed(f"type:{label}") for label in node.labels)]
        kept = {node.node_id for node in nodes}
        edges = [self._edge(edge, allowed) for edge in whole.edges
                 if edge.source_id in kept and edge.target_id in kept and allowed(f"relationship:{local_name(edge.type)}")]
        return PropertyGraph(nodes=nodes, edges=edges)

    @staticmethod
    def _node(node: PropertyNode, allowed: Callable[[str], bool]) -> PropertyNode:
        shown = {key: value for key, value in node.properties.items()
                 if all(allowed(f"property:{label}.{local_name(key)}") for label in node.labels)}
        hidden = [str(value).casefold() for key, value in node.properties.items() if key not in shown]
        if any(value and value in str(shown.get("name", "")).casefold() for value in hidden):
            shown.pop("name")  # the view made it out of properties that are hidden here
        if not any(key.casefold() in ("name", "title", "label") for key in shown):
            shown["name"] = f"{node.labels[0]} {node.node_id}"
        return node.model_copy(update={"properties": shown})

    @staticmethod
    def _edge(edge: PropertyEdge, allowed: Callable[[str], bool]) -> PropertyEdge:
        name = local_name(edge.type)
        shown: JsonDict = {key: value for key, value in edge.properties.items() if allowed(f"property:{name}.{local_name(key)}")}
        return edge.model_copy(update={"properties": shown})


__all__ = ["RoleGraphView"]
