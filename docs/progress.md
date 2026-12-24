<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · **[🗺️ Plan](../catalog/generated/plan.md)** · [📖 Guide](README.md)

<!-- /nav -->

# 🚀 Progress: what is built, measured and next

Where every implementation and every piece of the plan stands. The atlas shows this same page, and its Plan page the short form.

- **Computed:** what is built comes from the registry, and what is measured from the [test runs](../reports/benchmarks/README.md). Nobody has to keep it up to date.
- **Written by hand:** the pieces of work, in [`catalog/progress.yaml`](../catalog/progress.yaml). One counts as done only with a date and a link to what shows it.
- **Generated:** `make docs` writes this page, and CI fails when it is out of date. Do not edit it.

- [At a glance](#-at-a-glance)
- [Now and next](#-now-and-next)
- [The implementations](#️-the-implementations)
- [The questions](#-the-questions)
- [The plan, piece by piece](#️-the-plan-piece-by-piece)

## 👀 At a glance

| What | Progress | So far |
|---|---|---|
| Pieces of the plan | 🟩🟩🟩🟩🟩🟩⬜⬜⬜⬜ | 55 of 88 done |
| Capabilities | 🟦🟦🟦🟦🟦🟦⬜⬜⬜⬜ | 32 of 52 have at least one implementation |
| Techniques | 🟩🟦🟦⬜⬜⬜⬜⬜⬜⬜ | 68 of 196 built, 17 of them measured |
| Implementations | 🟩🟩🟦🟦🟦🟦🟦🟦🟦🟦 | 116 built ([the list](techniques.md)), 25 of them measured |
| Questions | 🟩🟩🟩🟩🟩🟩⬜⬜⬜⬜ | 6 of 10 have a first answer |

🟩 measured, or done · 🟦 built, not measured yet · ⬜ not there yet

## 🔦 Now and next

| State | Piece of work | Phase | What is left |
|---|---|---:|---|
| 🔜&nbsp;next | [Measure how few tokens of context are enough (T1)](benchmarks.md#t1-token-optimisation-context-graphs) | 3 | uses the questions of Q1 |
| 🔜&nbsp;next | [The library notices wrong vectors from a full graphics chip](improvement-plan.md#what-comes-next) | 3 | the benchmarks do already |

## 🛠️ The implementations

- **Built:** the library has at least one implementation of the technique.
- **Measured:** one of them took part in a test run. That says there is a number, not that it is a good one: the [findings](../catalog/generated/findings.md) have the numbers.
- **Not every technique will be built:** the taxonomy lists what the research describes, and `make next` what is worth building first.

### By layer

| Layer | Progress | Techniques | Built | Measured | Capabilities started |
|---|---|---:|---:|---:|---:|
| 📐 Model & represent | 🟦🟦🟦🟦⬜⬜⬜⬜⬜⬜ | 14 | 5 | 0 | 2 of 2 |
| 🏗️ Construct | 🟩🟩🟦🟦🟦⬜⬜⬜⬜⬜ | 42 | 22 | 7 | 9 of 11 |
| 🔗 Integrate & curate | 🟩🟦🟦🟦⬜⬜⬜⬜⬜⬜ | 25 | 9 | 3 | 5 of 7 |
| 🗄️ Store & query | 🟩🟩🟦🟦🟦⬜⬜⬜⬜⬜ | 16 | 8 | 4 | 3 of 4 |
| 🧠 Reason & learn | 🟦⬜⬜⬜⬜⬜⬜⬜⬜⬜ | 34 | 3 | 0 | 2 of 9 |
| ✨ Retrieve & generate | 🟩🟦🟦🟦⬜⬜⬜⬜⬜⬜ | 28 | 10 | 3 | 5 of 8 |
| 🧰 Apply | ⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜ | 14 | 0 | 0 | 0 of 5 |
| 📊 Evaluate | 🟦🟦🟦🟦⬜⬜⬜⬜⬜⬜ | 13 | 5 | 0 | 3 of 3 |
| 🏛️ Operate & govern | 🟦🟦🟦🟦🟦🟦⬜⬜⬜⬜ | 10 | 6 | 0 | 3 of 3 |
| **All layers** | 🟩🟦🟦⬜⬜⬜⬜⬜⬜⬜ | 196 | 68 | 17 | 32 of 52 |

### By capability

One square is one technique. A capability's name opens its folder; in the atlas, its page.

| Capability | Techniques | Built | Measured | Implementations | Measured in |
|---|---|---:|---:|---:|---|
| **📐 Model & represent** | | | | | |
| [Graph data models](../src/knowledge_graphs/capabilities/graph_data_model/) | 🟦🟦⬜⬜⬜⬜⬜⬜ | 2 of 8 | 0 | 2 | not yet |
| [Ontologies & schemas](../src/knowledge_graphs/capabilities/ontology_schema/) | 🟦🟦🟦⬜⬜⬜ | 3 of 6 | 0 | 3 | not yet |
| **🏗️ Construct** | | | | | |
| [End-to-end construction pipelines](../src/knowledge_graphs/capabilities/construction_pipeline/) | 🟦⬜ | 1 of 2 | 0 | 1 | not yet |
| [Structured & semi-structured mapping](../src/knowledge_graphs/capabilities/structured_mapping/) | 🟩🟩🟩🟩🟩⬜ | 5 of 6 | 5 | 12 | [c1_records](../reports/benchmarks/c1_records/2026-12-23_test_2/report.md) |
| [Virtual knowledge graphs (OBDA)](../src/knowledge_graphs/capabilities/virtual_kg/) | 🟦⬜ | 1 of 2 | 0 | 1 | not yet |
| [Entity extraction & typing](../src/knowledge_graphs/capabilities/entity_extraction/) | 🟩🟩🟦⬜⬜ | 3 of 5 | 2 | 5 | [c2_entities](../reports/benchmarks/c2_entities/2026-12-17_test/report.md) |
| [Relation & triple extraction](../src/knowledge_graphs/capabilities/relation_extraction/) | 🟦🟦🟦🟦🟦⬜⬜ | 5 of 7 | 0 | 6 | not yet |
| [LLM-based KG construction](../src/knowledge_graphs/capabilities/llm_kg_construction/) | 🟦⬜⬜⬜⬜ | 1 of 5 | 0 | 1 | not yet |
| [Ontology learning & LLM-assisted ontology engineering](../src/knowledge_graphs/capabilities/ontology_learning/) | 🟦🟦⬜ | 2 of 3 | 0 | 2 | not yet |
| [Document & multimodal ingestion](../src/knowledge_graphs/capabilities/document_ingestion/) | 🟦🟦🟦⬜ | 3 of 4 | 0 | 19 | not yet |
| [Incremental & streaming construction](../src/knowledge_graphs/capabilities/incremental_construction/) | 🟦⬜ | 1 of 2 | 0 | 1 | not yet |
| **🔗 Integrate & curate** | | | | | |
| [Entity resolution & deduplication](../src/knowledge_graphs/capabilities/entity_resolution/) | 🟩🟩🟩⬜⬜⬜ | 3 of 6 | 3 | 7 | [e1_matching](../reports/benchmarks/e1_matching/2026-12-23_test_4/report.md) |
| [Entity linking](../src/knowledge_graphs/capabilities/entity_linking/) | 🟦⬜⬜ | 1 of 3 | 0 | 3 | not yet |
| [Ontology & schema matching](../src/knowledge_graphs/capabilities/ontology_matching/) | 🟦⬜ | 1 of 2 | 0 | 1 | not yet |
| [Validation & constraints](../src/knowledge_graphs/capabilities/validation_constraints/) | 🟦🟦⬜⬜ | 2 of 4 | 0 | 4 | not yet |
| [Provenance, evidence & versioning](../src/knowledge_graphs/capabilities/provenance_versioning/) | 🟦🟦⬜ | 2 of 3 | 0 | 2 | not yet |
| **🗄️ Store & query** | | | | | |
| [Graph databases & triple stores](../src/knowledge_graphs/capabilities/graph_storage/) | 🟩🟩🟦⬜⬜ | 3 of 5 | 2 | 6 | [s1_stores](../reports/benchmarks/s1_stores/2026-12-23_test_2/report.md) |
| [Graph query languages](../src/knowledge_graphs/capabilities/graph_query/) | 🟩🟩⬜⬜⬜ | 2 of 5 | 2 | 3 | [s1_stores](../reports/benchmarks/s1_stores/2026-12-23_test_2/report.md) |
| [Graph algorithms & analytics](../src/knowledge_graphs/capabilities/graph_analytics/) | 🟦🟦🟦⬜ | 3 of 4 | 0 | 6 | not yet |
| **🧠 Reason & learn** | | | | | |
| [Knowledge graph embeddings](../src/knowledge_graphs/capabilities/kg_embedding/) | 🟦⬜⬜⬜⬜⬜⬜ | 1 of 7 | 0 | 1 | not yet |
| [Link prediction & KG completion](../src/knowledge_graphs/capabilities/link_prediction/) | 🟦🟦⬜⬜⬜⬜⬜ | 2 of 7 | 0 | 2 | not yet |
| **✨ Retrieve & generate** | | | | | |
| [GraphRAG](../src/knowledge_graphs/capabilities/graphrag/) | 🟩🟩🟩🟦⬜⬜⬜ | 4 of 7 | 3 | 6 | [q1_graph_answers](../reports/benchmarks/q1_graph_answers/2026-12-24_test_2/report.md) |
| [KG question answering & text-to-query](../src/knowledge_graphs/capabilities/kgqa/) | 🟦🟦⬜⬜⬜ | 2 of 5 | 0 | 2 | not yet |
| [Hallucination detection & fact verification](../src/knowledge_graphs/capabilities/fact_verification/) | 🟦🟦 | 2 of 2 | 0 | 2 | not yet |
| [Agent memory & context graphs](../src/knowledge_graphs/capabilities/agent_memory/) | 🟦⬜⬜⬜ | 1 of 4 | 0 | 1 | not yet |
| [Graph tools for agents (MCP & frameworks)](../src/knowledge_graphs/capabilities/agent_tool_interface/) | 🟦⬜ | 1 of 2 | 0 | 2 | not yet |
| **📊 Evaluate** | | | | | |
| [Open & reference knowledge graphs](../src/knowledge_graphs/capabilities/open_knowledge_graphs/) | 🟦⬜⬜⬜⬜ | 1 of 5 | 0 | 1 | not yet |
| [Benchmarks & datasets](../src/knowledge_graphs/capabilities/benchmark_datasets/) | 🟦⬜⬜⬜ | 1 of 4 | 0 | 1 | not yet |
| [Evaluation metrics & methodology](../src/knowledge_graphs/capabilities/evaluation_metrics/) | 🟦🟦🟦⬜ | 3 of 4 | 0 | 6 | not yet |
| **🏛️ Operate & govern** | | | | | |
| [Semantic layer, enterprise KG & governance](../src/knowledge_graphs/capabilities/semantic_layer_governance/) | 🟦🟦🟦⬜ | 3 of 4 | 0 | 4 | not yet |
| [Privacy, security & federated KGs](../src/knowledge_graphs/capabilities/privacy_federation/) | 🟦🟦⬜ | 2 of 3 | 0 | 2 | not yet |
| [Human-in-the-loop curation](../src/knowledge_graphs/capabilities/human_review/) | 🟦⬜⬜ | 1 of 3 | 0 | 1 | not yet |

### Not started

| Layer | Capabilities without an implementation |
|---|---|
| 🏗️ Construct | Events, causality & temporal facts from text, Code knowledge graphs |
| 🔗 Integrate & curate | Entity alignment across KGs, Quality assessment & refinement |
| 🗄️ Store & query | Visualisation & exploration |
| 🧠 Reason & learn | Symbolic reasoning & rules, Rule mining & learning, Graph neural networks on KGs, Temporal KG reasoning, Multi-hop & complex logical query answering, Neuro-symbolic integration, KG & graph foundation models |
| ✨ Retrieve & generate | LLM reasoning on graphs, Knowledge-enhanced & knowledge-edited LLMs, Graph-to-text generation |
| 🧰 Apply | KG-based recommendation, Explainable AI with KGs, Anomaly, fraud & risk detection, Semantic & entity-centric search, KG-enhanced prediction & NLP |

## ❓ The questions

The ten questions of the [benchmark plan](benchmarks.md). A first answer covers one part of its question.

| ID | Question | State | Latest test run | Test runs | Waits for |
|---|---|---|---|---:|---|
| [C1](benchmarks.md#c1-structured-and-semi-structured-data-to-graph) | Structured and semi-structured data to graph | ✅&nbsp;first&nbsp;answer | [c1_records v2, 2026-12-23](../reports/benchmarks/c1_records/2026-12-23_test_2/conclusion.md) | 2 |  |
| [C2](benchmarks.md#c2-text-to-graph) | Text to graph | ✅&nbsp;first&nbsp;answer | [c2_entities v1, 2026-12-17](../reports/benchmarks/c2_entities/2026-12-17_test/conclusion.md) | 1 |  |
| [E1](benchmarks.md#e1-the-same-entity-across-sources) | The same entity across sources | ✅&nbsp;first&nbsp;answer | [e1_matching v4, 2026-12-23](../reports/benchmarks/e1_matching/2026-12-23_test_4/conclusion.md) | 4 |  |
| [M1](benchmarks.md#m1-best-local-model-and-provider) | Best local model and provider | ✅&nbsp;first&nbsp;answer | [m1_entity_type v3, 2026-12-23](../reports/benchmarks/m1_entity_type/2026-12-23_test_3/conclusion.md) | 3 |  |
| [Q1](benchmarks.md#q1-does-a-knowledge-graph-help-an-llm-answer) | Does a knowledge graph help an LLM answer? | ✅&nbsp;first&nbsp;answer | [q1_graph_answers v2, 2026-12-24](../reports/benchmarks/q1_graph_answers/2026-12-24_test_2/conclusion.md) | 1 |  |
| [Q2](benchmarks.md#q2-the-semantic-layer) | The semantic layer | ⏳&nbsp;not&nbsp;started | – | – |  |
| [T1](benchmarks.md#t1-token-optimisation-context-graphs) | Token optimisation: context graphs | 🔜&nbsp;next | – | – |  |
| [G1](benchmarks.md#g1-the-harness-layer-a-governance-graph) | The harness layer: a governance graph | ⏳&nbsp;not&nbsp;started | – | – |  |
| [S1](benchmarks.md#s1-graph-stores) | Graph stores | ✅&nbsp;first&nbsp;answer | [s1_stores v2, 2026-12-23](../reports/benchmarks/s1_stores/2026-12-23_test_2/conclusion.md) | 2 |  |
| [L1](benchmarks.md#l1-learning-on-the-graph) | Learning on the graph | 🔒&nbsp;waiting | – | – | datasets to download |

## 🗺️ The plan, piece by piece

| Phase | Progress | Done | Under way or next | Waiting for something | Not started |
|---|---|---:|---:|---:|---:|
| [0. Remove duplicated code](#phase-0-remove-duplicated-code) | 🟩🟩🟩🟩🟩🟩🟩🟩🟩🟩 | 14 of 14 | 0 | 0 | 0 |
| [1. Improve what is implemented](#phase-1-improve-what-is-implemented) | 🟩🟩⬜⬜⬜⬜⬜⬜⬜⬜ | 8 of 38 | 0 | 7 | 23 |
| [2. Build what is missing](#phase-2-build-what-is-missing) | 🟩🟩🟩🟩🟩🟩🟩🟩🟩🟩 | 10 of 10 | 0 | 0 | 0 |
| [3. Measure what is built](#phase-3-measure-what-is-built) | 🟩🟩🟩🟩🟩🟩🟩🟩🟩⬜ | 23 of 26 | 2 | 0 | 1 |

### Phase 0: remove duplicated code

[Why and how](improvement-plan.md#-phase-0-remove-duplicated-code)

| State | Piece of work | Capability | Since, or what it needs |
|---|---|---|---|
| ✅&nbsp;done | [The fourteen duplicates D1 to D14 each have one owner, and make quality fails on a new copy](improvement-plan.md#phase-0-result-2026-12-17) (14 pieces) |  | 2026-12-17 |

### Phase 1: improve what is implemented

[Why and how](improvement-plan.md#-phase-1-improve-what-is-implemented)

| State | Piece of work | Capability | Since, or what it needs |
|---|---|---|---|
| ✅&nbsp;done | [Look only at record pairs that share rare words](improvement-plan.md#what-the-fixes-changed-2026-12-23) | [Entity resolution & deduplication](../src/knowledge_graphs/capabilities/entity_resolution/) | 2026-12-23 |
| ✅&nbsp;done | [A resolver that weighs the evidence of every field](../src/knowledge_graphs/capabilities/entity_resolution/probabilistic.py) | [Entity resolution & deduplication](../src/knowledge_graphs/capabilities/entity_resolution/) | 2026-12-23 |
| ✅&nbsp;done | [Groups that keep contradicting records apart and do not chain](improvement-plan.md#what-the-fixes-changed-2026-12-23) | [Entity resolution & deduplication](../src/knowledge_graphs/capabilities/entity_resolution/) | 2026-12-23 |
| ✅&nbsp;done | [Cut text into passages at the ends of sentences and keep the offsets](../src/knowledge_graphs/capabilities/document_ingestion/chunking.py) | [Document & multimodal ingestion](../src/knowledge_graphs/capabilities/document_ingestion/) | 2026-12-22 |
| ✅&nbsp;done | [The same questions get the same answers from the virtual and the built graph](../tests/test_virtual_graph_equivalence.py) | [Virtual knowledge graphs (OBDA)](../src/knowledge_graphs/capabilities/virtual_kg/) | 2026-12-22 |
| ✅&nbsp;done | [Two times on every fact: when it was true and when it was recorded](../tests/capabilities/test_bitemporal_contract.py) | [Provenance, evidence & versioning](../src/knowledge_graphs/capabilities/provenance_versioning/) | 2026-12-22 |
| ✅&nbsp;done | [A graph cut down to what a role may read](../tests/capabilities/test_role_graph_view.py) | [Privacy, security & federated KGs](../src/knowledge_graphs/capabilities/privacy_federation/) | 2026-12-22 |
| ✅&nbsp;done | [One harness for every benchmark, with paired tests and a record of each run](benchmarks.md#-the-harness) | [Evaluation metrics & methodology](../src/knowledge_graphs/capabilities/evaluation_metrics/) | 2026-12-17 |
| ⏳&nbsp;not&nbsp;started | Mentions inside other mentions | [Entity extraction & typing](../src/knowledge_graphs/capabilities/entity_extraction/) |  |
| ⏳&nbsp;not&nbsp;started | Map mentions onto the classes of the governed ontology | [Entity extraction & typing](../src/knowledge_graphs/capabilities/entity_extraction/) |  |
| ⏳&nbsp;not&nbsp;started | Every relation extractor records negation and hedging | [Relation & triple extraction](../src/knowledge_graphs/capabilities/relation_extraction/) | the evidence-first pipeline already does |
| ⏳&nbsp;not&nbsp;started | Match each relation a model finds to the definitions of the schema | [LLM-based KG construction](../src/knowledge_graphs/capabilities/llm_kg_construction/) |  |
| ⏳&nbsp;not&nbsp;started | Show the model what validation found and let it correct itself once | [LLM-based KG construction](../src/knowledge_graphs/capabilities/llm_kg_construction/) |  |
| ⏳&nbsp;not&nbsp;started | Ask a language model for the role of a column | [Structured & semi-structured mapping](../src/knowledge_graphs/capabilities/structured_mapping/) |  |
| ⏳&nbsp;not&nbsp;started | Find the keys that join tables of different sources | [Structured & semi-structured mapping](../src/knowledge_graphs/capabilities/structured_mapping/) |  |
| ⏳&nbsp;not&nbsp;started | Join the patterns of a query instead of one SQL statement each | [Virtual knowledge graphs (OBDA)](../src/knowledge_graphs/capabilities/virtual_kg/) |  |
| ⏳&nbsp;not&nbsp;started | Take back every fact whose only source was deleted | [Incremental & streaming construction](../src/knowledge_graphs/capabilities/incremental_construction/) |  |
| ⏳&nbsp;not&nbsp;started | Split the text pipeline into one module per stage | [End-to-end construction pipelines](../src/knowledge_graphs/capabilities/construction_pipeline/) |  |
| ⏳&nbsp;not&nbsp;started | A calibrated limit below which nothing is linked | [Entity linking](../src/knowledge_graphs/capabilities/entity_linking/) |  |
| ⏳&nbsp;not&nbsp;started | Ask a language model only about ambiguous mentions | [Entity linking](../src/knowledge_graphs/capabilities/entity_linking/) |  |
| ⏳&nbsp;not&nbsp;started | Confirm each match between two ontologies with one yes/no question | [Ontology & schema matching](../src/knowledge_graphs/capabilities/ontology_matching/) |  |
| ⏳&nbsp;not&nbsp;started | Check a graph for contradictions with OWL RL | [Validation & constraints](../src/knowledge_graphs/capabilities/validation_constraints/) |  |
| ⏳&nbsp;not&nbsp;started | Propose one repair per violation for a person to review | [Validation & constraints](../src/knowledge_graphs/capabilities/validation_constraints/) |  |
| ⏳&nbsp;not&nbsp;started | A version of the graph per build | [Provenance, evidence & versioning](../src/knowledge_graphs/capabilities/provenance_versioning/) |  |
| ⏳&nbsp;not&nbsp;started | Put the most uncertain decisions first in the review queue | [Human-in-the-loop curation](../src/knowledge_graphs/capabilities/human_review/) |  |
| ⏳&nbsp;not&nbsp;started | Qualifiers on facts as a technique of their own | [Graph data models](../src/knowledge_graphs/capabilities/graph_data_model/) |  |
| ⏳&nbsp;not&nbsp;started | Register the JSON-LD support under the graph data model | [Graph data models](../src/knowledge_graphs/capabilities/graph_data_model/) |  |
| ⏳&nbsp;not&nbsp;started | One set of tests that every store passes | [Graph databases & triple stores](../src/knowledge_graphs/capabilities/graph_storage/) | the S1 benchmark covers loading and reading, not constraints |
| ⏳&nbsp;not&nbsp;started | Shortest paths for retrieval and explanations | [Graph algorithms & analytics](../src/knowledge_graphs/capabilities/graph_analytics/) |  |
| ⏳&nbsp;not&nbsp;started | One way to train and score every embedding model, with more models on it | [Knowledge graph embeddings](../src/knowledge_graphs/capabilities/kg_embedding/) |  |
| ⏳&nbsp;not&nbsp;started | Filtered ranking and a leakage check for every link predictor | [Link prediction & KG completion](../src/knowledge_graphs/capabilities/link_prediction/) |  |
| 🔒&nbsp;waiting | Read a PDF with its layout: tables, columns and reading order | [Document & multimodal ingestion](../src/knowledge_graphs/capabilities/document_ingestion/) | a new dependency, Docling |
| 🔒&nbsp;waiting | GLiNER2 beside the other entity extractors | [Entity extraction & typing](../src/knowledge_graphs/capabilities/entity_extraction/) | a model download |
| 🔒&nbsp;waiting | GLiREL as a classifier of relations between known mentions | [Relation & triple extraction](../src/knowledge_graphs/capabilities/relation_extraction/) | a new dependency and a model download |
| 🔒&nbsp;waiting | Relations across sentences | [Relation & triple extraction](../src/knowledge_graphs/capabilities/relation_extraction/) | the coreference model (Maverick) |
| 🔒&nbsp;waiting | A model that finds which mentions mean the same thing (Maverick) | [Entity resolution & deduplication](../src/knowledge_graphs/capabilities/entity_resolution/) | a new dependency and a model download |
| 🔒&nbsp;waiting | Statements about statements in RDF 1.2 | [Provenance, evidence & versioning](../src/knowledge_graphs/capabilities/provenance_versioning/) | support in rdflib |
| 🔒&nbsp;waiting | An embedded RDF store with SPARQL (Oxigraph) | [Graph query languages](../src/knowledge_graphs/capabilities/graph_query/) | a new dependency |

### Phase 2: build what is missing

[Why and how](improvement-plan.md#️-phase-2-build-next)

| State | Piece of work | Capability | Since, or what it needs |
|---|---|---|---|
| ✅&nbsp;done | [Datasets with pinned checksums and fixed splits](../tests/test_benchmark_datasets.py) | [Benchmarks & datasets](../src/knowledge_graphs/capabilities/benchmark_datasets/) | 2026-12-22 |
| ✅&nbsp;done | [SPARQL and Cypher engines that only read](../tests/capabilities/test_graph_query_contract.py) | [Graph query languages](../src/knowledge_graphs/capabilities/graph_query/) | 2026-12-22 |
| ✅&nbsp;done | [RDFS and SKOS beside the OWL and SHACL outputs](../tests/test_ontology_projections.py) | [Ontologies & schemas](../src/knowledge_graphs/capabilities/ontology_schema/) | 2026-12-22 |
| ✅&nbsp;done | [A fixed copy of part of Wikidata to link against without a network](../tests/capabilities/test_open_knowledge_graphs_contract.py) | [Open & reference knowledge graphs](../src/knowledge_graphs/capabilities/open_knowledge_graphs/) | 2026-12-22 |
| ✅&nbsp;done | [Five ways to retrieve context for a question](../tests/capabilities/test_graphrag_contract.py) | [GraphRAG](../src/knowledge_graphs/capabilities/graphrag/) | 2026-12-22 |
| ✅&nbsp;done | [Answer questions from a graph, or say that there is no answer](../tests/capabilities/test_kgqa_contract.py) | [KG question answering & text-to-query](../src/knowledge_graphs/capabilities/kgqa/) | 2026-12-22 |
| ✅&nbsp;done | [Business terms, access rules with a sealed log, and a data catalogue](../tests/capabilities/test_semantic_layer_contract.py) | [Semantic layer, enterprise KG & governance](../src/knowledge_graphs/capabilities/semantic_layer_governance/) | 2026-12-22 |
| ✅&nbsp;done | [Check what a text says against the graph](../tests/capabilities/test_fact_verification_contract.py) | [Hallucination detection & fact verification](../src/knowledge_graphs/capabilities/fact_verification/) | 2026-12-22 |
| ✅&nbsp;done | [Read-only tools and an MCP server for agents](../tests/capabilities/test_agent_tools_contract.py) | [Graph tools for agents (MCP & frameworks)](../src/knowledge_graphs/capabilities/agent_tool_interface/) | 2026-12-22 |
| ✅&nbsp;done | [A memory for agents that knows what was true when](../tests/capabilities/test_agent_memory_contract.py) | [Agent memory & context graphs](../src/knowledge_graphs/capabilities/agent_memory/) | 2026-12-22 |

### Phase 3: measure what is built

[Why and how](improvement-plan.md#-phase-3-measure-what-is-built)

| State | Piece of work | Capability | Since, or what it needs |
|---|---|---|---|
| 🔜&nbsp;next | [Measure how few tokens of context are enough (T1)](benchmarks.md#t1-token-optimisation-context-graphs) | [GraphRAG](../src/knowledge_graphs/capabilities/graphrag/) | uses the questions of Q1 |
| 🔜&nbsp;next | [The library notices wrong vectors from a full graphics chip](improvement-plan.md#what-comes-next) | [GraphRAG](../src/knowledge_graphs/capabilities/graphrag/) | the benchmarks do already |
| ✅&nbsp;done | [Measure whether a graph helps to answer questions (Q1)](improvement-plan.md#the-test-run-of-q1-version-2-2026-12-24) | [GraphRAG](../src/knowledge_graphs/capabilities/graphrag/) | 2026-12-24 |
| ✅&nbsp;done | [The three faults behind the invalid test run of Q1 are fixed](improvement-plan.md#the-first-test-run-of-q1-was-not-valid-2026-12-24) (3 pieces) | [GraphRAG](../src/knowledge_graphs/capabilities/graphrag/) | 2026-12-24 |
| ✅&nbsp;done | [First measurements of files, matching, local models and stores](improvement-plan.md#the-test-runs-of-version-1-2026-12-23) |  | 2026-12-23 |
| ✅&nbsp;done | [The eleven faults they found are fixed](improvement-plan.md#what-the-fixes-changed-2026-12-23) (11 pieces) |  | 2026-12-23 |
| ✅&nbsp;done | [The fixes are measured again on test data](improvement-plan.md#the-test-runs-of-version-2-2026-12-23) |  | 2026-12-23 |
| ✅&nbsp;done | [A resolver asks whether a source lists each thing once](improvement-plan.md#the-test-run-of-e1-version-3-2026-12-23) | [Entity resolution & deduplication](../src/knowledge_graphs/capabilities/entity_resolution/) | 2026-12-23 |
| ✅&nbsp;done | [A resolver lists the pairs it left open and follows the answers](improvement-plan.md#the-test-run-of-e1-version-4-2026-12-23) | [Entity resolution & deduplication](../src/knowledge_graphs/capabilities/entity_resolution/) | 2026-12-23 |
| ✅&nbsp;done | [A type that is not on the list is read as none of these](improvement-plan.md#the-test-run-of-m1-version-3-2026-12-23) | [LLM-based KG construction](../src/knowledge_graphs/capabilities/llm_kg_construction/) | 2026-12-23 |
| ✅&nbsp;done | [The three faults that preparing Q1 found are fixed](improvement-plan.md#does-a-graph-help-to-answer-2026-12-23) (3 pieces) | [GraphRAG](../src/knowledge_graphs/capabilities/graphrag/) | 2026-12-23 |
| ⏳&nbsp;not&nbsp;started | [A better graph from the same texts](improvement-plan.md#what-comes-next) | [Relation & triple extraction](../src/knowledge_graphs/capabilities/relation_extraction/) | Q1 shows that this is where most is to be won |

<!-- pager -->

---

← [📥 Adding new research](research-intake.md) · ↑ [🗺️ Plan](../catalog/generated/plan.md) · [🔧 Improvement plan](improvement-plan.md) →

<!-- /pager -->
