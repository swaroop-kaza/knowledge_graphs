import copy
import gzip
import json
from pathlib import Path

import pytest
import yaml

from knowledge_graphs.research.taxonomy import load_taxonomy

ROOT = Path(__file__).resolve().parents[1]
TAXONOMY = ROOT / "catalog" / "taxonomy.yaml"
GENERATED = ROOT / "catalog" / "generated"


@pytest.fixture(scope="session")
def taxonomy():
    return load_taxonomy(TAXONOMY)


@pytest.fixture(scope="session")
def _raw_taxonomy():
    return yaml.safe_load(TAXONOMY.read_text())


@pytest.fixture
def raw_taxonomy(_raw_taxonomy):
    """A fresh, mutable copy of catalog/taxonomy.yaml for negative tests."""
    return copy.deepcopy(_raw_taxonomy)


@pytest.fixture(scope="session")
def catalog_ids():
    """Source ids in the committed catalog (built by ``make research``)."""
    path = GENERATED / "sources.jsonl.gz"
    if not path.exists():
        pytest.skip("catalog not built — run `make research`")
    with gzip.open(path, "rt") as handle:
        return {json.loads(line)["id"] for line in handle}


@pytest.fixture(scope="session")
def generated_insights():
    path = GENERATED / "insights.json"
    if not path.exists():
        pytest.skip("catalog not built — run `make research`")
    return json.loads(path.read_text())


class HashVectorStandIn:
    """Unit-test stand-in for the embedding vector backend: signed token hashing, no model.

    It ranks by token overlap only, so it is fast and deterministic but has no notion of
    meaning. The ``real`` tier and every library default use ``EmbeddingVectorWorkloadBackend``.
    """

    backend_id = "unit-test-hash-vector"

    def prepare(self, _graph):
        """Nothing to load or index: hashing needs no model."""

    def snapshot_id(self, graph_sha256):
        return f"{self.backend_id}:{graph_sha256}"

    def query(self, graph, query):
        from knowledge_graphs.capabilities.evaluation_metrics import graph_bound_suite as suite
        from knowledge_graphs.common.vectors import cosine

        eligible = suite._select_nodes(graph, query.candidates)
        allowed_ids = {node.node_id for node in suite._select_nodes(graph, query.allowed)}
        query_vector = _hash_vector(query.query_text, query.dimensions)
        scored = [
            (cosine(query_vector, _hash_vector(suite._node_search_text(node), query.dimensions)), node.node_id)
            for node in eligible
            if node.node_id in allowed_ids
        ]
        ranking = [node_id for _, node_id in sorted(scored, key=lambda item: (-item[0], item[1]))[: query.k]]
        return suite.VectorWorkloadObservation(
            ranking=ranking,
            allowed_ids=sorted(allowed_ids),
            eligible_ids=[node.node_id for node in eligible],
            indexed_item_count=len(eligible),
            peak_memory_bytes=0,
        )


def _hash_vector(value, dimensions):
    import hashlib

    from knowledge_graphs.capabilities.evaluation_metrics.graph_bound_suite import _tokens

    vector = [0.0] * dimensions
    for token in _tokens(value):
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        vector[int.from_bytes(digest[:4], "big") % dimensions] += 1.0 if digest[4] % 2 == 0 else -1.0
    return vector


@pytest.fixture(autouse=True)
def _unit_vector_backend(request, monkeypatch):
    """Fast tests use the hash stand-in; tests marked ``real`` load the embedding model."""

    if request.node.get_closest_marker("real"):
        return
    from knowledge_graphs.capabilities.evaluation_metrics import graph_bound_suite

    monkeypatch.setattr(graph_bound_suite, "EmbeddingVectorWorkloadBackend", lambda *a, **k: HashVectorStandIn())
