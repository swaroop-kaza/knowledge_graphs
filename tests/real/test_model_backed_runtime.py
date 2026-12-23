"""The model-backed text runtime on the real local models and Ollama.

Loads GLiNER, GLiNER RelEx, BERT NER, spaCy, MiniLM, the STS-B cross-encoder and REBEL
from the Hugging Face cache and asks the Ollama model one question per mention
pair. A model that is not cached fails with its download command.
"""

from __future__ import annotations

import pytest

from knowledge_graphs.capabilities.construction_pipeline.unstructured_runtime import (
    ModelBackedRuntime,
)
from knowledge_graphs.capabilities.entity_extraction.gliner import (
    GlinerConfig,
    GlinerEntityExtractor,
)
from knowledge_graphs.capabilities.llm_kg_construction.claims import LLMClaimExtractor
from knowledge_graphs.capabilities.ontology_schema.unstructured_governance import (
    GovernedUnstructuredSchema,
)
from knowledge_graphs.capabilities.relation_extraction.model_relations import (
    GlinerRelationConfig,
    GlinerRelationExtractor,
)
from knowledge_graphs.capabilities.relation_extraction.relations import RebelRelationExtractor
from knowledge_graphs.domain.models import SourceRecord
from knowledge_graphs.runtime.model_factory import ModelSettings

TEXT = (
    "Alan Turing worked at Bletchley Park. Bletchley Park is located in Buckinghamshire. "
    "Turing designed the Bombe with Gordon Welchman."
)
_STRUCTURAL = {"HAS_MENTION", "DENOTES_OBSERVED_ENTITY", "ASSERTS", "HAS_SUBJECT", "HAS_OBJECT"}


@pytest.fixture(scope="module")
def runtime(ollama_llm) -> ModelBackedRuntime:
    return ModelBackedRuntime.from_settings(ModelSettings(), llm=ollama_llm)


def test_gliner_entity_extractor_finds_people_and_places() -> None:
    extractor = GlinerEntityExtractor(GlinerConfig(labels=["Person", "Location"], threshold=0.4))

    batch = extractor.extract(
        SourceRecord.from_text("Alan Turing worked at Bletchley Park.", source_type="text")
    )

    found = {(entity.name, entity.entity_type) for entity in batch.entities}
    assert ("Alan Turing", "Person") in found
    assert any(name == "Bletchley Park" for name, _ in found)


def test_every_configured_provider_runs_and_the_graph_holds_the_stated_relations(runtime) -> None:
    batch = runtime.extract(
        SourceRecord.from_text(TEXT, source_type="text", source_name="turing.txt")
    )

    names = {entity.candidate_id: entity.name for entity in batch.entities}
    relations = {
        (names[r.source], r.relation_type, names[r.target])
        for r in batch.relations
        if r.relation_type not in _STRUCTURAL
    }
    assert ("Alan Turing", "WORKS_AT", "Bletchley Park") in relations
    assert ("Bletchley Park", "LOCATED_IN", "Buckinghamshire") in relations
    metadata = batch.metadata["model_backed_runtime"]
    assert set(metadata["provider_ids"]) <= set(metadata["participating_provider_ids"])
    assert metadata["final_resource_shacl_conforms"] is True
    assert len(metadata["model_versions"]) == 6
    diagnostics = {
        row["provider_id"]: row
        for row in runtime.providers.claim_extractor.last_provider_diagnostics
    }
    assert diagnostics["llm_ollama"]["emitted_claim_count"] > 0


def test_gliner_relation_extractor_finds_the_relations_it_is_asked_for() -> None:
    config = GlinerRelationConfig(entity_labels=["person", "film"], relation_labels=["director", "spouse"])
    source = SourceRecord.from_text(
        "Confidentially Connie is a 1953 film directed by Edward Buzzell. Buzzell was married to Ona Munson.", source_name="memory://gliner-relex")
    batch = GlinerRelationExtractor(config).extract(source)
    found = {(item.properties["source_name"], item.relation_type, item.properties["target_name"]) for item in batch.relations}
    assert ("Confidentially Connie", "DIRECTOR", "Edward Buzzell") in found


def test_rebel_generates_triples_with_its_marker_tokens_intact() -> None:
    # Needs the optional REBEL model: `hf download Babelscape/rebel-large --exclude pytorch_model.bin`.
    source = SourceRecord.from_text(
        "Alan Turing was born in Maida Vale, London.", source_name="memory://rebel-real"
    )

    batch = RebelRelationExtractor().extract(source)

    triples = {
        (r.properties["source_name"], r.relation_type, r.properties["target_name"])
        for r in batch.relations
    }
    assert ("Alan Turing", "PLACE_OF_BIRTH", "Maida Vale") in triples


def test_llm_claim_extractor_answers_from_the_governed_predicates(ollama_llm) -> None:
    extractor = LLMClaimExtractor.for_schema(
        ollama_llm, GovernedUnstructuredSchema.from_package_resource()
    )

    assert "works at" in extractor.predicates and extractor.predicates["works at"] == "works_at"
