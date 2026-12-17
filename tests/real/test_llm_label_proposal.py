"""LLM label proposal against a real local model (ontology_learning / llm_ontology_engineering)."""

from knowledge_graphs.core import discover

TEXT = (
    "The Recommendation API returned 503 errors after the ranking release. "
    "Asha Rao from the Platform Team rolled back version 2.4.0 and opened INCIDENT-1042."
)


def test_llm_label_proposal_proposes_reviewed_entity_labels(ollama_llm):
    proposer = discover().create("llm_label_proposal", llm=ollama_llm)
    result = proposer.propose(TEXT)

    assert result.provider == "ollama" and result.model
    assert result.proposed_labels, "the model proposed no labels"
    assert all(label.name.strip() for label in result.proposed_labels)
    assert set(result.reviewed_label_names) <= {label.name for label in result.proposed_labels}
