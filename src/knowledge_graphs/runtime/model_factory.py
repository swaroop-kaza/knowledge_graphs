"""Build the model-backed extraction providers from model ids and one LLM.

``build_model_providers(ModelSettings(), llm=LLM("ollama", "qwen3:1.7b"))``
loads each named model from the local Hugging Face cache (nothing downloads;
a missing model fails with its download command) and wires:

- mentions: rules + GLiNER + a Transformers NER model + spaCy, unioned by vote;
- claims: patterns + GLiNER RelEx + the LLM's ``relation_statement`` answers;
- identity: exact clusters + embedding similarity + a cross-encoder;
- linking to Wikidata/DBpedia/OpenRefine, only when ``external_linking`` is on.

Set any optional model to ``None`` to leave that provider out.
"""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict

from knowledge_graphs.capabilities.construction_pipeline.unstructured_pipeline import (
    ClaimExtractor,
    MentionDetector,
    PatternClaimExtractor,
    RuleMentionDetector,
)
from knowledge_graphs.capabilities.entity_extraction.mentions import (
    GlinerMentionDetector,
    MentionEnsemble,
    SpacyMentionDetector,
    TransformersMentionDetector,
)
from knowledge_graphs.capabilities.entity_linking.linking import (
    DBpediaLinker,
    JsonTransport,
    OpenRefineReconciler,
    OpenRefineReconcilerConfig,
    WikidataLinker,
)
from knowledge_graphs.capabilities.entity_resolution.ensemble import (
    Resolver,
    ScopedResolutionEnsemble,
)
from knowledge_graphs.capabilities.entity_resolution.identity import (
    CanonicalIdentityEnsemble,
    CrossEncoderIdentityProvider,
    EmbeddingIdentityProvider,
    ExactClusterIdentityProvider,
)
from knowledge_graphs.capabilities.entity_resolution.neural_matching import (
    CrossEncoderModelProtocol,
    EmbeddingModelProtocol,
)
from knowledge_graphs.capabilities.llm_kg_construction.claims import (
    ClaimEnsemble,
    LLMClaimExtractor,
)
from knowledge_graphs.capabilities.relation_extraction.model_relations import (
    GlinerRelExClaimExtractor,
)
from knowledge_graphs.llm import LLM
from knowledge_graphs.runtime.model_contracts import (
    LocalModel,
    MentionInferenceBackend,
    RelationInferenceBackend,
)

DEFAULT_ENTITY_LABELS = (
    "Person",
    "Organization",
    "Location",
    "Event",
    "Product",
    "Date",
    "Concept",
)
DEFAULT_RELATION_LABELS = (
    "associated with",
    "part of",
    "has part",
    "located in",
    "worked at",
    "founded",
    "founded by",
    "created",
    "created by",
    "owns",
    "owned by",
    "member of",
    "reports to",
    "acquired",
    "supplies",
    "uses",
    "produces",
    "causes",
    "depends on",
    "precedes",
    "succeeds",
    "supports",
    "opposes",
    "intends",
    "requests",
    "requires",
    "has property",
)
_OPENREFINE_GOVERNED_TYPE_MAP = {
    # Reviewed Wikidata class binding: Q5 is "human".
    "Person": "Q5",
}


class ModelSettings(BaseModel):
    """Which local models the model-backed runtime uses (Hugging Face repository ids)."""

    model_config = ConfigDict(extra="forbid")

    gliner: str = "gliner-community/gliner_small-v2.5"
    gliner_relex: str | None = "knowledgator/gliner-relex-large-v1.0"
    transformer_ner: str | None = "dslim/bert-base-NER"
    spacy: str | None = "spacy/en_core_web_sm"
    embedding: str = "sentence-transformers/all-MiniLM-L6-v2"
    cross_encoder: str | None = "cross-encoder/stsb-roberta-base"
    external_linking: bool = False
    device: str | None = None


@dataclass(frozen=True)
class ModelBackendOverrides:
    """Injectable model clients, for unit tests that must not load real models."""

    gliner: MentionInferenceBackend | None = None
    gliner_relex: RelationInferenceBackend | None = None
    transformers_ner: MentionInferenceBackend | None = None
    spacy: MentionInferenceBackend | None = None
    embedding: EmbeddingModelProtocol | None = None
    cross_encoder: CrossEncoderModelProtocol | None = None
    external_link_transport: JsonTransport | None = None


@dataclass(frozen=True)
class ProviderBundle:
    """Every extraction and resolution component of one model-backed run."""

    mention_detector: MentionEnsemble
    claim_extractor: ClaimEnsemble
    identity_resolver: CanonicalIdentityEnsemble
    resolution_ensemble: ScopedResolutionEnsemble
    provider_names: tuple[str, ...]
    participation_ids: tuple[str, ...]
    model_versions: tuple[str, ...]


def build_model_providers(
    settings: ModelSettings | None = None,
    *,
    llm: LLM | None,
    governed_schema: object,
    entity_labels: tuple[str, ...] = DEFAULT_ENTITY_LABELS,
    relation_labels: tuple[str, ...] = DEFAULT_RELATION_LABELS,
    overrides: ModelBackendOverrides | None = None,
) -> ProviderBundle:
    """Load the configured models and wire the mention, claim and identity ensembles."""

    settings = settings or ModelSettings()
    clients = overrides or ModelBackendOverrides()
    schema_id = str(getattr(governed_schema, "schema_id", "governed-unstructured-core"))
    governed_types = tuple(getattr(governed_schema, "entity_types", entity_labels))

    def local(repo_id: str, backend: str) -> LocalModel:
        return LocalModel.resolve(repo_id, backend=backend, device=settings.device)

    loaded: list[LocalModel] = []
    mentions: list[MentionDetector] = [RuleMentionDetector()]
    names = ["rules"]
    gliner = local(settings.gliner, "gliner")
    loaded.append(gliner)
    mentions.append(GlinerMentionDetector(gliner, labels=entity_labels, backend=clients.gliner))
    names.append("gliner")
    if settings.transformer_ner:
        ner = local(settings.transformer_ner, "transformers")
        loaded.append(ner)
        mentions.append(TransformersMentionDetector(ner, backend=clients.transformers_ner))
        names.append("transformers_ner")
    if settings.spacy:
        spacy_model = local(settings.spacy, "spacy")
        loaded.append(spacy_model)
        mentions.append(SpacyMentionDetector(spacy_model, backend=clients.spacy))
        names.append("spacy")

    claims: list[ClaimExtractor] = [PatternClaimExtractor()]
    names.append("pattern_claims")
    if settings.gliner_relex:
        relex = local(settings.gliner_relex, "gliner")
        loaded.append(relex)
        claims.append(
            GlinerRelExClaimExtractor(
                relex, entity_labels=entity_labels, relation_labels=relation_labels, backend=clients.gliner_relex
            )
        )
        names.append("gliner_relex")
    if llm is not None:
        claims.append(LLMClaimExtractor.for_schema(llm, governed_schema))
        names.append(f"llm:{llm.provider}:{llm.model}")

    embedding = local(settings.embedding, "sentence-transformers")
    loaded.append(embedding)
    embedding_identity = EmbeddingIdentityProvider(embedding, model=clients.embedding)
    identity_providers: list[object] = [ExactClusterIdentityProvider(), embedding_identity]
    post_resolvers: list[Resolver] = [embedding_identity.resolver]
    if settings.cross_encoder:
        cross = local(settings.cross_encoder, "sentence-transformers")
        loaded.append(cross)
        cross_identity = CrossEncoderIdentityProvider(cross, model=clients.cross_encoder)
        identity_providers.append(cross_identity)
        post_resolvers.append(cross_identity.resolver)
    if settings.external_linking:
        type_map = {k: v for k, v in _OPENREFINE_GOVERNED_TYPE_MAP.items() if k in governed_types}
        post_resolvers += [
            WikidataLinker(transport=clients.external_link_transport),
            DBpediaLinker(transport=clients.external_link_transport),
            OpenRefineReconciler(
                OpenRefineReconcilerConfig(merge_on_match=False, type_map=type_map),
                transport=clients.external_link_transport,
            ),
        ]

    mention_ensemble = MentionEnsemble(tuple(mentions))
    claim_ensemble = ClaimEnsemble(tuple(claims))
    identity = CanonicalIdentityEnsemble(tuple(identity_providers), schema_id=schema_id)  # type: ignore[arg-type]
    resolution = ScopedResolutionEnsemble(
        tuple(post_resolvers), governed_entity_types=governed_types, schema_id=schema_id
    )
    return ProviderBundle(
        mention_detector=mention_ensemble,
        claim_extractor=claim_ensemble,
        identity_resolver=identity,
        resolution_ensemble=resolution,
        provider_names=tuple(names),
        participation_ids=(
            *mention_ensemble.provider_ids,
            *claim_ensemble.provider_ids,
            *identity.provider_ids,
            *resolution.provider_ids,
        ),
        model_versions=tuple(model.model_version for model in loaded),
    )


__all__ = [
    "DEFAULT_ENTITY_LABELS",
    "DEFAULT_RELATION_LABELS",
    "ModelBackendOverrides",
    "ModelSettings",
    "ProviderBundle",
    "build_model_providers",
]
