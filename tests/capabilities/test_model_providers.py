"""Model-backed mention, relation and claim providers, with small stand-in backends.

These are the fast unit tests: each backend is a stand-in that returns fixed
inferences, so the tests check offsets, provenance and ensemble voting without
loading a model. tests/real/test_model_backed_runtime.py runs the same
providers on the real local models.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from knowledge_graphs.capabilities.construction_pipeline.unstructured_pipeline import (
    ConservativeCoreferenceResolver,
    RuleSegmenter,
)
from knowledge_graphs.capabilities.entity_extraction.mentions import (
    GlinerMentionDetector,
    MentionEnsemble,
    ModelMentionDetector,
    SpacyMentionDetector,
    TransformersMentionDetector,
)
from knowledge_graphs.capabilities.llm_kg_construction.claims import (
    ClaimEnsemble,
    LLMClaimExtractor,
)
from knowledge_graphs.capabilities.relation_extraction.model_relations import (
    GlinerRelationExtractor,
    GlinerRelExClaimExtractor,
)
from knowledge_graphs.domain.claim import Claim, ClaimKind, DocumentRef, Provenance
from knowledge_graphs.domain.models import SourceRecord
from knowledge_graphs.runtime.model_contracts import (
    ExactSpanOutput,
    LocalModel,
    MandatoryProviderError,
    MentionInference,
    ModelProviderConfig,
    ProviderOutputError,
    RelationInference,
)


class FakeMentionBackend:
    def __init__(
        self,
        outputs: tuple[MentionInference, ...] = (),
        *,
        error: Exception | None = None,
        calls: list[str] | None = None,
        name: str = "provider",
    ) -> None:
        self.outputs = outputs
        self.error = error
        self.calls = calls
        self.name = name

    def infer(self, text: str) -> tuple[MentionInference, ...]:
        if self.calls is not None:
            self.calls.append(self.name)
        if self.error is not None:
            raise self.error
        return self.outputs


class FakeRelationBackend:
    def __init__(
        self,
        outputs: tuple[RelationInference, ...] = (),
        *,
        error: Exception | None = None,
        calls: list[str] | None = None,
        name: str = "provider",
    ) -> None:
        self.outputs = outputs
        self.error = error
        self.calls = calls
        self.name = name

    def infer(self, text: str) -> tuple[RelationInference, ...]:
        if self.calls is not None:
            self.calls.append(self.name)
        if self.error is not None:
            raise self.error
        return self.outputs



def _artifact(directory: Path, name: str, *, repo_id: str, backend: str, task: str = "", device: str = "cpu") -> LocalModel:
    del task
    path = directory / name
    path.mkdir()
    return LocalModel(
        name=name, repo_id=repo_id, revision="a" * 40, backend=backend, device=device, local_path=path.resolve()
    )


def _document(text: str = "Ada founded Acme in 2020."):
    source = SourceRecord.from_text(text, source_name="test.txt")
    document = DocumentRef.from_source(source)
    segments = RuleSegmenter().segment(document, text)
    return document, segments


class StubClaimProvider:
    """Returns one fixed "Ada founded Acme" claim, like a model that always agrees."""

    def __init__(self, name: str, *, error: Exception | None = None, calls: list[str] | None = None) -> None:
        self.provider_id = name
        self.error = error
        self.calls = calls

    def extract(self, document, text, segments, mentions):
        del mentions
        if self.calls is not None:
            self.calls.append(self.provider_id)
        if self.error is not None:
            raise self.error
        return (
            Claim(
                document=document,
                kind=ClaimKind.RELATION,
                subject="Ada",
                predicate="founded",
                object="Acme",
                evidence=(segments[0],),
                provenance=Provenance(
                    extractor=f"{self.provider_id}_extractor",
                    provider=self.provider_id,
                    model_version=f"{self.provider_id}@abc",
                    configuration_id=f"{self.provider_id}-v1",
                    confidence=0.9,
                ),
            ),
        )



class ExactMentionProviderTests(unittest.TestCase):
    def test_three_real_detector_adapters_preserve_offsets_and_provenance(self) -> None:
        text = "Ada founded Acme."
        document, segments = _document(text)
        raw = (
            MentionInference(
                start=0,
                end=3,
                text="Ada",
                entity_type="Person",
                confidence=0.93,
            ),
        )
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            gliner_artifact = _artifact(
                root,
                "gliner",
                repo_id="gliner-community/gliner_small-v2.5",
                backend="gliner",
                task="token-classification",
            )
            transformer_artifact = _artifact(
                root,
                "transformer",
                repo_id="dslim/bert-base-NER",
                backend="transformers",
                task="token-classification",
            )
            spacy_artifact = _artifact(
                root,
                "spacy",
                repo_id="spacy/en_core_web_sm",
                backend="spacy",
                task="sentence-pos-ner",
            )
            providers = (
                GlinerMentionDetector(
                    gliner_artifact,
                    labels=("Person",),
                    backend=FakeMentionBackend(raw),
                ),
                TransformersMentionDetector(
                    transformer_artifact,
                    backend=FakeMentionBackend(raw),
                ),
                SpacyMentionDetector(
                    spacy_artifact,
                    backend=FakeMentionBackend(raw),
                ),
            )
            outputs = [provider.detect(document, text, segments)[0] for provider in providers]

        self.assertEqual(
            [item.provenance.provider for item in outputs],
            ["gliner", "transformers", "spacy"],
        )
        for mention in outputs:
            self.assertEqual(mention.surface, text[mention.span.start : mention.span.end])
            self.assertTrue(mention.evidence.is_exact_for(document, text))
            self.assertTrue(mention.provenance.complete)
            self.assertIn("@", mention.provenance.model_version)

    def test_inexact_backend_span_is_a_hard_failure(self) -> None:
        text = "Ada founded Acme."
        document, segments = _document(text)
        backend = FakeMentionBackend(
            (
                MentionInference(
                    start=0,
                    end=3,
                    text="Eve",
                    entity_type="Person",
                    confidence=0.9,
                ),
            )
        )
        detector = ModelMentionDetector(
            ModelProviderConfig(
                extractor="fake",
                provider="fake",
                model_version="fake@abc",
                configuration_id="fake-v1",
            ),
            backend,
        )
        with self.assertRaisesRegex(ProviderOutputError, "inexact mention"):
            detector.detect(document, text, segments)



class GlinerRelExProviderTests(unittest.TestCase):
    def test_relation_claim_preserves_exact_arguments_evidence_and_provenance(self) -> None:
        text = "Ada founded Acme in 2020."
        document, segments = _document(text)
        mention_detector = ModelMentionDetector(
            ModelProviderConfig(
                extractor="mentions",
                provider="mentions",
                model_version="mentions@1",
                configuration_id="mentions-v1",
            ),
            FakeMentionBackend(
                (
                    MentionInference(
                        start=0,
                        end=3,
                        text="Ada",
                        entity_type="Person",
                        confidence=1.0,
                    ),
                    MentionInference(
                        start=12,
                        end=16,
                        text="Acme",
                        entity_type="Organization",
                        confidence=1.0,
                    ),
                )
            ),
        )
        mentions = mention_detector.detect(document, text, segments)
        relation = RelationInference(
            subject_span=ExactSpanOutput(start=0, end=3, text="Ada"),
            predicate="founded",
            object_span=ExactSpanOutput(start=12, end=16, text="Acme"),
            confidence=0.92,
        )
        with tempfile.TemporaryDirectory() as temp:
            artifact = _artifact(
                Path(temp),
                "gliner-relex",
                repo_id="knowledgator/gliner-relex-large-v1.0",
                backend="gliner",
                task="relation-extraction",
            )
            extractor = GlinerRelExClaimExtractor(
                artifact,
                entity_labels=("Person", "Organization"),
                relation_labels=("founded",),
                backend=FakeRelationBackend((relation,)),
            )
            claim = extractor.extract(document, text, segments, mentions)[0]

        self.assertEqual((claim.subject, claim.predicate, claim.object), ("Ada", "founded", "Acme"))
        self.assertEqual(claim.subject_mention_id, mentions[0].mention_id)
        self.assertEqual(claim.object_mention_id, mentions[1].mention_id)
        self.assertEqual(claim.evidence, (segments[0],))
        self.assertTrue(claim.has_complete_provenance(text))
        self.assertEqual(claim.provenance.provider, "gliner_relex")
        self.assertIn(
            "knowledgator/gliner-relex-large-v1.0@",
            claim.provenance.model_version,
        )

    def test_inexact_relation_argument_is_a_hard_failure(self) -> None:
        text = "Ada founded Acme."
        document, segments = _document(text)
        relation = RelationInference(
            subject_span=ExactSpanOutput(start=0, end=3, text="Eve"),
            predicate="founded",
            object_span=ExactSpanOutput(start=12, end=16, text="Acme"),
            confidence=0.9,
        )
        with tempfile.TemporaryDirectory() as temp:
            artifact = _artifact(
                Path(temp),
                "gliner-relex",
                repo_id="knowledgator/gliner-relex-large-v1.0",
                backend="gliner",
                task="relation-extraction",
            )
            extractor = GlinerRelExClaimExtractor(
                artifact,
                entity_labels=("Person", "Organization"),
                relation_labels=("founded",),
                backend=FakeRelationBackend((relation,)),
            )
            with self.assertRaisesRegex(ProviderOutputError, "inexact subject"):
                extractor.extract(document, text, segments, ())


class GlinerRelationExtractorTests(unittest.TestCase):
    def _found(self, text: str, subject: str, predicate: str, object_: str, confidence: float) -> RelationInference:
        spans = [ExactSpanOutput(start=text.index(name), end=text.index(name) + len(name), text=name) for name in (subject, object_)]
        return RelationInference(subject_span=spans[0], predicate=predicate, object_span=spans[1], confidence=confidence)

    def test_every_relation_becomes_a_candidate_with_the_text_it_was_read_from(self) -> None:
        text = "Confidentially Connie is a 1953 film. It was directed by Edward Buzzell, the husband of Ona Munson."
        backend = FakeRelationBackend((
            self._found(text, "Confidentially Connie", "director", "Edward Buzzell", 0.8),
            self._found(text, "Confidentially Connie", "director", "Edward Buzzell", 0.9),
            self._found(text, "Edward Buzzell", "spouse", "Ona Munson", 0.75),
        ))
        source = SourceRecord.from_text(text, source_name="memory://film")

        batch = GlinerRelationExtractor(backend=backend).extract(source)

        self.assertEqual(
            [(r.properties["source_name"], r.relation_type, r.properties["target_name"], r.confidence) for r in batch.relations],
            [("Confidentially Connie", "DIRECTOR", "Edward Buzzell", 0.9), ("Edward Buzzell", "SPOUSE", "Ona Munson", 0.75)],
        )
        self.assertEqual(batch.relations[1].evidence[0].text, "Edward Buzzell, the husband of Ona Munson")
        self.assertEqual({entity.name for entity in batch.entities}, {"Confidentially Connie", "Edward Buzzell", "Ona Munson"})

    def test_a_name_that_is_not_in_the_text_is_a_hard_failure(self) -> None:
        text = "Ada founded Acme."
        wrong = RelationInference(
            subject_span=ExactSpanOutput(start=0, end=3, text="Eve"), predicate="founded",
            object_span=ExactSpanOutput(start=12, end=16, text="Acme"), confidence=0.9)
        with self.assertRaisesRegex(ProviderOutputError, "inexact subject"):
            GlinerRelationExtractor(backend=FakeRelationBackend((wrong,))).extract(SourceRecord.from_text(text, source_name="m"))


class EnsembleTests(unittest.TestCase):
    def _mention_provider(
        self,
        provider: str,
        backend: FakeMentionBackend,
    ) -> ModelMentionDetector:
        return ModelMentionDetector(
            ModelProviderConfig(
                extractor=f"{provider}_extractor",
                provider=provider,
                model_version=f"{provider}@abc",
                configuration_id=f"{provider}-v1",
            ),
            backend,
        )

    def test_mention_ensemble_unions_exact_items_and_records_agreement(self) -> None:
        text = "Ada founded Acme."
        document, segments = _document(text)
        ada = MentionInference(
            start=0,
            end=3,
            text="Ada",
            entity_type="Person",
            confidence=0.9,
        )
        acme = MentionInference(
            start=12,
            end=16,
            text="Acme",
            entity_type="Organization",
            confidence=0.8,
        )
        ensemble = MentionEnsemble(
            (
                self._mention_provider("one", FakeMentionBackend((ada, acme))),
                self._mention_provider("two", FakeMentionBackend((ada,))),
                self._mention_provider("three", FakeMentionBackend((ada,))),
            )
        )

        mentions = ensemble.detect(document, text, segments)

        self.assertEqual([item.surface for item in mentions], ["Ada", "Acme"])
        by_surface = {
            mention.surface: agreement
            for mention, agreement in zip(
                mentions,
                ensemble.last_agreements,
                strict=True,
            )
        }
        self.assertEqual(by_surface["Ada"].ratio, 1.0)
        self.assertEqual(by_surface["Acme"].ratio, 1 / 3)
        self.assertEqual(
            next(item for item in mentions if item.surface == "Acme").provenance.confidence,
            0.8,
        )
        self.assertEqual(mentions[0].provenance.provider, "one+three+two")
        self.assertIn("agreement=3/3", mentions[0].provenance.configuration_id)

    def test_mention_ensemble_resolves_competing_types_before_coreference(self) -> None:
        text = "Ada founded Acme."
        document, segments = _document(text)
        generic = MentionInference(
            start=0,
            end=3,
            text="Ada",
            entity_type="Entity",
            confidence=0.99,
        )
        person = MentionInference(
            start=0,
            end=3,
            text="Ada",
            entity_type="Person",
            confidence=0.7,
        )
        ensemble = MentionEnsemble(
            (
                self._mention_provider(
                    "generic-provider",
                    FakeMentionBackend((generic,)),
                ),
                self._mention_provider(
                    "person-provider",
                    FakeMentionBackend((person,)),
                ),
            )
        )

        mentions = ensemble.detect(document, text, segments)
        clustered = ConservativeCoreferenceResolver().cluster(mentions)

        self.assertEqual(len(mentions), 1)
        self.assertEqual(mentions[0].entity_type, "Person")
        self.assertEqual(mentions[0].provenance.confidence, 0.7)
        self.assertIn(
            "type_policy=provider_vote>specific_over_generic>",
            mentions[0].provenance.configuration_id,
        )
        self.assertEqual(len(clustered), 1)
        self.assertEqual(len({mention.mention_id for mention in clustered}), 1)
        agreement = ensemble.last_agreements[0]
        self.assertEqual(agreement.selected_type, "Person")
        self.assertEqual(
            agreement.participating_providers,
            ("generic-provider", "person-provider"),
        )
        self.assertEqual(
            agreement.agreeing_providers,
            ("person-provider",),
        )
        self.assertEqual(
            agreement.provider_types,
            {
                "generic-provider": "Entity",
                "person-provider": "Person",
            },
        )
        self.assertEqual(
            agreement.provider_confidences,
            {
                "generic-provider": 0.99,
                "person-provider": 0.7,
            },
        )
        self.assertEqual(agreement.ratio, 0.5)

    def test_mention_ensemble_suppresses_only_unique_maximal_fragments(self) -> None:
        text = "Alan Turing met Ada at Bletchley Park."
        document, segments = _document(text)

        def inference(
            surface: str,
            entity_type: str,
            confidence: float,
        ) -> MentionInference:
            start = text.index(surface)
            return MentionInference(
                start=start,
                end=start + len(surface),
                text=surface,
                entity_type=entity_type,
                confidence=confidence,
            )

        calls: list[str] = []
        ensemble = MentionEnsemble(
            (
                self._mention_provider(
                    "one",
                    FakeMentionBackend(
                        (
                            inference("Alan Turing", "Person", 0.9),
                            inference("Ada", "Person", 0.9),
                            inference("Bletchley Park", "Place", 0.9),
                        ),
                        calls=calls,
                        name="one",
                    ),
                ),
                self._mention_provider(
                    "two",
                    FakeMentionBackend(
                        (
                            inference("Turing", "Person", 0.8),
                            inference("Ada", "Person", 0.8),
                            inference("Park", "Place", 0.8),
                        ),
                        calls=calls,
                        name="two",
                    ),
                ),
                self._mention_provider(
                    "three",
                    FakeMentionBackend(
                        (
                            inference("Alan Turing", "Person", 0.7),
                            inference("Bletchley Park", "Place", 0.7),
                        ),
                        calls=calls,
                        name="three",
                    ),
                ),
            )
        )

        mentions = ensemble.detect(document, text, segments)

        self.assertEqual(calls, ["one", "two", "three"])
        self.assertEqual(
            [mention.surface for mention in mentions],
            ["Alan Turing", "Ada", "Bletchley Park"],
        )
        self.assertEqual(len(ensemble.last_agreements), 5)
        agreement_keys = {
            agreement.item_key for agreement in ensemble.last_agreements
        }
        suppressions = {
            (item.fragment_surface, item.containing_surface)
            for item in ensemble.last_suppressions
        }
        self.assertEqual(
            suppressions,
            {
                ("Turing", "Alan Turing"),
                ("Park", "Bletchley Park"),
            },
        )
        for suppression in ensemble.last_suppressions:
            self.assertIn(suppression.fragment_item_key, agreement_keys)
            self.assertIn(suppression.containing_item_key, agreement_keys)

    def test_a_long_span_from_fewer_detectors_does_not_hide_the_entities_inside_it(self) -> None:
        # spaCy tags this whole sentence as one ORG; two detectors agree on the two entities in it
        text = "INCIDENT-1042 affected Recommendation API."
        document, segments = _document(text)

        def inference(surface: str, entity_type: str, confidence: float) -> MentionInference:
            start = text.index(surface)
            return MentionInference(start=start, end=start + len(surface), text=surface, entity_type=entity_type, confidence=confidence)

        sentence = inference("INCIDENT-1042 affected Recommendation API", "Organization", 0.9)
        ensemble = MentionEnsemble(
            (
                self._mention_provider(
                    "rules",
                    FakeMentionBackend((inference("INCIDENT-1042", "Identifier", 1.0), inference("Recommendation API", "Artifact", 1.0))),
                ),
                self._mention_provider(
                    "gliner",
                    FakeMentionBackend((inference("INCIDENT-1042", "Incident", 0.8), inference("Recommendation API", "System", 0.8))),
                ),
                self._mention_provider("spacy", FakeMentionBackend((sentence,))),
            )
        )

        mentions = ensemble.detect(document, text, segments)

        self.assertEqual([mention.surface for mention in mentions], ["INCIDENT-1042", "Recommendation API"])
        self.assertEqual(ensemble.last_outvoted_spans, ((0, 41, "INCIDENT-1042 affected Recommendation API"),))
        self.assertEqual(ensemble.last_suppressions, ())

    def test_mention_ensemble_keeps_ambiguous_overlapping_alternatives(self) -> None:
        text = "New York City"
        document, segments = _document(text)
        new_york = MentionInference(
            start=0,
            end=8,
            text="New York",
            entity_type="Place",
            confidence=0.9,
        )
        york = MentionInference(
            start=4,
            end=8,
            text="York",
            entity_type="Place",
            confidence=0.8,
        )
        york_city = MentionInference(
            start=4,
            end=13,
            text="York City",
            entity_type="Place",
            confidence=0.9,
        )
        ensemble = MentionEnsemble(
            (
                self._mention_provider(
                    "one",
                    FakeMentionBackend((new_york, york)),
                ),
                self._mention_provider(
                    "two",
                    FakeMentionBackend((york_city,)),
                ),
            )
        )

        mentions = ensemble.detect(document, text, segments)

        self.assertEqual(
            [mention.surface for mention in mentions],
            ["New York", "York", "York City"],
        )
        self.assertEqual(ensemble.last_suppressions, ())

    def test_mention_ensemble_uses_source_suffix_for_exact_span_type_ties(
        self,
    ) -> None:
        cases = (
            ("Bletchley Park", "Location", "Place"),
            ("Acme Corp", "Person", "Organization"),
            ("Recommendation API", "System", "Artifact"),
            ("Analytical Engine", "Organization", "Artifact"),
            ("Bombe", "Organization", "Artifact"),
            ("Machine", "Organization", "Artifact"),
        )
        for surface, high_confidence_type, expected_type in cases:
            with self.subTest(surface=surface):
                document, segments = _document(surface)
                high_confidence = MentionInference(
                    start=0,
                    end=len(surface),
                    text=surface,
                    entity_type=high_confidence_type,
                    confidence=0.99,
                )
                suffix_supported = MentionInference(
                    start=0,
                    end=len(surface),
                    text=surface,
                    entity_type=expected_type,
                    confidence=0.1,
                )
                ensemble = MentionEnsemble(
                    (
                        self._mention_provider(
                            "high-confidence",
                            FakeMentionBackend((high_confidence,)),
                        ),
                        self._mention_provider(
                            "suffix-supported",
                            FakeMentionBackend((suffix_supported,)),
                        ),
                    )
                )

                mentions = ensemble.detect(document, surface, segments)

                self.assertEqual(len(mentions), 1)
                self.assertEqual(mentions[0].entity_type, expected_type)
                self.assertEqual(mentions[0].provenance.confidence, 0.1)
                self.assertIn(
                    "source_suffix>reject_unresolved_tie",
                    mentions[0].provenance.configuration_id,
                )
                agreement = ensemble.last_agreements[0]
                self.assertEqual(agreement.selected_type, expected_type)
                self.assertEqual(
                    agreement.agreeing_providers,
                    ("suffix-supported",),
                )
                self.assertEqual(
                    agreement.provider_confidences,
                    {
                        "high-confidence": 0.99,
                        "suffix-supported": 0.1,
                    },
                )

    def test_mention_ensemble_uses_observed_identifier_lexical_form_for_tie(
        self,
    ) -> None:
        text = "INCIDENT-1042"
        document, segments = _document(text)
        votes = (
            ("identifier-provider", "Identifier", 0.1),
            ("incident-provider", "Incident", 0.99),
            ("organization-provider", "Organization", 0.8),
        )
        ensemble = MentionEnsemble(
            tuple(
                self._mention_provider(
                    provider,
                    FakeMentionBackend(
                        (
                            MentionInference(
                                start=0,
                                end=len(text),
                                text=text,
                                entity_type=entity_type,
                                confidence=confidence,
                            ),
                        )
                    ),
                )
                for provider, entity_type, confidence in votes
            )
        )

        mentions = ensemble.detect(document, text, segments)

        self.assertEqual(len(mentions), 1)
        self.assertEqual(mentions[0].entity_type, "Identifier")
        self.assertEqual(mentions[0].provenance.confidence, 0.1)
        self.assertIn(
            "source_lexical_form>source_suffix",
            mentions[0].provenance.configuration_id,
        )
        agreement = ensemble.last_agreements[0]
        self.assertEqual(
            agreement.agreeing_providers,
            ("identifier-provider",),
        )
        self.assertEqual(
            agreement.participating_providers,
            (
                "identifier-provider",
                "incident-provider",
                "organization-provider",
            ),
        )
        self.assertEqual(
            agreement.provider_types,
            {
                "identifier-provider": "Identifier",
                "incident-provider": "Incident",
                "organization-provider": "Organization",
            },
        )

    def test_mention_ensemble_uses_other_observed_exact_lexical_forms(
        self,
    ) -> None:
        cases = (
            ("2026-07-09", "Date", "Location"),
            ("ops@example.com", "EmailAddress", "Organization"),
            ("v2.4.1", "Version", "Location"),
        )
        for surface, expected_type, conflicting_type in cases:
            with self.subTest(surface=surface):
                document, segments = _document(surface)
                ensemble = MentionEnsemble(
                    (
                        self._mention_provider(
                            "lexical-form-provider",
                            FakeMentionBackend(
                                (
                                    MentionInference(
                                        start=0,
                                        end=len(surface),
                                        text=surface,
                                        entity_type=expected_type,
                                        confidence=0.1,
                                    ),
                                )
                            ),
                        ),
                        self._mention_provider(
                            "conflicting-provider",
                            FakeMentionBackend(
                                (
                                    MentionInference(
                                        start=0,
                                        end=len(surface),
                                        text=surface,
                                        entity_type=conflicting_type,
                                        confidence=0.99,
                                    ),
                                )
                            ),
                        ),
                    )
                )

                mentions = ensemble.detect(document, surface, segments)

                self.assertEqual(len(mentions), 1)
                self.assertEqual(mentions[0].entity_type, expected_type)
                self.assertEqual(
                    ensemble.last_agreements[0].agreeing_providers,
                    ("lexical-form-provider",),
                )

    def test_identifier_form_cannot_invent_an_unobserved_tied_type(self) -> None:
        text = "INCIDENT-1042"
        document, segments = _document(text)
        ensemble = MentionEnsemble(
            tuple(
                self._mention_provider(
                    provider,
                    FakeMentionBackend(
                        (
                            MentionInference(
                                start=0,
                                end=len(text),
                                text=text,
                                entity_type=entity_type,
                                confidence=confidence,
                            ),
                        )
                    ),
                )
                for provider, entity_type, confidence in (
                    ("incident-provider", "Incident", 0.99),
                    ("organization-provider", "Organization", 0.1),
                )
            )
        )

        with self.assertRaisesRegex(
            ProviderOutputError,
            "unresolved exact-span type vote tie",
        ):
            ensemble.detect(document, text, segments)

    def test_mention_ensemble_rejects_unresolved_exact_span_type_tie(self) -> None:
        text = "Ada"
        document, segments = _document(text)
        calls: list[str] = []
        organization = MentionInference(
            start=0,
            end=3,
            text="Ada",
            entity_type="Organization",
            confidence=0.99,
        )
        person = MentionInference(
            start=0,
            end=3,
            text="Ada",
            entity_type="Person",
            confidence=0.1,
        )
        ensemble = MentionEnsemble(
            (
                self._mention_provider(
                    "high-confidence",
                    FakeMentionBackend(
                        (organization,),
                        calls=calls,
                        name="high-confidence",
                    ),
                ),
                self._mention_provider(
                    "low-confidence",
                    FakeMentionBackend(
                        (person,),
                        calls=calls,
                        name="low-confidence",
                    ),
                ),
            )
        )

        with self.assertRaisesRegex(
            ProviderOutputError,
            "unresolved exact-span type vote tie",
        ):
            ensemble.detect(document, text, segments)

        self.assertEqual(calls, ["high-confidence", "low-confidence"])

    def test_all_mention_providers_run_even_when_one_fails(self) -> None:
        text = "Ada founded Acme."
        document, segments = _document(text)
        calls: list[str] = []
        providers = tuple(
            self._mention_provider(
                name,
                FakeMentionBackend(
                    error=RuntimeError("boom") if name == "two" else None,
                    calls=calls,
                    name=name,
                ),
            )
            for name in ("one", "two", "three")
        )
        ensemble = MentionEnsemble(providers)
        with self.assertRaises(MandatoryProviderError) as raised:
            ensemble.detect(document, text, segments)
        self.assertEqual(calls, ["one", "two", "three"])
        self.assertEqual(set(raised.exception.failures), {"two"})


class ClaimEnsembleTests(unittest.TestCase):
    def test_claim_ensemble_unions_identical_claims_and_records_agreement(self) -> None:
        text = "Ada founded Acme in 2020."
        document, segments = _document(text)
        ensemble = ClaimEnsemble(tuple(StubClaimProvider(name) for name in ("one", "two", "three")))

        claims = ensemble.extract(document, text, segments, ())

        self.assertEqual(len(claims), 1)
        self.assertEqual(ensemble.last_agreements[0].ratio, 1.0)
        self.assertEqual(claims[0].provenance.provider, "one+three+two")
        self.assertIn("agreement=3/3", claims[0].provenance.configuration_id)

    def test_all_claim_providers_run_even_when_one_fails(self) -> None:
        text = "Ada founded Acme in 2020."
        document, segments = _document(text)
        calls: list[str] = []
        ensemble = ClaimEnsemble(
            tuple(
                StubClaimProvider(name, error=RuntimeError("boom") if name == "two" else None, calls=calls)
                for name in ("one", "two", "three")
            )
        )
        with self.assertRaises(MandatoryProviderError) as raised:
            ensemble.extract(document, text, segments, ())
        self.assertEqual(calls, ["one", "two", "three"])
        self.assertEqual(set(raised.exception.failures), {"two"})
        self.assertTrue(ensemble.last_provider_diagnostics[1]["failed"])


class _Answer:
    def __init__(self, value: str | None) -> None:
        self.value = value
        self.prompt = "relation_statement@test"


class _ScriptedLLM:
    """Answers relation_statement with the first offered statement that names ``wanted``."""

    provider = "stub"
    model = "scripted"

    def __init__(self, wanted: str | None) -> None:
        self.wanted = wanted
        self.questions: list[list[str]] = []

    def ask(self, task: str, **variables):
        assert task == "relation_statement"
        offered = list(variables["statements"])
        self.questions.append(offered)
        if self.wanted is None:
            return _Answer(None)
        return _Answer(next((s for s in offered if s == self.wanted), None))


class LLMClaimExtractorTests(unittest.TestCase):
    def _mentions(self, text: str):
        document, segments = _document(text)
        backend = FakeMentionBackend(
            (
                MentionInference(start=0, end=3, text="Ada", entity_type="Person", confidence=0.9),
                MentionInference(start=12, end=16, text="Acme", entity_type="Organization", confidence=0.9),
                MentionInference(start=20, end=24, text="2020", entity_type="Date", confidence=0.9),
            )
        )
        detector = ModelMentionDetector(
            ModelProviderConfig(extractor="t", provider="t", model_version="t@1", configuration_id="t-v1"), backend
        )
        return document, segments, detector.detect(document, text, segments)

    def test_the_chosen_statement_becomes_a_grounded_claim_with_its_direction(self) -> None:
        text = "Ada founded Acme in 2020."
        document, segments, mentions = self._mentions(text)
        llm = _ScriptedLLM("Ada founded Acme")
        extractor = LLMClaimExtractor(llm, {"founded": "founded", "works at": "works_at"})  # type: ignore[arg-type]

        claims = extractor.extract(document, text, segments, mentions)

        self.assertEqual([(c.subject, c.predicate, c.object) for c in claims], [("Ada", "founded", "Acme")])
        self.assertTrue(claims[0].has_complete_provenance(text))
        self.assertEqual(claims[0].provenance.model_version, "stub:scripted")
        # Dates are not relation arguments, so exactly one pair was asked, both directions offered.
        self.assertEqual(len(llm.questions), 1)
        self.assertIn("Acme founded Ada", llm.questions[0])

    def test_a_none_answer_adds_no_claim_and_is_counted(self) -> None:
        text = "Ada founded Acme in 2020."
        document, segments, mentions = self._mentions(text)
        extractor = LLMClaimExtractor(_ScriptedLLM(None), {"founded": "founded"})  # type: ignore[arg-type]

        self.assertEqual(extractor.extract(document, text, segments, mentions), ())
        self.assertEqual((extractor.last_stats.asked, extractor.last_stats.none), (1, 1))


if __name__ == "__main__":
    unittest.main()
