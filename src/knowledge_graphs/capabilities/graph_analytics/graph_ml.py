"""Graph ML and topology enrichment for constructed property graphs."""

from __future__ import annotations

from collections import Counter, deque
from collections.abc import Mapping
from dataclasses import dataclass
from math import sqrt
from typing import Any, Literal

from knowledge_graphs.core.errors import AdapterNotConfigured
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.graph_objects import PropertyGraph, PropertyNode
from knowledge_graphs.domain.models import JsonDict

CommunityAlgorithm = Literal["greedy_modularity", "louvain", "leiden"]
@dataclass(frozen=True, slots=True)
class PageRankConfig:
    """Configuration for PageRank enrichment."""

    alpha: float = 0.85
    max_iter: int = 100
    tol: float = 1e-6
    property_name: str = "pagerank"
    precision: int = 8


@dataclass(frozen=True, slots=True)
class CommunityDetectionConfig:
    """Configuration for community detection over an undirected projection."""

    algorithm: CommunityAlgorithm = "greedy_modularity"
    """greedy_modularity and louvain run in NetworkX; leiden runs in leidenalg (better on large graphs)."""
    property_name: str = "community_id"
    size_property_name: str = "community_size"
    resolution: float = 1.0
    seed: int = 13
    precision: int = 6


@dataclass(frozen=True, slots=True)
class ConnectedComponentsConfig:
    """Configuration for weakly connected components."""

    property_name: str = "component_id"
    size_property_name: str = "component_size"


@dataclass(frozen=True, slots=True)
class NodeEmbeddingConfig:
    """Configuration for spectral node embeddings."""

    dimensions: int = 8
    property_name: str = "node_embedding"
    precision: int = 6
    max_nodes_for_dense: int = 2000
    include_reverse_edges: bool = True
    seed: int = 13


def _round(value: float, precision: int) -> float:
    return round(float(value), precision)


def _normalize_vector(values: list[float]) -> list[float]:
    norm = sqrt(sum(value * value for value in values))
    if norm <= 0:
        return values
    return [value / norm for value in values]


def _safe_dimensions(dimensions: int) -> int:
    if dimensions <= 0:
        raise ValueError("Embedding dimensions must be greater than zero.")
    return dimensions


def _node_lookup(graph: PropertyGraph) -> dict[str, PropertyNode]:
    return {node.node_id: node for node in graph.nodes}


def _valid_edge_pairs(graph: PropertyGraph) -> list[tuple[str, str]]:
    node_ids = set(_node_lookup(graph))
    return [
        (edge.source_id, edge.target_id)
        for edge in graph.edges
        if edge.source_id in node_ids and edge.target_id in node_ids and edge.source_id != edge.target_id
    ]


def _degree_maps(graph: PropertyGraph) -> tuple[Counter[str], Counter[str], Counter[str]]:
    in_degree: Counter[str] = Counter()
    out_degree: Counter[str] = Counter()
    total_degree: Counter[str] = Counter()
    for source, target in _valid_edge_pairs(graph):
        out_degree[source] += 1
        in_degree[target] += 1
        total_degree[source] += 1
        total_degree[target] += 1
    return in_degree, out_degree, total_degree


def _undirected_adjacency(graph: PropertyGraph) -> dict[str, set[str]]:
    adjacency: dict[str, set[str]] = {node.node_id: set() for node in graph.nodes}
    for source, target in _valid_edge_pairs(graph):
        adjacency[source].add(target)
        adjacency[target].add(source)
    return adjacency


def _directed_out_adjacency(graph: PropertyGraph) -> dict[str, set[str]]:
    adjacency: dict[str, set[str]] = {node.node_id: set() for node in graph.nodes}
    for source, target in _valid_edge_pairs(graph):
        adjacency[source].add(target)
    return adjacency


def _weak_components(adjacency: dict[str, set[str]]) -> list[set[str]]:
    unseen = set(adjacency)
    components: list[set[str]] = []
    while unseen:
        start = min(unseen)
        queue: deque[str] = deque([start])
        component: set[str] = set()
        unseen.remove(start)
        while queue:
            node_id = queue.popleft()
            component.add(node_id)
            for neighbor in sorted(adjacency[node_id]):
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    queue.append(neighbor)
        components.append(component)
    components.sort(key=lambda item: (-len(item), sorted(item)[0] if item else ""))
    return components


def _nx_or_none() -> Any | None:
    try:
        import networkx as nx

        return nx
    except ImportError:
        return None


def to_networkx_graph(graph: PropertyGraph, *, directed: bool) -> Any:
    """The graph for NetworkX: parallel edges become one edge of that weight, and loops are left out."""

    nx = _nx_or_none()
    if nx is None:
        raise AdapterNotConfigured("NetworkX is required for this graph ML backend.")
    nx_graph = nx.DiGraph() if directed else nx.Graph()
    for node in graph.nodes:
        nx_graph.add_node(node.node_id, labels=node.labels, **node.properties)
    for edge in graph.edges:
        if edge.source_id == edge.target_id:
            continue
        if nx_graph.has_edge(edge.source_id, edge.target_id):
            nx_graph[edge.source_id][edge.target_id]["weight"] += 1.0
        else:
            nx_graph.add_edge(edge.source_id, edge.target_id, weight=1.0, type=edge.type)
    return nx_graph


def pagerank_scores(nx_graph: Any, config: PageRankConfig, *, start: Mapping[str, float] | None = None) -> dict[str, float]:
    """The share of time a random walk spends at each node.

    With ``start`` the walk returns only to those nodes, in those proportions, so the
    scores say what is close to them (personalised PageRank) instead of what is central.
    """

    import networkx as nx

    if nx_graph.number_of_nodes() == 0:
        return {}
    scores: dict[str, float] = nx.pagerank(
        nx_graph,
        alpha=config.alpha,
        personalization=dict(start) if start else None,
        max_iter=config.max_iter,
        tol=config.tol,
        weight="weight",
    )
    return scores


def _pagerank_fallback(graph: PropertyGraph, config: PageRankConfig) -> dict[str, float]:
    node_ids = [node.node_id for node in graph.nodes]
    node_count = len(node_ids)
    if node_count == 0:
        return {}
    out_adjacency = _directed_out_adjacency(graph)
    scores = {node_id: 1.0 / node_count for node_id in node_ids}
    teleport = (1.0 - config.alpha) / node_count
    for _ in range(config.max_iter):
        next_scores = dict.fromkeys(node_ids, teleport)
        dangling_score = sum(scores[node_id] for node_id in node_ids if not out_adjacency[node_id])
        dangling_share = config.alpha * dangling_score / node_count
        for node_id in node_ids:
            next_scores[node_id] += dangling_share
            neighbors = out_adjacency[node_id]
            if not neighbors:
                continue
            share = config.alpha * scores[node_id] / len(neighbors)
            for neighbor in neighbors:
                next_scores[neighbor] += share
        delta = sum(abs(next_scores[node_id] - scores[node_id]) for node_id in node_ids)
        scores = next_scores
        if delta <= node_count * config.tol:
            break
    return scores


def _apply_node_properties(
    graph: PropertyGraph,
    properties_by_node: dict[str, JsonDict],
    *,
    metadata: JsonDict,
) -> PropertyGraph:
    nodes = [
        node.model_copy(update={"properties": {**node.properties, **properties_by_node.get(node.node_id, {})}})
        for node in graph.nodes
    ]
    return graph.model_copy(update={"nodes": nodes, "metadata": {**graph.metadata, **metadata}})


def _top_nodes(scores: dict[str, float], limit: int = 5) -> list[dict[str, object]]:
    return [
        {"node_id": node_id, "score": score}
        for node_id, score in sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:limit]
    ]


@variant(
    "graph_analytics",
    "graph_ml_features",
    name="graph_analytics_enricher",
    role="enricher",
    kind="deterministic",
    sources=[
        "sab177e1ee57",  # A degree centrality-enhanced computational approach for local network alignment leveraging know (2025)
        "s1b06e883c09",  # Design and Implementation of Node Degree Centrality Computing of Network Security Database Base (2025)
    ],
)
class GraphAnalyticsEnricher:
    """Add degree features without external graph dependencies."""

    name = "graph_analytics_enricher"
    technique = "stdlib_degree_features"

    def enrich(self, graph: PropertyGraph) -> PropertyGraph:
        in_degree, out_degree, total_degree = _degree_maps(graph)
        properties = {
            node.node_id: {
                "in_degree": in_degree.get(node.node_id, 0),
                "out_degree": out_degree.get(node.node_id, 0),
                "degree": total_degree.get(node.node_id, 0),
            }
            for node in graph.nodes
        }
        return _apply_node_properties(
            graph,
            properties,
            metadata={
                "graph_analytics": {
                    "method": self.technique,
                    "node_count": len(graph.nodes),
                    "edge_count": len(graph.edges),
                },
                "enriched_by": self.name,
            },
        )


@variant(
    "graph_analytics",
    "centrality",
    name="pagerank_enricher",
    role="enricher",
    kind="ml",
    sources=[
        "s351ece35acc",  # PageRank Bandits for Link Prediction (2024)
        "s7d1cb26f903",  # Research on I-PageRank algorithm model of Process knowledge graph based on K-Shell decompositio (2023)
        "s04595f1f5ce",  # Predicate-Augmented Personalized PageRank for Entity Typing in Knowledge Graphs (2022)
    ],
)
class PageRankEnricher:
    """Add PageRank scores over the directed property-graph projection."""

    name = "pagerank_enricher"
    technique = "pagerank"

    def __init__(self, config: PageRankConfig | None = None) -> None:
        self.config = config or PageRankConfig()

    def enrich(self, graph: PropertyGraph) -> PropertyGraph:
        nx = _nx_or_none()
        backend = "stdlib_power_iteration"
        if nx is None:
            scores = _pagerank_fallback(graph, self.config)
        else:
            scores = pagerank_scores(to_networkx_graph(graph, directed=True), self.config)
            backend = "networkx_pagerank"

        rounded_scores = {
            node_id: _round(score, self.config.precision) for node_id, score in scores.items()
        }
        properties = {
            node_id: {self.config.property_name: score}
            for node_id, score in rounded_scores.items()
        }
        return _apply_node_properties(
            graph,
            properties,
            metadata={
                "pagerank": {
                    "backend": backend,
                    "alpha": self.config.alpha,
                    "top_nodes": _top_nodes(rounded_scores),
                },
                "enriched_by": self.name,
            },
        )


@variant(
    "graph_analytics",
    "community_detection",
    name="community_detection_enricher",
    role="enricher",
    kind="ml",
    sources=[
        "s6199c14aace",  # A knowledge graph-GCN-community detection integrated model for large-scale stock price predicti (2023)
        "s49e31ec78f7",  # Knowledge Graph Enhanced Community Detection and Characterization (2019)
        "s219285fdefe",  # Hybrid Louvain-Clustering Model Using Knowledge Graph for Improvement of Clustering User’s Beha (2021)
    ],
)
class CommunityDetectionEnricher:
    """Detect communities by modularity: greedy (NetworkX), Louvain (NetworkX) or Leiden (leidenalg)."""

    name = "community_detection_enricher"
    technique = "community_detection"

    def __init__(self, config: CommunityDetectionConfig | None = None) -> None:
        self.config = config or CommunityDetectionConfig()

    def _detect(self, nx_graph: Any) -> tuple[list[set[str]], str]:
        nx = _nx_or_none()
        if nx is None:
            raise ImportError("community detection needs networkx. Fix: pip install -e .")
        algorithm = self.config.algorithm
        if algorithm == "louvain":
            found = nx.community.louvain_communities(
                nx_graph, weight="weight", resolution=self.config.resolution, seed=self.config.seed
            )
            return [set(item) for item in found], "networkx_louvain"
        if algorithm == "leiden":
            try:
                import igraph as ig
                import leidenalg
            except ImportError as exc:  # pragma: no cover - both are dependencies
                raise AdapterNotConfigured("Leiden needs igraph and leidenalg. Fix: `pip install -e .`") from exc
            nodes = list(nx_graph.nodes)
            position = {node: i for i, node in enumerate(nodes)}
            ig_graph = ig.Graph(n=len(nodes), edges=[(position[u], position[v]) for u, v in nx_graph.edges])
            partition = leidenalg.find_partition(
                ig_graph,
                leidenalg.RBConfigurationVertexPartition,
                resolution_parameter=self.config.resolution,
                seed=self.config.seed,
            )
            return [{nodes[i] for i in community} for community in partition], "leidenalg_leiden"
        found = nx.community.greedy_modularity_communities(nx_graph, weight="weight", resolution=self.config.resolution)
        return [set(item) for item in found], "networkx_greedy_modularity"

    def enrich(self, graph: PropertyGraph) -> PropertyGraph:
        nx = _nx_or_none()
        backend = "weak_components_fallback"
        adjacency = _undirected_adjacency(graph)
        communities: list[set[str]]
        modularity: float | None = None
        if not graph.nodes:
            communities = []
        elif nx is None or not any(adjacency.values()):
            communities = _weak_components(adjacency)
        else:
            nx_graph = to_networkx_graph(graph, directed=False)
            communities, backend = self._detect(nx_graph)
            communities.sort(key=lambda item: (-len(item), sorted(item)[0] if item else ""))
            modularity = nx.community.modularity(nx_graph, communities, weight="weight")

        properties: dict[str, JsonDict] = {}
        for index, community in enumerate(communities):
            for node_id in community:
                properties[node_id] = {
                    self.config.property_name: index,
                    self.config.size_property_name: len(community),
                    "community_method": backend,
                }
        metadata: JsonDict = {
            "community_detection": {
                "backend": backend,
                "community_count": len(communities),
                "community_sizes": [len(item) for item in communities],
            },
            "enriched_by": self.name,
        }
        if modularity is not None:
            metadata["community_detection"]["modularity"] = _round(
                modularity, self.config.precision
            )
        return _apply_node_properties(graph, properties, metadata=metadata)


@variant(
    "graph_analytics",
    "graph_ml_features",
    name="connected_components_enricher",
    role="enricher",
    kind="deterministic",
    sources=[
        "sab177e1ee57",  # A degree centrality-enhanced computational approach for local network alignment leveraging know (2025)
        "s1b06e883c09",  # Design and Implementation of Node Degree Centrality Computing of Network Security Database Base (2025)
    ],
)
class ConnectedComponentsEnricher:
    """Add weak component IDs over the undirected graph projection."""

    name = "connected_components_enricher"
    technique = "weak_connected_components"

    def __init__(self, config: ConnectedComponentsConfig | None = None) -> None:
        self.config = config or ConnectedComponentsConfig()

    def enrich(self, graph: PropertyGraph) -> PropertyGraph:
        components = _weak_components(_undirected_adjacency(graph))
        properties: dict[str, JsonDict] = {}
        for index, component in enumerate(components):
            for node_id in component:
                properties[node_id] = {
                    self.config.property_name: index,
                    self.config.size_property_name: len(component),
                }
        return _apply_node_properties(
            graph,
            properties,
            metadata={
                "connected_components": {
                    "component_count": len(components),
                    "component_sizes": [len(item) for item in components],
                },
                "enriched_by": self.name,
            },
        )


def _spectral_embedding(graph: PropertyGraph, *, config: NodeEmbeddingConfig) -> dict[str, list[float]]:
    """Top eigenvectors of the symmetric-normalised adjacency (with self loops), one row per node.

    Small graphs use a dense eigensolver; graphs above ``max_nodes_for_dense``
    use SciPy's sparse Lanczos solver, so the method scales without changing.
    """

    import numpy as np
    from scipy import sparse
    from scipy.sparse.linalg import eigsh

    dimensions = _safe_dimensions(config.dimensions)
    node_ids = sorted(node.node_id for node in graph.nodes)
    if not node_ids:
        return {}
    size = len(node_ids)
    index_by_node = {node_id: index for index, node_id in enumerate(node_ids)}
    rows: list[int] = []
    cols: list[int] = []
    for source, target in _valid_edge_pairs(graph):
        rows.append(index_by_node[source])
        cols.append(index_by_node[target])
        if config.include_reverse_edges:
            rows.append(index_by_node[target])
            cols.append(index_by_node[source])
    adjacency = sparse.coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(size, size)).tocsr()
    adjacency = adjacency + sparse.identity(size, format="csr")
    degree = np.asarray(adjacency.sum(axis=1)).ravel()
    inv_sqrt = sparse.diags(np.where(degree > 0, 1.0 / np.sqrt(degree), 0.0))
    normalized = inv_sqrt @ adjacency @ inv_sqrt
    if not config.include_reverse_edges:
        normalized = (normalized + normalized.T) / 2
    k = min(dimensions, size)
    if size <= config.max_nodes_for_dense or k >= size - 1:
        eigenvalues, eigenvectors = np.linalg.eigh(normalized.toarray())
    else:
        eigenvalues, eigenvectors = eigsh(normalized, k=k, which="LA", random_state=config.seed)
    order = np.argsort(eigenvalues)[::-1][:k]
    selected = eigenvectors[:, order]
    if selected.shape[1] < dimensions:
        selected = np.pad(selected, ((0, 0), (0, dimensions - selected.shape[1])))
    for column_index in range(selected.shape[1]):
        column = selected[:, column_index]
        if column[int(np.argmax(np.abs(column)))] < 0:
            selected[:, column_index] = -column
    return {
        node_id: [_round(value, config.precision) for value in _normalize_vector([float(v) for v in row[:dimensions]])]
        for node_id, row in zip(node_ids, selected, strict=True)
    }


@variant(
    "graph_analytics",
    "graph_ml_features",
    name="node_embedding_enricher",
    role="enricher",
    kind="deterministic",
    sources=[
        "sf79ea72bc4a",  # KG2Vec: A node2vec-based vectorization model for knowledge graph (2021)
        "sab177e1ee57",  # A degree centrality-enhanced computational approach for local network alignment leveraging know (2025)
    ],
)
class NodeEmbeddingEnricher:
    """Spectral node embeddings: no training, the same vectors on every run."""

    name = "node_embedding_enricher"
    technique = "node_embeddings"

    def __init__(self, config: NodeEmbeddingConfig | None = None) -> None:
        self.config = config or NodeEmbeddingConfig()

    def enrich(self, graph: PropertyGraph) -> PropertyGraph:
        embeddings = _spectral_embedding(graph, config=self.config)
        return _apply_node_properties(
            graph,
            {node_id: {self.config.property_name: vector} for node_id, vector in embeddings.items()},
            metadata={
                "node_embeddings": {
                    "backend": "spectral",
                    "dimensions": self.config.dimensions,
                    "property_name": self.config.property_name,
                    "node_count": len(embeddings),
                },
                "enriched_by": self.name,
            },
        )


__all__ = [
    "CommunityDetectionConfig",
    "CommunityDetectionEnricher",
    "ConnectedComponentsConfig",
    "ConnectedComponentsEnricher",
    "GraphAnalyticsEnricher",
    "NodeEmbeddingConfig",
    "NodeEmbeddingEnricher",
    "PageRankConfig",
    "PageRankEnricher",
]
