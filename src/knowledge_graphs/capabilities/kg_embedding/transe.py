"""TransE knowledge-graph embeddings, trained with PyKEEN.

TransE learns one vector per entity and per relation so that
``head + relation ≈ tail`` for the graph's triples. Some triples are held out
to report MRR and Hits@10, i.e. how well the embedding predicts a missing
head or tail, so the result says how much structure it actually captured.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from knowledge_graphs.capabilities.graph_analytics.graph_ml import _apply_node_properties
from knowledge_graphs.core.errors import AdapterNotConfigured
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.graph_objects import PropertyGraph
from knowledge_graphs.domain.models import JsonDict

log = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class TransEConfig:
    dimensions: int = 32
    epochs: int = 100
    learning_rate: float = 0.01
    test_fraction: float = 0.1
    """Share of triples held out for MRR/Hits@10; evaluation is skipped below 20 triples."""
    seed: int = 13
    property_name: str = "kg_embedding"
    device: str = "cpu"


@variant(
    "kg_embedding",
    "translational",
    name="transe_embedder",
    role="enricher",
    kind="ml",
    requires=("pykeen",),
    sources=[
        "s0fce3a3b516",  # A TransE-based model for entity and relationship prediction in knowledge graphs (2025)
        "sb9d24aebb50",  # PyKEEN 1.0: A Python Library for Training and Evaluating Knowledge Graph Embeddings (2020)
        "s75e3eb5c9cd",  # Enhancing PyKEEN with Multiple Negative Sampling Solutions for Knowledge Graph Embedding Models (2025)
    ],
)
class TransEEmbedder:
    """Train TransE on the graph's (source, edge type, target) triples; store one vector per node."""

    name = "transe_embedder"
    technique = "translational"

    def __init__(self, config: TransEConfig | None = None) -> None:
        self.config = config or TransEConfig()

    def enrich(self, graph: PropertyGraph) -> PropertyGraph:
        try:
            import numpy as np
            from pykeen.pipeline import pipeline
            from pykeen.triples import TriplesFactory
        except ImportError as exc:  # pragma: no cover - pykeen is a dependency
            raise AdapterNotConfigured("PyKEEN is not installed. Fix: `pip install -e .`") from exc

        node_ids = {node.node_id for node in graph.nodes}
        triples = sorted(
            {(e.source_id, e.type, e.target_id) for e in graph.edges if e.source_id in node_ids and e.target_id in node_ids}
        )
        if len(triples) < 2:
            raise ValueError(f"TransE needs at least 2 triples; this graph has {len(triples)}")
        factory = TriplesFactory.from_labeled_triples(np.array(triples, dtype=str))
        evaluate = self.config.test_fraction > 0 and len(triples) >= 20
        if evaluate:
            training, testing = factory.split(
                [1 - self.config.test_fraction, self.config.test_fraction], random_state=self.config.seed
            )
        else:
            training, testing = factory, factory
        log.info(
            "training TransE: %d triples, %d entities, %d relations, %d epochs",
            len(triples), factory.num_entities, factory.num_relations, self.config.epochs,
        )
        result = pipeline(
            training=training,
            testing=testing,
            model="TransE",
            model_kwargs={"embedding_dim": self.config.dimensions},
            optimizer_kwargs={"lr": self.config.learning_rate},
            training_kwargs={"num_epochs": self.config.epochs, "use_tqdm": False, "batch_size": 256},
            evaluation_kwargs={"use_tqdm": False, "batch_size": 256},
            random_seed=self.config.seed,
            device=self.config.device,
        )
        vectors = result.model.entity_representations[0](indices=None).detach().cpu().numpy()
        properties = {
            entity: {self.config.property_name: [round(float(v), 6) for v in vectors[index]]}
            for entity, index in factory.entity_to_id.items()
        }
        report: JsonDict = {
            "model": "TransE",
            "library": "pykeen",
            "dimensions": self.config.dimensions,
            "epochs": self.config.epochs,
            "triples": len(triples),
            "entities": factory.num_entities,
            "relations": factory.num_relations,
            "final_loss": round(float(result.losses[-1]), 6) if result.losses else None,
            "held_out_triples": testing.num_triples if evaluate else 0,
        }
        if evaluate:
            metrics = result.metric_results
            report["mrr"] = round(float(metrics.get_metric("both.realistic.inverse_harmonic_mean_rank")), 6)
            report["hits_at_10"] = round(float(metrics.get_metric("both.realistic.hits_at_10")), 6)
        log.info("TransE done: %s", {k: report[k] for k in ("final_loss", "mrr", "hits_at_10") if k in report})
        return _apply_node_properties(graph, properties, metadata={"kg_embedding": report, "enriched_by": self.name})


__all__ = ["TransEConfig", "TransEEmbedder"]
