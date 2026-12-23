"""LLM graph extraction from text, built only from single-answer prompts.

Three questions, each answered with one value, replace the old "return the
whole graph as JSON" prompt:

1. ``next_entity`` – sentence by sentence, asked repeatedly: one more mention
   copied from the sentence, or NONE. Skipped when a ``mention_extractor``
   (regex, gazetteer, GLiNER, ... any entity extractor) supplies the mentions,
   which small local models need: they type and relate well but discover poorly;
2. ``entity_type`` – per mention: one allowed type, or NONE (the mention is dropped; a type
   the model named that is not allowed is counted in ``types_not_allowed``);
3. ``relation_statement`` – per pair of typed mentions sharing a sentence: the one
   statement "<A> <TYPE> <B>" (any type, either direction) the text makes, or NONE.

Every mention and every relation's evidence is located in the source text by
code, so nothing the model invents can enter the graph. The cost is more,
smaller calls; ``max_entities`` and ``max_pairs`` bound it.
"""

from __future__ import annotations

from collections import Counter
from typing import Protocol

from pydantic import Field

from knowledge_graphs.capabilities.relation_extraction.llm_pairwise import (
    MentionSpan,
)
from knowledge_graphs.capabilities.relation_extraction.relations import (
    LLMRelationTypingSettings,
    RelationAssembly,
)
from knowledge_graphs.common.text import sentence_spans
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.models import ConstructionBatch, SourceRecord
from knowledge_graphs.llm import LLM, OutputError


class MentionExtractor(Protocol):
    """Any entity extractor: ``extract(source)`` returns a batch whose entities name their mentions."""

    def extract(self, source: SourceRecord) -> ConstructionBatch:
        """Return the entities in ``source``, each naming its mentions."""


class LLMGraphExtractionConfig(LLMRelationTypingSettings):
    """Limits and vocabularies for :class:`LLMGraphExtractor`."""

    allowed_node_types: list[str] = Field(default_factory=lambda: ["Person", "Organization", "System", "Concept", "Event"])
    allowed_relationship_types: list[str] = Field(default_factory=lambda: ["RELATED_TO", "MENTIONS", "OWNS", "USES"])
    max_entities: int = Field(default=30, ge=1, description="cap on mentions (and next_entity calls) per source")


@variant(
    "llm_kg_construction",
    "schema_guided_extraction",
    name="llm_graph_extractor",
    role="extractor",
    kind="llm",
    inputs=('text',),
    requires=('llm',),
    sources=[
        "s43b455604ea",  # Where, How, and What to Ground: Evaluating Ontology-Guided LLM-based Knowledge Graph Constructi (2026)
        "s1ecd487bb09",  # Where, How, and What to Ground: Evaluating Ontology-Guided LLM-based Knowledge Graph Constructi
        "s6fbab8a1b50",  # AttacKG+:Boosting Attack Knowledge Graph Construction with Large Language Models (2024)
    ],
)
class LLMGraphExtractor:
    """Extract evidence-grounded entities and relations with any LLM provider."""

    name = "llm_graph_extractor"
    technique = "llm_graph_extraction"

    def __init__(
        self,
        llm: LLM,
        *,
        config: LLMGraphExtractionConfig | None = None,
        allowed_node_types: list[str] | None = None,
        allowed_relationship_types: list[str] | None = None,
        mention_extractor: MentionExtractor | None = None,
    ) -> None:
        self.llm = llm
        self.mention_extractor = mention_extractor
        updates = {
            key: value
            for key, value in {
                "allowed_node_types": allowed_node_types,
                "allowed_relationship_types": allowed_relationship_types,
            }.items()
            if value
        }
        self.config = (config or LLMGraphExtractionConfig()).model_copy(update=updates)

    def extract(self, source: SourceRecord) -> ConstructionBatch:
        text = source.content or "\n".join(repr(row) for row in source.records)
        if self.mention_extractor is not None:
            names = [entity.name for entity in self.mention_extractor.extract(source).entities]
            surfaces, stop_reason = list(dict.fromkeys(names))[: self.config.max_entities], "mention_extractor"
        else:
            surfaces, stop_reason = self._discover(text)
        assembly = RelationAssembly(
            source,
            extractor_name=self.name,
            technique=self.technique,
            schema_version=self.config.schema_version,
        )
        mentions: list[MentionSpan] = []
        untyped = 0
        unlisted: Counter[str] = Counter()
        for surface in surfaces:
            try:
                answer = self.llm.ask(
                    "entity_type", text=text, mention=surface, entity_types=self.config.allowed_node_types
                )
            except OutputError:
                untyped += 1
                continue
            if answer.value is None:
                untyped += 1
                unlisted.update([answer.unlisted] if answer.unlisted else [])
                continue
            entity = assembly.add_entity(
                surface,
                entity_type=str(answer.value),
                confidence=self.config.default_confidence,
                properties={"prompt": answer.prompt, **self.llm.describe()},
            )
            if entity is not None:
                start = int(entity.properties["start"])
                mentions.append(MentionSpan(entity.name, start, int(entity.properties["end"])))
        stats = assembly.add_llm_typed_relations(self.llm, mentions, self.config)
        return assembly.batch(
            metadata={
                "extractor": self.name,
                "mentions_found": len(surfaces),
                "mentions_untyped": untyped,
                "types_not_allowed": dict(unlisted.most_common()),
                "discovery_stop": stop_reason,
                "relation_typing": stats.as_dict(),
                **self.llm.describe(),
            }
        )

    def _discover(self, text: str) -> tuple[list[str], str]:
        """Per sentence, ask ``next_entity`` until NONE or a repeat; stop at ``max_entities`` or an unusable answer."""
        found: list[str] = []
        for start, end in sentence_spans(text):
            in_sentence: list[str] = []
            while len(found) < self.config.max_entities:
                try:
                    answer = self.llm.ask("next_entity", text=text[start:end], found=in_sentence)
                except OutputError:
                    return found, "unusable_answer"
                surface = str(answer.value or "").strip()
                if not surface or surface.casefold() in {item.casefold() for item in in_sentence}:
                    break
                in_sentence.append(surface)
                if surface.casefold() not in {item.casefold() for item in found}:
                    found.append(surface)
            if len(found) >= self.config.max_entities:
                return found, "max_entities"
        return found, "none"


__all__ = ["LLMGraphExtractionConfig", "LLMGraphExtractor", "MentionExtractor"]
