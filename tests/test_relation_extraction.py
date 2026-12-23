from __future__ import annotations

import unittest

from knowledge_graphs.capabilities.relation_extraction.relations import (
    DependencyPatternRelationExtractor,
    GlinerLLMRelationTypingExtractor,
    OpenIERelationExtractor,
    RebelRelationExtractor,
    RelationTypingConfig,
)
from knowledge_graphs.domain.models import SourceRecord
from knowledge_graphs.llm.testing import question, scripted_llm


class FakeGlinerModel:
    def predict_entities(
        self,
        text: str,
        labels: list[str],
        *,
        threshold: float = 0.5,
        flat_ner: bool = True,
    ) -> list[dict[str, object]]:
        _ = threshold, flat_ner
        spans = {
            "Incident": "INCIDENT-1042",
            "System": "Recommendation API",
            "Date": "2026-07-09",
        }
        entities: list[dict[str, object]] = []
        for label, value in spans.items():
            if label not in labels:
                continue
            start = text.find(value)
            if start >= 0:
                entities.append(
                    {
                        "text": value,
                        "label": label,
                        "start": start,
                        "end": start + len(value),
                        "score": 0.92,
                    }
                )
        return entities


class FakeRebelPipeline:
    def __call__(self, text: str, **kwargs: object) -> list[dict[str, str]]:
        _ = text, kwargs
        return [
            {
                "generated_text": (
                    "<triplet> Ada Lovelace <subj> Analytical Engine <obj> created"
                )
            }
        ]


class RelationExtractionTests(unittest.TestCase):
    def test_openie_extractor_emits_evidence_backed_relation_candidates(self) -> None:
        source = SourceRecord.from_text(
            "Ada Lovelace works at Analytical Engine Lab.",
            source_name="memory://openie",
        )

        batch = OpenIERelationExtractor().extract(source)

        self.assertEqual(len(batch.relations), 1)
        relation = batch.relations[0]
        self.assertEqual(relation.relation_type, "WORKS_AT")
        self.assertEqual(relation.properties["source_name"], "Ada Lovelace")
        self.assertEqual(relation.properties["target_name"], "Analytical Engine Lab")
        self.assertEqual(relation.evidence[0].text, "Ada Lovelace works at Analytical Engine Lab")
        self.assertEqual(len(batch.entities), 2)

    def test_dependency_pattern_extractor_emits_configured_relation_types(self) -> None:
        source = SourceRecord.from_text(
            "Grace Hopper reports to Ada Lovelace.",
            source_name="memory://dependency-pattern",
        )

        batch = DependencyPatternRelationExtractor().extract(source)

        self.assertEqual(len(batch.relations), 1)
        relation = batch.relations[0]
        self.assertEqual(relation.relation_type, "REPORTS_TO")
        self.assertEqual(relation.properties["dependency_pattern"], "reports_to")
        self.assertEqual(relation.properties["source_name"], "Grace Hopper")
        self.assertEqual(relation.properties["target_name"], "Ada Lovelace")

    def test_gliner_entities_plus_llm_relation_typing(self) -> None:
        text = "INCIDENT-1042 affected Recommendation API on 2026-07-09."
        source = SourceRecord.from_text(text, source_name="memory://gliner-llm-relations")

        def reply(messages: object) -> str:
            statement = "INCIDENT-1042 AFFECTED Recommendation API"
            return statement if f"- {statement}" in question(messages) else "NONE"  # type: ignore[arg-type]

        llm = scripted_llm(reply)
        config = RelationTypingConfig(
            entity_labels=["Incident", "System", "Date"],
            allowed_relationship_types=["AFFECTED", "RELATED_TO"],
        )
        batch = GlinerLLMRelationTypingExtractor(
            llm,
            config=config,
            gliner_model=FakeGlinerModel(),
        ).extract(source)

        self.assertEqual([entity.name for entity in batch.entities], ["INCIDENT-1042", "Recommendation API", "2026-07-09"])
        self.assertEqual(len(batch.relations), 1)
        relation = batch.relations[0]
        self.assertEqual(relation.relation_type, "AFFECTED")
        self.assertEqual(relation.properties["source_name"], "INCIDENT-1042")
        self.assertEqual(relation.properties["target_name"], "Recommendation API")
        self.assertEqual(relation.properties["prompt"], "relation_statement@1/default")
        # Evidence is cut from the source by code: first mention to second mention.
        self.assertEqual(relation.evidence[0].text, "INCIDENT-1042 affected Recommendation API")
        # Three mentions in one sentence -> three pairs, one single-answer call each;
        # each call offers every type in both directions as a written-out statement.
        self.assertEqual(len(llm.implementation.calls), 3)  # type: ignore[attr-defined]
        self.assertEqual(batch.metadata["relation_typing"], {"pairs": 3, "asked": 3, "none": 2, "unparseable": 0})
        offered = question(llm.implementation.calls[0][0])  # type: ignore[attr-defined]
        self.assertIn("- Recommendation API AFFECTED INCIDENT-1042", offered)

    def test_relation_typing_config_loads_from_yaml(self) -> None:
        config = RelationTypingConfig.from_yaml("configs/gliner_llm_relation_typing.example.yaml")

        self.assertIn("Incident", config.entity_labels)
        self.assertIn("AFFECTED", config.allowed_relationship_types)
        self.assertEqual(config.schema_version, "v1")

    def test_rebel_states_several_facts_about_one_subject_in_a_row(self) -> None:
        source = SourceRecord.from_text(
            "Antoine Taschereau (October 26, 1797 – June 11, 1862) was the son of Gabriel Taschereau. Gabriel died in 1809.",
            source_name="memory://rebel-several",
        )
        said = (
            "<s><triplet> Antoine Taschereau <subj> October 26, 1797 <obj> date of birth <subj> June 11, 1862 <obj> date of death "
            "<subj> Gabriel Taschereau <obj> father <triplet> Gabriel Taschereau <subj> 1809 <obj> date of death</s>"
        )

        batch = RebelRelationExtractor(pipeline=lambda text, **_: [said]).extract(source)

        self.assertEqual(
            {(r.properties["source_name"], r.properties["generated_relation"], r.properties["target_name"]) for r in batch.relations},
            {
                ("Antoine Taschereau", "date of birth", "October 26, 1797"),
                ("Antoine Taschereau", "date of death", "June 11, 1862"),
                ("Antoine Taschereau", "father", "Gabriel Taschereau"),
                ("Gabriel Taschereau", "date of death", "1809"),
            },
        )

    def test_rebel_adapter_parses_generated_triples(self) -> None:
        source = SourceRecord.from_text(
            "Ada Lovelace created Analytical Engine.",
            source_name="memory://rebel",
        )

        batch = RebelRelationExtractor(pipeline=FakeRebelPipeline()).extract(source)

        self.assertEqual(len(batch.relations), 1)
        relation = batch.relations[0]
        self.assertEqual(relation.relation_type, "CREATED")
        self.assertEqual(relation.properties["source_name"], "Ada Lovelace")
        self.assertEqual(relation.properties["target_name"], "Analytical Engine")
        self.assertTrue(relation.evidence)

if __name__ == "__main__":
    unittest.main()
