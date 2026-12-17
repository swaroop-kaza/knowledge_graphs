from knowledge_graphs.research.classify import classify_all, classify_source
from knowledge_graphs.research.sources import Source, source_id


def src(title, *, description=None, topics=(), channel="semantic-scholar", kind="paper", url=None):
    return Source(
        id=source_id(url or f"https://example.org/{title}"), url=url or f"https://example.org/{title}",
        kind=kind, channel=channel, title=title, description=description, search_topics=list(topics),
    )


def test_text_evidence_maps_to_capability_and_technique(taxonomy):
    res = classify_source(taxonomy, src("A Unified Framework for Rank-based Evaluation Metrics for Link Prediction"))
    assert res.evidence == "text"
    assert {"evaluation_metrics", "link_prediction"} <= set(res.capabilities)
    assert "ranking_metrics" in res.techniques


def test_graphrag_source(taxonomy):
    res = classify_source(taxonomy, src("From Local to Global: A GraphRAG approach to query-focused summarization"))
    assert res.primary == "graphrag"


def test_topic_is_only_a_fallback(taxonomy):
    res = classify_source(taxonomy, src("Untitled notebook", topics=["Topic: graphrag"]))
    assert res.evidence == "topic"
    assert res.capabilities == ["graphrag"]
    own = classify_source(taxonomy, src("Entity resolution at scale with Splink", topics=["Topic: graphrag"]))
    assert own.evidence == "text" and "graphrag" not in own.capabilities


def test_precision_guards(taxonomy):
    # "metric learning" and "geometric" are not evaluation metrics.
    for title in ("Deep metric learning for image retrieval", "Geometric deep learning on point clouds"):
        assert "evaluation_metrics" not in classify_source(taxonomy, src(title)).capabilities, title


def test_facets_tag_without_creating_capabilities(taxonomy):
    res = classify_source(taxonomy, src("Drug repurposing with a biomedical knowledge graph and large language models"))
    assert "biomedical" in res.domains
    assert "llm" in res.paradigms


def test_quality_flags(taxonomy):
    spam = [src("Benchmarking every graph database on the same workload", channel="dev-to", kind="article",
                url=f"https://dev.to/p/{i}") for i in range(5)]
    generic = src("Knowledge Graph", kind="article", channel="medium")
    citespace = src("Research hotspots of knowledge graphs: a CiteSpace bibliometric analysis")
    results = classify_all(taxonomy, [*spam, generic, citespace])
    assert all("spam_suspect" in results[s.id].flags for s in spam)
    assert "generic_title" in results[generic.id].flags
    assert "bibliometric_map" in results[citespace.id].genres
