from __future__ import annotations

import unittest

import networkx as nx

from knowledge_graphs.capabilities.graph_analytics.graph_ml import (
    CommunityDetectionConfig,
    CommunityDetectionEnricher,
    ConnectedComponentsEnricher,
    NodeEmbeddingConfig,
    NodeEmbeddingEnricher,
    PageRankEnricher,
)
from knowledge_graphs.capabilities.graph_analytics.node2vec import Node2VecConfig, Node2VecEmbedder
from knowledge_graphs.capabilities.graph_analytics.workflow import (
    GraphMLWorkflow,
    graph_ml_workflow_config_from_dict,
    run_graph_ml_capabilities,
)
from knowledge_graphs.capabilities.kg_embedding.transe import TransEConfig, TransEEmbedder
from knowledge_graphs.capabilities.link_prediction.graphsage import (
    GraphSAGEConfig,
    GraphSAGELinkPredictor,
)
from knowledge_graphs.capabilities.link_prediction.heuristics import (
    LinkPredictionConfig,
    LinkPredictionEnricher,
)
from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode


def sample_property_graph() -> PropertyGraph:
    nodes = [
        PropertyNode(node_id="svc:recommendation", labels=["Entity", "System"], properties={"name": "Recommendation API"}),
        PropertyNode(node_id="incident:1042", labels=["Entity", "Incident"], properties={"name": "INCIDENT-1042"}),
        PropertyNode(node_id="team:platform", labels=["Entity", "Team"], properties={"name": "Platform Team"}),
        PropertyNode(node_id="svc:gateway", labels=["Entity", "System"], properties={"name": "Gateway API"}),
    ]
    edges = [
        PropertyEdge(
            edge_id="e1",
            source_id="incident:1042",
            target_id="svc:recommendation",
            type="AFFECTED",
        ),
        PropertyEdge(
            edge_id="e2",
            source_id="team:platform",
            target_id="svc:recommendation",
            type="OWNS",
        ),
        PropertyEdge(
            edge_id="e3",
            source_id="svc:gateway",
            target_id="svc:recommendation",
            type="CALLS",
        ),
    ]
    return PropertyGraph(nodes=nodes, edges=edges, metadata={"fixture": "graph_ml"})


class GraphMLEnrichmentTests(unittest.TestCase):
    def test_pagerank_communities_components_and_embeddings_enrich_nodes(self) -> None:
        graph = sample_property_graph()
        graph = PageRankEnricher().enrich(graph)
        graph = CommunityDetectionEnricher().enrich(graph)
        graph = ConnectedComponentsEnricher().enrich(graph)
        graph = NodeEmbeddingEnricher(NodeEmbeddingConfig(dimensions=4)).enrich(graph)

        pagerank_sum = sum(node.properties["pagerank"] for node in graph.nodes)
        self.assertAlmostEqual(pagerank_sum, 1.0, places=5)
        self.assertTrue(all("community_id" in node.properties for node in graph.nodes))
        self.assertTrue(all(node.properties["component_id"] == 0 for node in graph.nodes))
        self.assertTrue(all(len(node.properties["node_embedding"]) == 4 for node in graph.nodes))
        self.assertEqual(graph.metadata["node_embeddings"]["dimensions"], 4)

    def test_link_prediction_scores_missing_edges_without_overwriting_facts(self) -> None:
        graph = NodeEmbeddingEnricher(NodeEmbeddingConfig(dimensions=4)).enrich(sample_property_graph())
        enriched = LinkPredictionEnricher(
            LinkPredictionConfig(method="hybrid", max_predictions=3)
        ).enrich(graph)

        predictions = enriched.metadata["link_prediction"]["predictions"]
        self.assertTrue(predictions)
        self.assertEqual(len(enriched.edges), len(graph.edges))
        self.assertTrue(all(item["requires_validation"] for item in predictions))
        existing_pairs = {
            tuple(sorted((edge.source_id, edge.target_id)))
            for edge in graph.edges
        }
        predicted_pairs = {
            tuple(sorted((item["source_id"], item["target_id"])))
            for item in predictions
        }
        self.assertTrue(predicted_pairs.isdisjoint(existing_pairs))

    def test_link_prediction_can_materialize_predicted_edges_when_requested(self) -> None:
        enriched = LinkPredictionEnricher(
            LinkPredictionConfig(method="resource_allocation", max_predictions=2, add_edges=True)
        ).enrich(sample_property_graph())

        predicted_edges = [edge for edge in enriched.edges if edge.type == "PREDICTED_LINK"]
        self.assertTrue(predicted_edges)
        self.assertTrue(all(edge.properties["requires_validation"] for edge in predicted_edges))

    def test_workflow_and_config_parser_run_all_default_graph_ml_steps(self) -> None:
        config = graph_ml_workflow_config_from_dict(
            {
                "graph_ml": {
                    "embeddings": {"dimensions": 5},
                    "link_prediction": {"max_predictions": 2},
                }
            }
        )
        graph = GraphMLWorkflow(config).run(sample_property_graph())
        facade_graph = run_graph_ml_capabilities(sample_property_graph(), config=config)

        self.assertEqual(graph.metadata["graph_ml_workflow"]["steps"][-1], "link_prediction_enricher")
        self.assertEqual(facade_graph.metadata["node_embeddings"]["dimensions"], 5)
        self.assertIn("link_prediction", facade_graph.metadata)



def karate_club() -> PropertyGraph:
    """Zachary's karate club (34 members, 78 friendships, two real factions), shipped with NetworkX."""

    graph = nx.karate_club_graph()
    return PropertyGraph(
        nodes=[
            PropertyNode(node_id=f"n{n}", labels=["Member"], properties={"name": str(n), "club": data["club"]})
            for n, data in graph.nodes(data=True)
        ],
        edges=[
            PropertyEdge(edge_id=f"e{i}", source_id=f"n{u}", target_id=f"n{v}", type="KNOWS")
            for i, (u, v) in enumerate(graph.edges)
        ],
    )


class TrainedGraphModelTests(unittest.TestCase):
    """The real algorithms, trained for a few seconds on a real 34-node graph."""

    def test_leiden_and_louvain_find_higher_modularity_than_greedy(self) -> None:
        modularity = {
            algorithm: CommunityDetectionEnricher(CommunityDetectionConfig(algorithm=algorithm))
            .enrich(karate_club())
            .metadata["community_detection"]["modularity"]
            for algorithm in ("greedy_modularity", "louvain", "leiden")
        }
        self.assertGreater(modularity["leiden"], modularity["greedy_modularity"])
        self.assertGreater(modularity["louvain"], modularity["greedy_modularity"])

    def test_node2vec_vectors_separate_the_two_real_factions(self) -> None:
        graph = Node2VecEmbedder(Node2VecConfig(epochs=3)).enrich(karate_club())
        vectors = {n.properties["club"]: [] for n in graph.nodes}
        for node in graph.nodes:
            vectors[node.properties["club"]].append(node.properties["node2vec_embedding"])

        def mean_cosine(left, right):
            pairs = [(a, b) for a in left for b in right if a is not b]
            return sum(sum(x * y for x, y in zip(a, b, strict=True)) for a, b in pairs) / len(pairs)

        hi, officer = vectors["Mr. Hi"], vectors["Officer"]
        self.assertGreater(mean_cosine(hi, hi), mean_cosine(hi, officer))
        self.assertGreater(mean_cosine(officer, officer), mean_cosine(hi, officer))

    def test_graphsage_trains_and_ranks_held_out_edges_above_non_edges(self) -> None:
        graph = GraphSAGELinkPredictor(GraphSAGEConfig(epochs=150)).enrich(karate_club())
        report = graph.metadata["graphsage_link_prediction"]

        self.assertGreater(report["validation_auc"], 0.5)
        self.assertEqual(report["train_edges"] + report["validation_edges"], 78)
        self.assertTrue(all(len(n.properties["graphsage_embedding"]) == 16 for n in graph.nodes))
        existing = {(e.source_id, e.target_id) for e in graph.edges}
        self.assertTrue(all((p["source_id"], p["target_id"]) not in existing for p in report["predictions"]))

    def test_transe_trains_with_pykeen_and_reports_held_out_ranking(self) -> None:
        graph = TransEEmbedder(TransEConfig(dimensions=16, epochs=30)).enrich(karate_club())
        report = graph.metadata["kg_embedding"]

        self.assertEqual((report["model"], report["library"], report["triples"]), ("TransE", "pykeen", 78))
        self.assertGreater(report["held_out_triples"], 0)
        self.assertGreater(report["hits_at_10"], 0.0)
        self.assertTrue(all(len(n.properties["kg_embedding"]) == 16 for n in graph.nodes))


if __name__ == "__main__":
    unittest.main()
