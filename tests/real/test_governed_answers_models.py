"""Real tier: a real language model asks through business terms and reads claims, and code holds it to the graph."""

from __future__ import annotations

from knowledge_graphs.capabilities.agent_memory.memory import TemporalAgentMemory
from knowledge_graphs.capabilities.fact_verification.grounding import GroundedTextVerifier
from knowledge_graphs.capabilities.fact_verification.lookup import FactLookupVerifier
from knowledge_graphs.capabilities.graphrag.index import KnowledgeIndex
from knowledge_graphs.capabilities.semantic_layer_governance.questions import SemanticLayerAnswerer
from knowledge_graphs.capabilities.semantic_layer_governance.terms import BusinessSemanticLayer
from tests.capabilities.test_fact_verification_contract import studio
from tests.capabilities.test_semantic_layer_contract import TERMS, shop


def test_a_model_answers_through_the_terms(ollama_llm) -> None:
    layer = BusinessSemanticLayer(shop(), TERMS)
    answering = SemanticLayerAnswerer(layer, ollama_llm)
    found = answering.answer("What are the takings by product?")
    assert found.status == "answered" and set(found.rows) == {("Ink", 16.0), ("Pen", 6.0), (None, 9.0)}
    assert layer.ask(found.attempts[-1].query).rows == found.rows


def test_a_models_verdicts_are_never_more_than_the_graph_confirms(ollama_llm) -> None:
    lookup = FactLookupVerifier(KnowledgeIndex(studio()), single_valued=["has artist", "has genre", "seconds"])
    report = GroundedTextVerifier(lookup, ollama_llm).check(
        "The album Powerage has the artist AC/DC. The track Mustapha has the genre Opera. Queen was founded in London.")
    first, second, third = (verdict.outcome for verdict in report.verdicts)
    assert first == "supported" and second in {"refuted", "unknown"} and third == "unknown", report


def test_a_memory_keeps_what_a_model_reads_and_only_what_can_be(ollama_llm) -> None:
    memory = TemporalAgentMemory.with_llm(ollama_llm)
    memory.add_episode("Ben works at Northwind since 2019.", time="2024-01-10", actor="Ada")
    memory.add_episode("Ben left Northwind in March 2024.", time="2024-04-01", actor="Ada")
    held = {when: [memory.entities[item.object].properties["name"] for item in memory.facts.as_of(when)] for when in ("2023", "2024-05")}
    assert held == {"2023": ["Northwind"], "2024-05": []}
    found = memory.search("Where does Ben work?", as_of="2024-02-01")
    assert "Ben works at Northwind (since 2019-01-01 until 2024-03-01)" in [fact.sentence() for fact in found.facts]
