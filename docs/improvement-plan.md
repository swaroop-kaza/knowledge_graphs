<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · **[🗺️ Plan](../catalog/generated/plan.md)** · [📖 Guide](README.md)

<!-- /nav -->

# 🔧 Improvement plan: what to fix, improve and build next

The plan for the next stage of the library, written on 2026-12-16 after the earlier benchmarks were removed. Every item says why (the evidence), what changes, and how we will know it is done.

| Phase | Goal | What came of it |
|---|---|---|
| [0](#-phase-0-remove-duplicated-code) | remove the duplicated code, so every later change has one place to go | [where the one copy of each thing now lives](#phase-0-result-2026-12-17) |
| [1](#-phase-1-improve-what-is-implemented) | improve each implemented capability, each change judged by a benchmark | [what the fixes changed](#what-the-fixes-changed-2026-12-23), measured in Phase 3 |
| [2](#️-phase-2-build-next) | build new capabilities, in the catalog's order | [the ten that were built](#phase-2-progress-2026-12-22) |
| [3](#-phase-3-measure-what-is-built) | measure what is built, then make the improvements of Phase 1 and keep only those that score better | [eleven faults](#what-the-baselines-found) and [three more](#does-a-graph-help-to-answer-2026-12-23), all fixed, [what the source of a record says](#what-the-source-of-a-record-says-2026-12-23), [the pairs left open](#the-pairs-left-open-2026-12-23) and [a type that is not on the list](#a-type-that-is-not-on-the-list-2026-12-23) |

- **Where each piece stands:** [progress.md](progress.md) shows what is done, what comes next and what waits for something.
- **Measuring:** [benchmarks.md](benchmarks.md) is the matching plan for measuring the results.
- **Not a result:** nothing on this page is a measured conclusion about this repository.

- [How this plan was made](#-how-this-plan-was-made)
- [Phase 0: remove duplicated code](#-phase-0-remove-duplicated-code)
- [Phase 1: improve what is implemented](#-phase-1-improve-what-is-implemented)
- [Phase 2: build next](#️-phase-2-build-next)
- [Phase 3: measure what is built](#-phase-3-measure-what-is-built)
- [Decisions for you](#-decisions-for-you)
- [Sources](#-sources)

## 🧭 How this plan was made

| Input | What it gave |
|---|---|
| An audit of the code | a structural clone scan of all 694 functions with six or more statements (identifiers and literals ignored), a scan for six-line blocks copied between files, and a read of every capability package. Every copy it found is in Phase 0 |
| Your research collection (`catalog/`) | for each of the 52 capabilities: the techniques done and missing, the pitfalls the research warns about, the number of sources, the trend and the build order (`make next`) |
| A survey of 2025–2026 work | papers, shared tasks and benchmarks for each implemented area, listed under [Sources](#-sources). Numbers a vendor reports about its own product are marked as such |

When this plan was written, the library had 87 implementations in 23 of the 52 capabilities, covering 45 of the 196 techniques in the taxonomy ([techniques.md](techniques.md) has the live list).

## 🧹 Phase 0: remove duplicated code

- **First:** so every later improvement has exactly one place to change.
- **Behaviour stays the same:** the existing tests (874 fast, 13 real) must pass unchanged.

| # | What is duplicated | Where | The one owner after the fix | Done when |
|---|---|---|---|---|
| D1 | Scoring entity pairs with an embedding model or a cross-encoder is implemented twice, each with its own model loading | the registered `embedding_resolver` and `cross_encoder_resolver` in `entity_resolution/neural_matching.py`, and `EmbeddingIdentityProvider` and `CrossEncoderIdentityProvider` in `entity_resolution/identity.py`, which the publishing runtime uses | the registered resolvers; the identity ensemble calls them | `identity.py` loads no model of its own |
| D2 | GLiNER entity extraction exists twice, and GLiNER is loaded in two ways | the registered `gliner_entity_extractor` (`entity_extraction/gliner.py`) and `GlinerMentionDetector` (`entity_extraction/mentions.py`); `relation_extraction/model_relations.py` calls `GLiNER.from_pretrained` itself instead of `load_gliner` | one GLiNER backend in `gliner.py`; the extractor and the mention detector are two roles over it | one `GLiNER.from_pretrained` call in the library |
| D3 | Foreign-key inference is written twice (structurally identical) | `_foreign_keys` in `construction_pipeline/profiling.py` and `infer_foreign_keys` in `ontology_learning/schema_proposal.py` | one function in `structured_mapping` | the clone scan no longer reports it |
| D4 | Three Neo4j clients copy the same session and transaction code (six to eight shared blocks each) | `graph_storage/ingestion.py`, `graphrag/vector_store.py`, `evaluation_metrics/neo4j_workload_backend.py` | `runtime/neo4j.py`, which already opens the driver, also owns sessions, retries and draining results | the block scan finds no shared blocks among the three |
| D5 | The Wikidata and DBpedia linkers have the same `resolve` method | `entity_linking/linking.py` | one base linker; each knowledge base supplies only its candidate lookup | one `resolve` in the module |
| D6 | The Neo4j and Ladybug ingestion adapters have the same `write_property_graph` | `graph_storage/ingestion.py` | a shared base adapter | one `write_property_graph` |
| D7 | SHACL shapes are built in three places | `structured_mapping/schema_projections.py`, `ontology_schema/structured_ontology.py`, `ontology_schema/unstructured_governance.py` | one shape builder that takes the resolved schema | one builder; a test shows the old three outputs are reproduced |
| D8 | Intended-use case models are partly copied | `evaluation_metrics/graph_bound_suite.py` and `evaluation_metrics/intended_use_metrics.py` (six shared blocks) | `intended_use_metrics.py` | no shared blocks |
| D9 | The orphan rate and the duplicate-node rate are computed twice | `evaluation_metrics/schema_quality.py` and `evaluation_metrics/modelling_correctness.py` | `schema_quality.py` | one implementation of each rate |
| D10 | Two modules call `urllib` directly although `common/http.py` is the one HTTP client | `entity_linking/linking.py`, `document_ingestion/enterprise.py` | `common/http.py`, extended with a plain text or bytes fetch | no `urlopen` outside `common/http.py` |
| D11 | "Hash this canonical JSON" is written in several ways | `provenance_versioning/manifests.py`, `ontology_schema/unstructured_governance.py`, `evaluation_metrics/graph_bound_suite.py`, `construction_pipeline/unstructured_runtime.py` | one helper beside `stable_id` in `domain/models.py` | one helper |
| D12 | Two public names for one operation | `construct_kg` is documented as a "backward-compatible alias" of `convert` in `construction_pipeline/api.py`; nothing has been published, so there is nothing to stay compatible with | one name (see [Decisions for you](#-decisions-for-you)) | one public function |
| D13 | Code the registry does not know about, so the documentation says it is missing | `capabilities/ontology_schema/` forms OWL and SHACL from a modelling policy, but no variant is registered, so the `ontology_schema` capability shows 0 of 6 techniques done | register its techniques as variants | `ontology_schema` appears in [techniques.md](techniques.md) |
| D14 | Two different measures share the name "coverage" | `evaluation_metrics/coverage_metrics.py` counts unique entities and relations; `evaluation_metrics/extraction_coverage.py` measures how much of a source the graph captured | rename the first after what it counts | the names say what each measures |

- **The phase ends** by adding the two scans used for this audit to `make quality` as `scripts/check_duplication.py`, so a new copy fails the build.
- **Deliberate exceptions**, if any, are listed in the script with a reason.

### Phase 0 result (2026-12-17)

- **All fourteen items are fixed.**
- **The guard:** `scripts/check_duplication.py` runs in `make quality` and in CI, and finds no structural clones and no copied blocks outside its `ALLOWED` list.

| # | Where the one copy now lives |
|---|---|
| D1 | `neural_matching.py`; the identity providers in `identity.py` call the registered resolvers, and pair models load only through `runtime/model_contracts.py` |
| D2 | `load_gliner` in `entity_extraction/gliner.py`, the one `GLiNER.from_pretrained` call; the extractor, the mention detector and GLiREL load through it |
| D3 | `infer_foreign_keys` in `structured_mapping/key_inference.py` |
| D4 | `Neo4jConnection` and `consume` in `runtime/neo4j.py` |
| D5 | `_KnowledgeBaseLinker.resolve` in `entity_linking/linking.py`; Wikidata and DBpedia supply only their candidate lookup |
| D6 | `_PropertyGraphStoreAdapter.write_property_graph` in `graph_storage/ingestion.py` |
| D7 | `domain/shapes.py`: `NodeShape`, `PropertyShape` and `shapes_turtle`. The schema, ontology and governance builders describe their shapes with it. `tests/test_shacl_shapes.py` checks that all 29 shape graphs the old builders made are reproduced (graph isomorphism) |
| D8 | the `*Targets` models in `intended_use_metrics.py`; the graph-bound suite reuses them, and `WorkloadFamilyRecorder` is the one family recorder for both workload backends |
| D9 | `orphan_rate` and `duplicate_rate` in `schema_quality.py`. The second copies were in `construction_metrics.py`, `validation_metrics.py`, `quality_gates.py` and `construction_pipeline/profiling.py`, not in `modelling_correctness.py` |
| D10 | `common/http.py`; nothing else calls `urlopen` |
| D11 | `canonical_sha256` in `domain/models.py` |
| D12 | `construct_kg`; `convert` is gone |
| D13 | `structured_ontology_proposal`, registered in `ontology_schema/structured_ontology.py` and shown in notebook 02 |
| D14 | `evaluation_metrics/batch_completeness.py` (`BatchCompleteness`); `extraction_coverage.py` keeps the word coverage |

The scan also found copies the audit had missed. Each now has one owner:

| Concern | The one owner |
|---|---|
| table fields shared by `StructuredTableConfig` and `TableDeclaration` | `TableModelling` |
| column datatypes | `json_type_of` |
| local-model settings | `ModelProviderConfig` |
| turning scored pairs into resolution decisions | `decisions_from_pair_scores` |
| the two identity resolvers | `coreference_clusters`, `nil_decision` and `without_identity` |
| binary claims | `Claim.between` and `Mention.referent` |
| LLM relation typing | `ask_statement` and `RelationAssembly.add_llm_typed_relations` |
| connected components | `common/union_find.py` |

Some behaviour changed on purpose, all of it small:

- The SHACL text lists constraints in one fixed order. The shape graphs are unchanged.
- Run manifests hash their input and configuration as canonical JSON, so those hashes differ from earlier manifests. Hashes that only changed their helper are unchanged.
- `BatchCompleteness` reports `entity_completeness` and `relation_completeness` (formerly `entity_coverage` and `relation_coverage`).
- A graph-bound suite with inconsistent Hits@k cutoffs is rejected when it loads, as the evaluation input already was.
- Cross-encoder scores outside 0 to 1 pass through a sigmoid; long GLiNER mention text is chunked; linkers and web loaders raise `common.http.HTTPError`; `common/http.py` honours the declared charset.

Tests changed only where an interface moved:

- the calls to `convert` now use `construct_kg`, and a few imports point at the new owners;
- `tests/test_shacl_shapes.py` is new;
- the fast tier went from 874 to 909 tests.

## 📈 Phase 1: improve what is implemented

### Phase 1 progress (2026-12-22)

| Step | State |
|---|---|
| The measurement every improvement is judged by: the paired comparison, Holm's correction and the equivalence check in `statistics.py`, dataset cards with pinned digests, and the harness behind `make bench` ([benchmarks.md](benchmarks.md#-the-harness)) | done |
| The first baseline, `c2_entities` | done; its result is in [`reports/benchmarks/`](../reports/benchmarks/README.md) |
| Dataset cards for the other data on disk (Loghub, the W3C case, the SEC, PubMed and NYC 311 samples) | done, with the first item of [Phase 2](#phase-2-progress-2026-12-22) |
| The C1, E1, M1 and S1 baselines | done; [version 1 has run on the test splits](#the-test-runs-of-version-1-2026-12-23) |
| The improvements below, each measured against its baseline | under way: [what the fixes changed](#what-the-fixes-changed-2026-12-23) |

How to read the tables below:

- **Every improvement** is either a fix inside an existing implementation or a new variant behind the existing port, never a second copy.
- **"Sources"** is the number of items in your research collection on that capability, and **"trend"** how fast that research is growing (from `catalog/generated/backlog.json`).
- **"Judged by"** names the benchmark in [benchmarks.md](benchmarks.md) that will judge it.

### Construct: getting facts out of data

| Capability | Today | What the research points to | Improvement | Judged by |
|---|---|---|---|---|
| Document ingestion (394 sources, trend 2.2) | 18 loaders. PDFs are read as plain text with pypdf, so tables, columns and reading order are lost. There is no chunking | the catalog lists chunking and multimodal ingestion as missing, and warns about "chunk boundaries cutting entity mentions in half" and "losing offsets". Layout-aware parsers (Docling, MinerU, Marker) recover tables and reading order; independent comparisons disagree on which is best, and vendor-run numbers differ from third-party ones | (1) a layout-aware PDF variant (Docling, MIT licence) that keeps a map from every character back to its page and box; (2) a `chunking` technique that splits on sections and sentences, never inside a mention, and keeps offsets | C2 |
| Entity extraction (237 sources) | regex, gazetteer, spaCy, a BERT NER model and GLiNER small v2.5 | the catalog lists fine-grained entity typing and nested NER as missing. GLiNER2 (EMNLP 2025 demo) unifies entities, classification and structured extraction in one small CPU-friendly model, with zero-shot CrossNER F1 0.590 against 0.599 for GPT-4o in its own paper | GLiNER2 as a variant behind the same port; nested spans (GLiNER can return overlapping spans); a typing step that maps mentions onto the governed ontology's classes | C2, M1 |
| Relation extraction (803 sources) | REBEL, GLiNER RelEx, OpenIE, dependency patterns, and GLiNER mentions typed by an LLM | the catalog warns that "may cause" becomes "causes" when negation and modality are dropped, and that OpenIE phrases get promoted into the schema. GLiREL only classifies relations between given mentions | (1) record negation, modality and hedging on every claim and refuse to promote hedged claims as plain facts; (2) GLiREL as a relation classifier over mentions the entity step already found; (3) cross-sentence relations, which need the coreference work below | C2 |
| LLM-based construction (1,064 sources, trend 9.8) | `llm_graph_extractor`, built only from single-answer prompts: a `next_entity` call per sentence until NONE, then a `relation_statement` call per pair of mentions in a sentence | the catalog warns about triples with no supporting span, schema drift between chunks and duplicate entities. Extract–Define–Canonicalize (EMNLP 2024) extracts openly, then maps each relation onto the schema. Text2KGBench scores ontology conformance and three hallucination rates. Recent studies find that forcing small models to fill a JSON schema makes their answers worse, which supports the single-answer design | (1) a canonicalisation step: each extracted relation is matched against the schema's relation definitions by embedding retrieval, then confirmed with one yes/no prompt; unmatched relations are kept apart, never promoted; (2) validation in the loop: SHACL violations go back to the model once as a correction prompt; (3) count calls per sentence and cap them, because the per-sentence loop grows with sentences times entities | C2, M1 |
| Structured mapping (226 sources) | 12 implementations: direct, semantic table, CSVW, R2RML, RML, JSONPath, dotted path, JSON-LD, logs, events, HTML metadata, and a column profiler | the catalog lists multi-source integration as missing and warns about guessing node-or-property from cardinality and inventing placeholder nodes for missing foreign keys. At SemTab 2025, every participant used an LLM for table-to-KG matching | (1) an LLM-assisted column-role variant of the profiler, asked one question per column; (2) multi-source integration: join keys across sources found by the entity-resolution step, not by name equality; (3) D3 above | C1 |
| Virtual KG (89 sources) | OBDA rewriting | the catalog's test: the same SPARQL over the materialised and the virtual graph returns identical answers | done: `tests/test_virtual_graph_equivalence.py` runs 15 query shapes on SQLite and DuckDB. Next: join the patterns of a query, which today get one SQL statement each | C1 |
| Incremental construction (165 sources, trend 2.0) | change detection with watermarks | the catalog warns about forgetting to retract facts derived from deleted sources. Graphiti (Zep, 2025) keeps two times per fact (when it was true, when it was recorded) and invalidates contradicted facts instead of deleting them | (1) delete propagation: retracting a source retracts every fact whose only evidence it was; (2) invalidation with a timestamp instead of deletion, shared with the provenance work below | C2, G1 |
| Construction pipeline (3,983 sources) | the evidence-first unstructured pipeline; `unstructured_pipeline.py` is 2,398 lines | the catalog warns about domain-specific forks of the pipeline | split the module by stage (load, mention, claim, resolve, validate, build) without changing behaviour, so each stage can be swapped and measured | all |

### Curate: making the facts trustworthy

| Capability | Today | What the research points to | Improvement | Judged by |
|---|---|---|---|---|
| Entity resolution (351 sources) | exact key, normalised string, alias table, RapidFuzz, embedding and cross-encoder resolvers. Candidate pairs are every pair of the same entity type, so the work grows with the square of the entities. Matches become clusters through union-find | the catalog lists blocking, probabilistic matching, KG canonicalisation and coreference as missing, and warns about transitive over-merging (A≈B and B≈C making A=C), which is exactly what union-find does. OpenSanctions Pairs (2026) reports that better pairwise matchers have stopped paying off and points at blocking, clustering and uncertainty. Splink implements the Fellegi–Sunter probabilistic model and is installed in the environment but not declared or used | done in [Phase 3](#what-the-fixes-changed-2026-12-23): (1) blocking by rare shared words, for the resolvers that need it; (2) `probabilistic_resolver`, written here because Splink would be a new dependency; (3) clustering that keeps contradicting records apart and does not chain; (5) D1 above. (4) was tried and did not help: local models judged the doubtful pairs no better than a lower threshold, so a resolver now [lists them for a person](#the-pairs-left-open-2026-12-23) | E1 |
| Coreference (part of entity resolution) | a conservative rule: exact names and unique full-person surnames only | Maverick (ACL 2024) reports state-of-the-art CoNLL-2012 results with 170 times faster inference than the previous best system | a model-backed coreference variant (Maverick), measured against the conservative rule | C2 |
| Entity linking (323 sources) | Wikidata and DBpedia lookups and OpenRefine reconciliation, against live endpoints | the catalog lists neural disambiguation as missing and warns about forcing a link when the entity is not in the knowledge base and about popularity bias. ReFinED links in one pass; ARTER (2025) sends only the ambiguous mentions to an LLM; several 2025 systems let an LLM decide "not in the knowledge base". NIL scores understate quality when the gold labelled a now-existing entity as NIL | (1) a calibrated NIL threshold, refusing to link below it; (2) an LLM step only for ambiguous mentions, one yes/no question per candidate; (3) cached knowledge-base slices for offline, reproducible runs (from `open_knowledge_graphs`, Phase 2); (4) D5 and D10 above | E1 |
| Ontology matching (77 sources) | lexical and structural matching | the catalog lists LLM-assisted matching as missing and warns about string matching that ignores the hierarchy | an LLM-assisted variant that confirms each candidate pair with one yes/no question, with the hierarchy checked before acceptance | C1 |
| Validation and constraints (147 sources) | SHACL (pySHACL) and three rule validators | the catalog lists ShEx and OWL consistency as missing and warns about shapes drifting from the ontology. A 2025 study of LLM-based repair of SHACL violations found that short prompts naming the violated constraint work best | (1) OWL RL consistency checking with `owlrl` (already installed); (2) a repair step that proposes one fix per violation for human review, never applied silently; (3) D7 above, so shapes come from the schema and cannot drift | C1, C2 |
| Provenance and versioning (296 sources, trend 5.3) | an evidence graph with PROV-O | the catalog lists bitemporal facts and graph versioning as missing. RDF 1.2 lets a triple be the object of another triple, which carries statement-level provenance; it was a W3C Candidate Recommendation in April 2026 | (1) two times on every fact, valid time and recorded time, with `as_of` queries; (2) graph versions per build; (3) RDF 1.2 triple terms once rdflib supports them, with the current reification kept until then | G1 |
| Human review (125 sources) | a review queue | the catalog lists active learning as missing and warns about queues that grow forever and reviewers who see no evidence | order the queue by uncertainty, so the decisions that teach the most are made first, and always show the evidence span | E1 |
| Privacy (509 sources) | PII redaction | the catalog lists access control as missing | read-only, role-filtered query access; it is needed before agents get tools (Phase 2) | G1 |

### Store, learn and use

| Capability | Today | What the research points to | Improvement | Judged by |
|---|---|---|---|---|
| Graph data model (2,196 sources) | property graph and RDF builders | six techniques missing, among them RDF-star, hyper-relational facts (qualifiers) and JSON-LD; `make next` lists this capability first. JSON-LD is already handled by `jsonld_mapper` and `jsonld_loader`, but under other capabilities | (1) qualifiers on facts (time, source, confidence), which the provenance and temporal work needs; (2) register the existing JSON-LD support under `graph_data_model` instead of writing it again | C1 |
| Graph storage (2,454 sources) | Neo4j, Ladybug, RDF files and NetworkX | the catalog's test is one store contract suite run against every adapter, and it warns about comparing stores on unequal hardware | (1) one contract suite over every adapter: round trip, idempotent upsert, constraints; (2) an embedded RDF store with SPARQL (Oxigraph) for `graph_query`; (3) D4 and D6 above | S1 |
| Graph analytics (273 sources) | PageRank, communities (greedy, Louvain, Leiden), components, node2vec and a simple node embedding | path finding is missing; the catalog warns about non-deterministic community ids | (1) personalised PageRank (HippoRAG-style retrieval needs it); (2) shortest and k-shortest paths for retrieval and explanations; (3) fixed seeds everywhere | Q1 |
| KG embeddings (2,764 sources) | TransE through PyKEEN | bilinear (DistMult, ComplEx), rotational (RotatE) and others are missing; the catalog warns about unfiltered metrics, inverse-relation leakage and unequal negative-sampling budgets | one shared PyKEEN training and evaluation path, with each model family registered as its own variant on top of it (no copied training loops) | L1 |
| Link prediction (3,239 sources) | GraphSAGE and neighbourhood heuristics | ULTRA, a pre-trained graph foundation model, scores unseen graphs zero-shot; a 2026 study shows its zero-shot results depend on how much the test graphs leak from its training graphs | filtered ranking for every predictor through `evaluation_metrics/ranking.py`, and a leakage check on every split | L1 |
| GraphRAG (3,389 sources, trend 203, the highest priority in the catalog) | one adapter: a Neo4j vector index | community-summary, local-subgraph, LightRAG, personalised-PageRank, GNN and agentic retrieval are all missing. The two 2025 GraphRAG-Bench studies find that graphs help on some question types (multi-hop, single facts with PageRank) and not on others, and that graph RAG often underperforms plain RAG. Microsoft reports LazyGraphRAG indexing at 0.1% of the cost of full GraphRAG (vendor figure) | one retriever port with these variants: (1) plain chunk retrieval, always kept as the control; (2) entity neighbourhood (local subgraph); (3) personalised PageRank from the question's entities; (4) community summaries; (5) a query-conditioned context graph with a token budget and a choice of serialisation (triples, compact table, sentences) | Q1, T1 |
| Evaluation metrics (444 sources) | the publication gate's evaluators, ranking metrics and confidence intervals (`statistics.py`). At 8,556 lines it is the largest area of the library | the catalog lists reproducibility as missing and warns about ties inflating ranks and about cost savings reported without a fidelity control | (1) paired tests for comparisons (paired bootstrap and a sign-flip permutation test) with a Holm correction when many techniques are compared, all in `statistics.py`; (2) a run record (machine, versions, model digests, prompts, seeds) attached to every result; (3) D8, D9 and D14 above | all |

## 🏗️ Phase 2: build next

The order follows three things:

- what the catalog says is ready (every dependency implemented);
- what unblocks the most other capabilities;
- what the benchmarks need to answer your questions.

"Priority" is the catalog's priority score.

| Order | Capability | Why now | First techniques | Unblocks |
|---|---|---|---|---|
| 1 | Benchmark datasets (priority 38.4) | the harness needs versioned loaders with checksums and fixed splits before any benchmark can run | one loader per dataset in [benchmarks.md](benchmarks.md#️-the-datasets); checksum, split-size and leakage tests | every benchmark |
| 2 | Graph query (priority 33.9) | six capabilities wait on it: question answering, agent tools, fact verification, access control, exploration and the virtual-KG test | SPARQL (rdflib or Oxigraph) and read-only Cypher, with result-equality tests across engines | kgqa, agent tools, virtual KG test, semantic layer |
| 3 | Ontologies and schemas (priority 58.6) | the code already exists (D13); registering it is cheap and the semantic layer needs it | OWL, RDFS and SKOS projections of the resolved schema | semantic layer, validation, symbolic reasoning |
| 4 | Open knowledge graphs (priority 29.5, ready now) | linking runs against live endpoints today, which makes runs unrepeatable | cached, version-pinned Wikidata slices | entity linking, fact verification |
| 5 | GraphRAG retrieval strategies (priority 151.4) | the highest priority in the catalog, and the "does a KG help an LLM" and token questions depend on it | the five retriever variants in Phase 1 | Q1, T1, agent memory |
| 6 | KG question answering (priority 52.7) | the semantic-layer question needs text-to-query | text-to-Cypher and text-to-SPARQL, read-only, executed and checked against gold results; abstain when unanswerable | Q2 |
| 7 | Semantic layer and governance (priority 27.4) | your two "layer" questions: the semantic layer, and a governance graph as the harness around agents | business terms mapped to graph queries with lineage; policies as graph content (policy, obligation, control), and a decision record for every checked action (policy id and version, inputs, decision, time) | Q2, G1 |
| 8 | Fact verification (priority 58.3) | measures whether a graph reduces hallucination; must answer "unknown" when the graph lacks the fact | claim verification with supported, refuted and unknown verdicts | Q1 |
| 9 | Agent tools (priority 73.7) | agents reaching the graph; needs graph query and access control first | an MCP server, read-only by default, with bounded results and every call logged | G1 |
| 10 | Agent memory and context graphs (priority 51.3) | the context-graph question, with facts invalidated rather than deleted | temporal memory on top of the bitemporal facts from Phase 1 | T1 |

- **After these**, the catalog's order continues with symbolic reasoning (`owlrl` is already installed), rule mining, temporal reasoning and graph neural networks.
- **The current order** is always what `make next` prints.

### Phase 2 progress (2026-12-22)

| Order | Built | Shown to work by | Left for later |
|---|---|---|---|
| 1 | `construction_benchmark_loader`, and cards for five more datasets: Loghub, NYC 311, SEC, PubMed and the W3C case | checksum, split-size and leakage tests on the real files | a card for Chinook, written with its Q2 questions; a card for Enron, once a sample has been labelled by hand; loaders for the datasets that need a download |
| 2 | `rdflib_sparql_engine`, `neo4j_cypher_engine` and `ladybug_cypher_engine`, which only read and have a row and a time limit | [one contract](../tests/capabilities/test_graph_query_contract.py): the same questions get the same rows from all three, and every attempt to write, call a procedure or reach another server is refused | an embedded SPARQL store (Oxigraph), which is a new dependency |
| 3 | `rdfs_schema_projection` and `skos_vocabulary_projection`, beside the OWL and SHACL outputs | a reasoner infers no type the data does not have; the four outputs state the same domains and ranges; a SKOS concept has the IRI of the node in the data | class hierarchies (a subclass, a broader concept), which the schema model cannot express yet |
| 4 | `wikidata_slice`: a fixed, versioned copy of part of Wikidata behind the `ReferenceKG` port, and `WikidataLinker(reference=…)`, which links against it without a network | [its contract](../tests/capabilities/test_open_knowledge_graphs_contract.py): the same copy always gives the same answers, a changed file is refused, and "not in this copy" is kept apart from "has no facts"; the copy and Wikidata's live search put the same entity first for 131 of 144 names | DBpedia behind the same port; the linker ignores which alias matched when it sets its confidence |
| 5 | `passage_retriever` (the control), `hybrid_retriever`, `neighbourhood_retriever`, `pagerank_retriever`, `community_retriever`, `sentence_chunker`, and `write_context` with a token limit | [one contract](../tests/capabilities/test_graphrag_contract.py) for all five: they return only what the index holds and repeat themselves; a summary that adds a name or number is replaced by the facts | which one is best, which is Q1; with a low limit, many facts of one kind push out the others |
| 6 | `text_to_query_answerer` (Cypher and SPARQL) and `retrieval_answerer`, both of which may say that there is no answer; `QueryableGraph`, which loads any graph into a query engine under its own names | [one contract](../tests/capabilities/test_kgqa_contract.py), and [62 questions on Chinook](questions.md#-how-well-it-works) with gold answers from SQL | a benchmark with questions written by someone else (Q1, Q2) |
| 7 | `business_semantic_layer`, `semantic_layer_answerer`, `policy_guard` with its sealed log, and `dcat_catalogue` ([governance.md](governance.md)) | [the contract](../tests/capabilities/test_semantic_layer_contract.py): a term resolves to a query and its sources, a split that would count twice is refused, a prohibited request leaves a record and no answer; and [30 business questions](governance.md#-how-well-it-works) | the text-to-SQL control for Q2; run records as a graph, for G1 |
| 8 | `fact_lookup_verifier` and `grounded_text_verifier` ([questions.md](questions.md#-check-what-a-text-says)) | [one contract](../tests/capabilities/test_fact_verification_contract.py): what the graph does not hold is *unknown*, and no verdict of a model stands without a lookup; and [45 claims](questions.md#-how-well-it-works) | claims that need several steps through the graph |
| 9 | `graph_toolbox` and `graph_mcp_server`, started with `kg-mcp`; and before them `role_graph_view`, which cuts a graph down to a role ([agents.md](agents.md)) | [the contract](../tests/capabilities/test_agent_tools_contract.py): writes are refused, answers are bounded, every call is in the log, hidden values cannot be counted or sorted by; the official client talks to the server | a benchmark with an agent in the loop; a login, for more than one user per server |
| 10 | `temporal_agent_memory` ([agents.md](agents.md#-remember-conversations)), on `bitemporal_fact_store`, which was the open item under provenance in Phase 1 | [the contract](../tests/capabilities/test_agent_memory_contract.py): a later fact ends an earlier one and keeps it, a question can be asked as of a date, sessions share entities, and what is forgotten leaves no trace; and [20 dated questions](agents.md#-how-well-the-memory-works) | the construction pipeline does not use the two-time store yet: a source that changes still replaces its facts |

These tests also found faults in code that was already there. Each is fixed:

| Fault | Effect |
|---|---|
| Ladybug's client reads text that looks like a list or an object as one, so `["Entity"]` was stored as `[Entity]` | labels, and properties holding a simple object, could not be read back from a graph written with `write_property_graph`. Bulk import was not affected. A graph stored that way must be written again |
| The rewritten SQL of `obda_virtual_graph_mapper` kept rows with missing values, repeated triples and did not percent-encode IRIs | the virtual graph gave other answers than the materialised one for 6 of the first 11 query shapes tried |
| `to_owl_turtle` wrote one `rdfs:domain` per class for a property two classes share | a reasoner typed every person with a `name` as a company too |
| `to_owl_turtle` and `to_shacl_turtle` kept only the first target type of a relationship | valid data failed SHACL validation |
| A database with several tables could not become a graph: every table took its class name from the file | Chinook stopped with "conflicting predicate definitions". Each table is now a class and each foreign key a relationship, and the counts in the graph equal those in the tables |
| Redaction knew e-mail addresses in plain ASCII and phone numbers in the North American form only | on Chinook, `+49 0711 2842222` and `stanisław.wójcik@…` stayed in the graph. Fixed as `pii-redaction-v2`; ids of redacted sources change, so both sample suites were tied to the new ids and nothing else in them changed |
| Ollama stops a model that repeats itself with an HTTP error 500 | one such reply ended a whole run. It now counts as an unusable reply, like any other |
| The check on community summaries took a date apart into loose numbers | a summary could name a date that no fact has. Dates are now compared whole |
| `rdflib_sparql_engine` let rdflib's own errors through when a query failed only while it ran | such a query is now refused like any other invalid one |
| Version 1 of the WikiANN split has 7 test sentences that are also in the development split, and 9 that repeat inside the test split | see [the datasets](benchmarks.md#️-the-datasets) |

One fault is known and open: `materialize_structured_rdf` builds a node's IRI from letters and digits only, so the values `C` and `C++` become one node. `skos_vocabulary_projection` refuses such a vocabulary. The fix would change published IRIs.

## 🔬 Phase 3: measure what is built

Phases 1 and 2 left many ways to do each job and almost no evidence about which one to use. This phase gets that evidence first and changes code second.

| Step | What happens | State |
|---|---|---|
| 1 | the harness learns four more kinds of task, several groups in one run, and a limit that comes before the ranking ([benchmarks.md](benchmarks.md#-the-harness)) | done |
| 2 | the four baselines run on development data, with every technique as it is today | done, see below |
| 3 | the specs are committed, then each runs once on its test split. Only these runs give conclusions | done, see [the test runs](#the-test-runs-of-version-1-2026-12-23) |
| 4 | the faults are fixed one at a time. Each fix is measured on development data and kept only if the number it should move does move | done, see [what the fixes changed](#what-the-fixes-changed-2026-12-23) |
| 5 | a new spec version, with its own test run, says whether the improved technique beats the old one | done, see [the test runs of version 2](#the-test-runs-of-version-2-2026-12-23) |

### The baselines on development data (2026-12-22)

- **These are not conclusions.** Development runs find faults and choose settings. The published answer to each question comes from its test run.
- **Every number** has its interval and its paired tests in [`reports/benchmarks/`](../reports/benchmarks/README.md).

| Baseline | What ran | What it showed |
|---|---|---|
| [`c1_records`](../reports/benchmarks/c1_records/README.md) | seven mappers on a CSV file, SEC facts in JSON, PubMed articles in XML and a server log, 10 to 400 records each | on CSV, JSON and XML every mapper keeps at least 97% of the values. On the log every mapper loses 80% of them. Much of what the graphs state is bookkeeping: 37% of the distinct values for `direct_table_mapper` on CSV, 55% for `jsonpath_mapper` on JSON |
| [`e1_matching`](../reports/benchmarks/e1_matching/README.md) | five resolvers on four pairs of sources, 250 real things each, with default settings | `rapidfuzz_resolver` has the highest B³ F1 on all four, from 73.3 on Abt-Buy to 99.2 on DBLP-ACM, but it joins 4% to 15% of the things to another one. The limit is 1% |
| [`m1_entity_type`](../reports/benchmarks/m1_entity_type/README.md) | nine combinations of model, provider and prompt, each asked 200 times what type a name has | with the right type among the choices, all nine are right 61% to 74% of the time. Without it, the default model with its own prompt says "none" 5% of the time, and the same model with the plain prompt 81% |
| [`s1_stores`](../reports/benchmarks/s1_stores/README.md) | NetworkX, rdflib, Neo4j and Ladybug (loaded in three ways) on a generated graph of 10,000 and of 100,000 edges, with every answer checked | plain dictionaries (NetworkX) answer look-ups and paths in under 0.02 milliseconds and the databases in 0.3 to 6. Only finding the most linked nodes is faster in a database: 6 milliseconds in Ladybug against 23 at 100,000 edges. Loading those takes 0.7 seconds with Ladybug's bulk import and 5 seconds with Neo4j's adapter |

### The test runs of version 1 (2026-12-23)

- **These are the conclusions.** Each spec was committed first and used its test split once. They are about the techniques as they were before the fixes below.
- **They agree with the development runs.** No fault turned out to be an accident of the development data.

| Benchmark | Conclusion |
|---|---|
| [`c1_records`](../reports/benchmarks/c1_records/README.md) | `semantic_table_mapper` is the most faithful on the CSV file (value F1 94.4), the SEC facts (96.3) and the log (13.7). On PubMed's XML it ties with `direct_table_mapper` (97.2 and 97.1), which is named because it is simpler. The log result is a win over nothing: every mapper lost 81% of its values |
| [`s1_stores`](../reports/benchmarks/s1_stores/README.md) | NetworkX is fastest at loading, look-ups, two steps and shortest paths, at both sizes. Ladybug, loaded in bulk, is fastest at finding the most linked nodes: 6.3 milliseconds at 100,000 edges, against 28 in NetworkX and 33 in Neo4j. Its row-by-row adapter took 24 seconds for 10,000 edges, and its bulk import failed all 20 repeated loads |
| [`m1_entity_type`](../reports/benchmarks/m1_entity_type/README.md) | With the right type among the choices, no difference was detected between the nine combinations, which are right 68% to 80% of the time. Without it, `qwen3:1.7b` with the plain prompt is best, with 81% against 74% for the next one. The same model with its own prompt is right 7% of the time |
| [`e1_matching`](../reports/benchmarks/e1_matching/README.md) | `cross_encoder_resolver` is named on all four datasets, but only because it joined almost nothing: it found 0.1% of the true pairs at most. Every other resolver joined more than 1% of the things to another one, so the limit ruled it out. The honest reading is that no resolver was usable with its default settings |

### What the baselines found

Each row is a fault in the library that a number above points to, the most harmful first.

| # | Fault | Evidence | Improvement | Judged by |
|---|---|---|---|---|
| 1 | The worked-example prompt for Qwen3 has no example where no type fits, and drops the reminder about it that the plain prompt ends with. The library's default model then nearly always picks a wrong type | right 5% of the time instead of 81%. The same prompt is 12 points better when a type does fit | put the reminder back, add an example whose answer is `NONE`, and keep the gain on the other question | M1 |
| 2 | `embedding_resolver` and `rapidfuzz_resolver` join different products whose names look alike, and joined pairs chain into larger wrong groups | on Abt-Buy, 36% and 15% of the products were joined to another one | thresholds chosen on development data; clustering that does not chain; the other fields as evidence against a match | E1 |
| 3 | The log reader does not know the HDFS layout. It takes the date for the logger's name and leaves the time, process and component inside the message | 20% of the values kept, by every mapper | a pattern for this layout in the log loader | C1 |
| 4 | `cross_encoder_resolver` stops after 5,000 pairs and does not say so | it looked at 4% to 7% of the pairs and found almost no match | blocking, so that only likely pairs are scored, and a warning whenever pairs are left out | E1 |
| 5 | `knowledge_view`, which hides the pipeline's records from questions, lets some through: `_row_index`, `_source_table`, `identity_key_status`, `mapping_id`, `standard` and others | with a made-up `name` and the IRIs, they are all of the added values on CSV and JSON | leave them out of the view, so questions and agents do not see them either | C1 |
| 6 | Every resolver compares names only, or a name with one description | on DBLP-ACM even the exact control joins 3% of the papers to another one, because different papers share a title, such as "Book review column" | compare the fields that both sources have, such as the year and the authors | E1 |
| 7 | `semantic_table_mapper` turns identifiers and months with leading zeros into numbers | on PubMed, `NlmUniqueID` lost its zeros in all ten articles | keep such a value as text | C1 |
| 8 | Every resolver compares every pair of records, in Python | 9 seconds for 488 records with `embedding_resolver`; the time grows with the square of the records | the same blocking step as in 4 | E1 |
| 9 | The Transformers provider stays on the processor unless told otherwise, although every other model of the library uses the graphics processor | more than a second per question in a trial, against 0.19 seconds | use the same choice of device | M1 |
| 10 | Ladybug's adapter sends one statement per node and per edge | 20 seconds for 10,000 edges, against 0.14 seconds with its bulk import | write in batches, or through the bulk path | S1 |
| 11 | Ladybug's bulk import cannot load a graph a second time: it stops at the first key it already has | every repeated load failed | make a repeated load leave one copy, as the other adapters do | S1 |

### What the fixes changed (2026-12-23)

- **Measured on development data,** each technique against its earlier self on the same items (`make bench-compare`). The intervals and p-values are in the `changes.md` of each run in [`reports/benchmarks/`](../reports/benchmarks/README.md).
- **Whether they hold on new data** is a different question, answered by [the test runs of version 2](#the-test-runs-of-version-2-2026-12-23).

| # | What was done | Before → after |
|---|---|---|
| 1 | Qwen3's own prompt was removed, so every model gets the plain one. Fourteen versions were tried; none kept both abilities, and the plain prompt was the best on average | no type fits: 5% → 81% right with `qwen3:1.7b`, 70% → 82% with `qwen3:8b`. A type fits: 73% → 61% and 73% → 67%, the price of it. `qwen3_4b_mlx` went from 51% to 38% when none fits, on too few questions to be sure |
| 2 | Names with contradicting numbers stay apart, and two groups join only when half of their pairs match (`entity_resolution/pairs.py`) | products of Abt-Buy joined to another one: `rapidfuzz_resolver` 14.8% → 3.2%, `embedding_resolver` 36.4% → 6.8%, with no loss of B³ F1 |
| 3 | The log loader reads the HDFS layout | values kept: 20% → 100%. Value F1 of `direct_table_mapper`: 10.9 → 62.7; the rest are values the loader adds on purpose, such as the message's template |
| 4 | The cross-encoder scores only pairs that share rare words, reads names only, and warns when pairs are left out | B³ F1: Abt-Buy 67.8 → 78.5, Amazon-Google 79.5 → 82.9, DBLP-ACM 69.5 → 98.6, DBLP-Scholar 74.9 → 91.5 |
| 5 | The view hides the rest of the pipeline's own fields | value F1 on CSV: `direct_table_mapper` 77.0 → 94.4. On SEC facts: `jsonpath_mapper` 61.9 → 96.3 |
| 6 | A new resolver, `probabilistic_resolver`, compares every field and learns without labels how much each one counts | best of all on both sets of papers: B³ F1 99.8 and 97.2, with no paper joined to another one. On products, which share only a price and a maker, it joins little (68.6 and 84.2) |
| 7 | A column with leading zeros stays text | value F1 of `semantic_table_mapper` on PubMed: 97.1 → 100.0 |
| 8 | Similarities are computed as one matrix instead of pair by pair | `embedding_resolver` on 488 records: 9 seconds → 0.5 |
| 9 | The Transformers provider uses the graphics processor by itself | the setting that version 1 of M1 needed is gone |
| 10 | Ladybug's adapter writes in batches, in a form its planner handles well | 10,000 edges: 20 seconds → 0.23. 100,000 edges, which was not tried before: 2.6 seconds |
| 11 | Ladybug's bulk import merges when the store already holds something | repeated loads that work: 0 of 6 → 6 of 6. A graph loaded twice is laid out differently: at 100,000 edges, finding the most linked nodes went from 6 to 12 milliseconds and two steps from 5.8 to 2.2 |

Three things came up on the way:

- **A rule that rewarded doing nothing.** Version 1 of E1 could name a resolver that joined almost nothing, and it did. In version 2, leaving the records alone is the control, so a resolver has to beat it.
- **No resolver is safe on products yet.** On Abt-Buy and Amazon-Google the ones that find many matches still joined 1% to 7% of the products to another one, and [more on the larger test data](#the-test-runs-of-version-2-2026-12-23).
- **One prompt may have the same fault as number 1.** The `relation_type` prompt for Qwen3 also dropped the reminder that nothing may fit. It keeps an example of it, and no gold answers are on disk to measure it with, so it is unchanged.

### The test runs of version 2 (2026-12-23)

- **These are the conclusions about today's code,** except for the resolvers, which have [a newer run](#the-test-run-of-e1-version-3-2026-12-23). The specs, with their hypotheses, were committed before the runs, and each used its test split once.
- **Before and after:** the `changes.md` of each run sets every technique against itself in version 1, on the same test items.

| Benchmark | Conclusion |
|---|---|
| [`c1_records`](../reports/benchmarks/c1_records/README.md) | Every mapper keeps all the values of all four files. On CSV, JSON and the log the simplest one, `direct_table_mapper`, is as faithful as any and is named (value F1 94.4, 96.3 and 62.8). On PubMed's XML `semantic_table_mapper` is best, with 100.0 against 99.4 |
| [`e1_matching`](../reports/benchmarks/e1_matching/README.md) | `probabilistic_resolver` is best on DBLP-ACM: B³ F1 98.9, with 0.3% of the papers joined to another one. On the other three datasets no resolver stays surely below 1% and beats leaving the records alone. It comes closest on DBLP-Scholar: 90.7 against 76.1, with 1.2% wrongly joined |
| [`s1_stores`](../reports/benchmarks/s1_stores/README.md) | NetworkX, plain dictionaries in the same process, is fastest at eleven of the twelve requests. The twelfth is finding the most linked nodes among 100,000 edges: 12.5 milliseconds in Ladybug, against 26.8 in NetworkX and 37.6 in Neo4j. Of the databases, Ladybug's bulk import loads that graph fastest: 0.7 seconds, against 2.7 with its adapter and 4.6 in Neo4j |
| [`m1_entity_type`](../reports/benchmarks/m1_entity_type/README.md) | When none of the types fits, `qwen3:1.7b` in MLX is best: right 93.2% of the time, against 81.2% to 86.0% for the same model elsewhere and for `qwen3:8b`, and 29.0% to 45.0% for the rest. When one fits, the same MLX model is the worst (50.2%), and no difference was detected between the four best, all at 76.5% to 78.8%: the three Llama entries and `qwen3_4b_mlx`. No model is good at both. `qwen3:8b` comes closest, with 72.5% and 83.5% |

Did the fixes hold?

| Fix | On the test data, version 1 → version 2 | Holds |
|---|---|---|
| Reading the HDFS log | values kept: 19% → 100%, by every mapper | yes |
| Hiding the pipeline's own fields | value F1 of `direct_table_mapper`: 77.2 → 94.4 on CSV, 84.0 → 96.3 on SEC facts | yes |
| Keeping leading zeros | value F1 of `semantic_table_mapper` on PubMed: 97.2 → 100.0 | yes |
| Rules against wrong merges | products joined to another one. Abt-Buy: `rapidfuzz_resolver` 38.0% → 12.0%, `embedding_resolver` 57.9% → 19.8%. Amazon-Google: 36.6% → 23.1% and 35.1% → 24.8%. `embedding_resolver` lost 1.2 points of B³ F1 on DBLP-Scholar | partly: a third of what it was on one set of products, two thirds on the other, and far above the limit on both |
| Likely pairs for the cross-encoder | B³ F1: 67.9 → 77.6, 79.3 → 81.3, 68.9 → 98.2 and 76.2 → 91.5 on the four datasets. Joined to another one: 0% → 9.4%, 19.0%, 5.1% and 9.2% | partly: it now finds matches, and wrong ones with them |
| Comparing every field | `probabilistic_resolver` is under the limit on DBLP-ACM, and just over it on DBLP-Scholar | on one of two sets of papers |
| Writing in batches | 10,000 edges with Ladybug's adapter: 24.0 seconds → 0.24 | yes |
| Merging on a repeated bulk import | repeated loads that work: 0 of 20 → 20 of 20 | yes |
| The plain prompt for Qwen3 | right when no type fits: `qwen3:1.7b` 7.0% → 81.2% in Ollama and 30.8% → 93.2% in MLX, `qwen3:8b` 74.0% → 83.5%. When one fits: 77.5% → 68.2%, 76.5% → 50.2% and 77.5% → 72.5%. `qwen3_4b_mlx` lost when none fits, 51.0% → 29.0% | partly: a large gain on one question at a price on the other, and a loss for one model |

How the fourteen hypotheses came out:

| Benchmark | Held | Did not hold |
|---|---|---|
| C1 | all three | |
| E1 | H2 (products are not solved) and H3 (fewer than half as many wrong merges as before) | H1: the new resolver stays below 1% on one set of papers, not on both |
| S1 | all four | |
| M1 | all four: `qwen3:8b` beats every Llama model when none fits, the smallest Llama model is as good as the best 8B model when one does, the provider changes the answers, and the best small model differs by question | |

**The main lesson is about size.** Those resolvers that find many matches joined 9% to 25% of the products to another one, against 1% to 7% on development data. The test split has 800 or 1,000 entities per dataset, the development split 250, and more records mean more look-alikes. Smaller samples of the development data point the same way: with 60, 125 and 250 entities of Amazon-Google, `rapidfuzz_resolver` joined 0.8%, 1.6% and 4.0% of them wrongly, and its share rose on the other three datasets too. `probabilistic_resolver` showed no steady rise. A threshold that is safe on a small sample may not be safe on a larger one. [What the source of a record says](#what-the-source-of-a-record-says-2026-12-23) is the answer to this.

### What the source of a record says (2026-12-23)

The question was how thresholds should follow the number of records. The answer is that they are the wrong tool: what keeps look-alikes apart is knowing whether a source lists each thing once. Everything in this section was measured on development data, which has 1,000 things per dataset now (Abt-Buy has 250, as almost nothing else is left beside its test split).

What was tried:

| Tried | What it showed | Used |
|---|---|---|
| Stricter thresholds alone | on Amazon-Google, each one that kept wrong joins below 1% left a resolver within a point of joining nothing at all (B³ F1 79.1) | no |
| Choosing the threshold from the look-alikes inside one source | on products it saw far more wrong joins than there were, such as 14% instead of 3% for `embedding_resolver`, and in Google Scholar it saw almost none of them | no |
| Never joining two records of a source that lists each thing once | with 1,000 things of Amazon-Google or DBLP-ACM it cut the wrong joins of the three similarity resolvers by half or more, and B³ F1 rose | yes |
| Joining neither of two that are about equally like a third | most of the wrong joins left on DBLP-ACM went away | yes |
| Telling `probabilistic_resolver` which pairs are known to differ | on Amazon-Google it had taken 22% of the compared pairs for matches, where 12% are; now 14%. A probability of 0.95 is enough, where 0.999 was needed | yes |

- **A source shows whether it repeats things.** In seven of the eight sources 0% to 4% of the records share their name with another one of the same source, and in Google Scholar 14% to 17%, whether there are 250 records or 4,000. The line is drawn at 8%.
- **How to use it:** [the same thing in two tables](construction.md#the-same-thing-in-two-tables).

Things joined to another one, before → after:

| Resolver | Abt-Buy | Amazon-Google | DBLP-ACM | DBLP-Scholar |
|---|---|---|---|---|
| `rapidfuzz_resolver` | 3.2% → 0.8% | 20.5% → 6.4% | 6.3% → 0.2% | 8.8% → 8.4% |
| `embedding_resolver` | 6.8% → 0% | 21.6% → 2.8% | 6.8% → 0% | 4.8% → 4.4% |
| `cross_encoder_resolver` | 0.8% → 0% | 15.5% → 5.0% | 7.0% → 0% | 7.8% → 7.4% |
| `probabilistic_resolver` | 0% → 0% | 14.3% → 2.2% | 0.6% → 0.2% | 2.7% → 2.5% |

B³ F1, before → after:

| Resolver | Abt-Buy | Amazon-Google | DBLP-ACM | DBLP-Scholar |
|---|---|---|---|---|
| `rapidfuzz_resolver` | 73.9 → 73.8 | 86.4 → 87.7 | 98.1 → 99.3 | 95.6 → 95.5 |
| `embedding_resolver` | 69.6 → 69.9 | 85.1 → 87.2 | 95.8 → 97.1 | 93.9 → 93.6 |
| `cross_encoder_resolver` | 78.5 → 78.4 | 81.7 → 83.2 | 97.5 → 98.8 | 91.0 → 90.9 |
| `probabilistic_resolver` | 68.6 → 80.3 | 85.3 → 82.7 | 98.2 → 99.7 | 91.4 → 96.9 |

- **Before** is the same code with `one_per_source: false`; **after** is [the development run of version 3](../reports/benchmarks/e1_matching/README.md).
- **One loss:** `probabilistic_resolver` gave up about 2.5 points on Amazon-Google, the price of joining 2.2% wrongly instead of 14.3%.
- **More records still mean more wrong joins,** only far fewer: with 125, 250, 500 and 1,000 things of Amazon-Google, `embedding_resolver` joined 6.4%, 6.4%, 14.3% and 21.4% of them wrongly before, and 0.5%, 0.5%, 1.4% and 3.4% now (averages of two or three samples).
- **The labels have gaps, so 1% is close to what can be measured.** All 11 groups that `probabilistic_resolver` still joins wrongly on Amazon-Google read as the same product, such as "season ticket football 2003" in both shops, and so do about half of the 12 on DBLP-Scholar. The limit stays at 1% all the same: a rule that is relaxed after seeing the results is no rule.

### The test run of E1 version 3 (2026-12-23)

- **This is the conclusion about today's resolvers.** The spec, with its hypotheses, was committed before the run, and the test items are those of version 2.
- **The result:** the source rule holds on new data. `probabilistic_resolver` is best on DBLP-ACM, with B³ F1 99.8 and no paper wrongly joined. On the other three datasets no resolver stays surely below 1%, so [the rule](../reports/benchmarks/e1_matching/README.md) still names leaving the records alone.

Things joined to another one on the test data, version 2 → version 3:

| Resolver | Abt-Buy | Amazon-Google | DBLP-ACM | DBLP-Scholar |
|---|---|---|---|---|
| `rapidfuzz_resolver` | 12.0% → 1.1% | 23.1% → 9.4% | 5.0% → 0% | 10.5% → 9.2% |
| `embedding_resolver` | 19.8% → 1.4% | 24.8% → 5.6% | 5.3% → 0% | 6.4% → 5.5% |
| `cross_encoder_resolver` | 9.4% → 1.8% | 19.0% → 8.0% | 5.1% → 0% | 9.2% → 8.3% |
| `probabilistic_resolver` | 0% → 1.1% | 7.1% → 1.8% | 0.3% → 0% | 1.2% → 2.4% |

B³ F1, version 2 → version 3:

| Resolver | Abt-Buy | Amazon-Google | DBLP-ACM | DBLP-Scholar |
|---|---|---|---|---|
| `rapidfuzz_resolver` | 71.6 → 72.6 | 85.0 → 86.6 | 98.5 → 99.5 | 95.5 → 95.5 |
| `embedding_resolver` | 68.3 → 70.3 | 83.6 → 86.2 | 96.6 → 97.6 | 93.4 → 93.1 |
| `cross_encoder_resolver` | 77.6 → 78.1 | 81.3 → 82.7 | 98.2 → 99.2 | 91.5 → 91.3 |
| `probabilistic_resolver` | 67.9 → 71.4 | 82.4 → 81.8 | 98.9 → 99.8 | 90.7 → 97.0 |

How the four hypotheses came out:

| Hypothesis | Holds | Why |
|---|---|---|
| H1: `probabilistic_resolver` is surely below 1% on Abt-Buy and on DBLP-ACM, and beats leaving the records alone | no | it holds on DBLP-ACM. On Abt-Buy it beats leaving them alone, but joins 1.1% wrongly, with an interval from 0.6% to 2.1% |
| H2: where each source lists a thing once, the other three join fewer than half as many things wrongly as before, and none loses more than 2 points | yes | in all nine cases, and each of them gained 0.5 to 2.6 points |
| H3: on Amazon-Google `probabilistic_resolver` is below 3%, but not surely below 1% | yes | 1.8%, with an interval from 1.1% to 2.8%. That gaps in the labels explain it was only seen on development data |
| H4: on DBLP-Scholar `probabilistic_resolver` gains at least 3 points, the other three change by less than 1, and none stays surely below 1% | yes | it gained 6.2 points, and the others changed by 0.3 at most |

- **Smaller than on development data:** on Abt-Buy `probabilistic_resolver` gained 3.5 points, not 11.7. The development split has 250 things there and the test split 800, so size matters still.
- **A price on Scholar:** the 6.2 points came with twice as many papers joined to another one, 2.4% instead of 1.2%.
- **The wrong joins of the test data were not read,** so that the same items can judge the next version.

### The pairs left open (2026-12-23)

- **What is left open:** `probabilistic_resolver` joins a pair only when it is close to certain. On the 250 products of Abt-Buy, 124 more pairs could be the same thing, and 112 of them are.
- **What was tried:** three ways to settle such pairs: ask a local language model, join them from a lower probability on, or let somebody who knows the records answer.
- **What was kept:** the questions. A resolver now lists its open pairs, the likeliest first, and [follows the answers](construction.md#pairs-that-stay-open). Everything in this section was measured on development data; [the test run](#the-test-run-of-e1-version-4-2026-12-23) comes next.

B³ F1, with the share of things joined to another one in brackets:

| Dataset | As it is | Asking `qwen3_4b_mlx` | Joining from 0.5 on | 100 answers from the labels |
|---|---|---|---|---|
| Abt-Buy | 80.3 (0%) | 92.6 (0%) | 92.9 (0%) | 92.1 (0%) |
| Amazon-Google | 82.7 (2.2%) | 90.3 (8.0%) | 90.2 (7.2%) | 85.8 (2.0%) |
| DBLP-ACM | 99.7 (0.2%) | 99.8 (0.4%) | 99.7 (0.4%) | 99.9 (0.2%) |
| DBLP-Scholar | 96.9 (2.5%) | 97.2 (4.1%) | 97.5 (4.6%) | 97.7 (2.5%) |

Why no language model was built in:

- **It adds nothing to the probability.** It scores like the lower threshold, which costs nothing, while the model takes a third of a second for each pair.
- **Its noes about products are mostly wrong.** Of the best matches it turned down, all 16 on Abt-Buy and 77 of 107 on Amazon-Google were true. On DBLP-Scholar most of its noes were right, but there the probability already says so.
- **A larger model did not help.** On the same 60 pairs of DBLP-Scholar, `qwen3:14b` found 5 of the 15 true ones and `qwen3_4b_mlx` found 8.

The models on the same 60 open pairs of each dataset, with the wording that did best of three for `qwen3_4b_mlx`:

| Model | Abt-Buy, 55 of 60 true: yeses that are right | Amazon-Google, 41 of 60 true: yeses that are right |
|---|---|---|
| `Qwen3-4B-Instruct-2507`, 4-bit | 45 of 46 | 29 of 33 |
| `Qwen3-1.7B`, 4-bit | 50 of 52 | 35 of 47 |
| `qwen3:8b` | 35 of 36 | 20 of 23 |
| `qwen3:14b`, 16-bit | not run | 27 of 31 |
| `llama3.1:8b` | 55 of 59 | 40 of 54 |
| `Llama-3.2-3B`, 4-bit | 9 of 9 | 4 of 5 |

- **The labels of Amazon-Google are part of the problem.** Of the 55 yeses of `qwen3_4b_mlx` that count as wrong, 40 were read. By that reading, well over half name the same product on both sides, such as "jeopardy! deluxe" by Encore.
- **The threshold stays at 0.95.** Joining from 0.5 on finds far more products, but it joins about three times as many things wrongly on Amazon-Google, and almost twice as many on DBLP-Scholar. Whoever prefers that sets `listed_threshold`.

### The test run of E1 version 4 (2026-12-23)

- **All four hypotheses hold.** The spec was committed before the run. The seven entries of version 3 scored exactly the same again, so only the open pairs make the difference.
- **100 answers help wherever pairs are open,** and add no wrong join. The answers come from the labels, so a person who makes mistakes will gain less.
- **Joining from 0.5 on finds the most** on Abt-Buy and Amazon-Google, but on Amazon-Google it joins six times as many products wrongly. So 0.95 stays the default.

B³ F1 on the test data, with the share of things joined to another one in brackets:

| Dataset | `probabilistic_resolver` | Joining from 0.5 on | 100 answers from the labels |
|---|---|---|---|
| Abt-Buy | 71.4 (1.1%) | 87.9 (2.4%) | 76.2 (0.9%) |
| Amazon-Google | 81.8 (1.8%) | 88.7 (11.0%) | 84.7 (1.8%) |
| DBLP-ACM | 99.8 (0%) | 99.9 (0%) | 100.0 (0%) |
| DBLP-Scholar | 97.0 (2.4%) | 97.8 (3.8%) | 97.6 (2.4%) |

| Hypothesis | Holds | Why |
|---|---|---|
| H1: on the two product datasets, 100 answers add at least 2 points, and wrong joins do not rise | yes | 4.8 and 2.9 points. Wrong joins fell from 9 to 7 of 800 on Abt-Buy and stayed at 18 of 1,000 on Amazon-Google |
| H2: there, joining from 0.5 on adds more than the answers do, but at least doubles the wrong joins on Amazon-Google | yes | 16.5 and 6.8 points, and 110 products joined wrongly instead of 18 |
| H3: on DBLP-ACM, both stay within 1 point of `probabilistic_resolver` | yes | 0.1 and 0.2 points |
| H4: on DBLP-Scholar, joining from 0.5 on raises wrong joins by at least 1 point for less than 1 point of B³ F1, and answers do not raise them | yes | 1.4 points more wrong joins for 0.8 points. With answers they stayed at 24 of 1,000 |

- **100 answers go less far with more records:** they added 11.8 points on the 250 products of the development split of Abt-Buy, and 4.8 on the 800 of the test split.
- **The limit of 1% still names one resolver only on DBLP-ACM.** It names `probabilistic_resolver` there, because the two new entries are no more than equal to it.

### A type that is not on the list (2026-12-23)

When no type fits, a model may say so in its own way: it names the type that is missing, such as "Person", although it may only choose between places and organisations. Until now that counted as no answer.

- **What changed:** if the model still names an unlisted type after it was asked a second time, the answer is read as "none of these", and the name is kept.
- **What stays the same in a graph:** a mention without an allowed type was left out before, and it still is. New is `types_not_allowed` in the batch, which counts the types a model asked for: the first candidates when a schema is extended.
- **What it means for the benchmark:** the score now says what the library does. A model that understood the question is no longer marked as if it had not answered.

Right answers when no type fits, on 200 development sentences that no run had used:

| Model | Before | Now | Read as "none of these" |
|---|---:|---:|---:|
| `qwen3_4b_mlx` | 30.5% | 75.0% | 89 |
| `llama3.1_8b` | 36.0% | 50.0% | 28 |
| `llama3.2_3b` | 39.0% | 41.5% | 5 |
| `llama3.2_3b_mlx` | 44.5% | 46.5% | 4 |
| `qwen3_8b` | 85.0% | 85.0% | 0 |
| `qwen3_1.7b` | 82.0% | 82.0% | 0 |
| `qwen3_1.7b_mlx` | 94.5% | 94.5% | 0 |

- **The names are the right ones.** 115 of these 126 answers name exactly the type that had been taken off the list.
- **When a type does fit, no score can fall,** because such an answer was already counted as wrong. It happened 7 times in 1,400, and none of the seven was another word for the right type: "Work of Art" for an organisation, or "Species" for a place. So a list of synonyms would have gained nothing here.
- **The second question stays.** Reading the first off-list answer as "none" would have made 4 more of the 2,800 answers right and 1 more wrong, which is too little to tell the two apart.

The benchmark's own development run, on the 100 sentences that version 2 was run on, says the same:

| Model | Version 2 | Version 3 | Difference, with its 95% interval |
|---|---:|---:|---|
| `qwen3_4b_mlx` | 38.0% | 68.0% | 🟢 +30.0 [+21.0, +39.0] |
| `llama3.1_8b` | 34.0% | 49.0% | 🟢 +15.0 [+9.0, +22.0] |
| `llama3.2_3b` | 43.0% | 44.0% | 🟡 +1.0 [0.0, +3.0] |

- **Nothing else moved:** the other five models scored the same when no type fits, and all eight did when one does. No answer that was right became wrong.
- **Two replies are still no answer.** Both repeat the mention itself ("City", "Compilation"), which does not say whether a type was meant.
- **`qwen3_4b_mlx` now does well at both kinds of question:** on the 200 sentences it is right 80.0% of the time when a type fits and 75.0% when none does. `qwen3_8b` has 73.5% and 85.0%, and every Llama model stays at 50.0% or less when no type fits.

### The test run of M1 version 3 (2026-12-23)

- **All four hypotheses hold,** on 400 test sentences that no version had used. The spec was committed before the run.
- **The change is worth 33.8 points to `qwen3_4b_mlx`** when no type fits, and 14.0 to `llama3.1_8b`. Both columns below read the same replies, once the old way and once the new.
- **It does not make any model the best at both.** `qwen3_4b_mlx` is among the best when a type fits, but 13 points behind `qwen3_8b` when none does.

Right answers on the test data:

| Model | A type fits | None fits, read the old way | None fits, version 3 |
|---|---:|---:|---:|
| `llama3.1_8b` | 74.2% | 37.0% | 51.0% |
| `llama3.2_3b` | 73.0% | 41.2% | 43.5% |
| `qwen3_4b_mlx` | 72.8% | 34.8% | 68.5% |
| `llama3.2_3b_mlx` | 69.5% | 48.0% | 49.5% |
| `qwen3_8b` | 68.0% | 81.5% | 81.5% |
| `qwen3_1.7b` | 61.3% | 80.5% | 80.8% |
| `qwen3_1.7b_transformers` | 56.8% | 85.0% | 85.0% |
| `qwen3_1.7b_mlx` | 50.7% | 94.0% | 94.0% |

| Hypothesis | Holds | Why |
|---|---|---|
| H1: when none fits, Qwen3-4B is more accurate than every Llama model | yes | by 17.5, 19.0 and 25.0 points, each significant |
| H2: when a type fits, no model is more accurate than Qwen3-4B after Holm correction | yes | the best is 1.5 points ahead, which is too close to call |
| H3: Qwen3-1.7B in MLX stays the most accurate when none fits and the least accurate when one does | yes | 94.0% and 50.7%, significantly ahead of all others and behind all others |
| H4: fewer than 1% of the replies of every model are no answer | yes | at most 3 of 400, all from `qwen3_1.7b_transformers` |

- **The names are again the right ones.** 182 of 207 off-list answers name exactly the type that had been taken off the list. When a type did fit, it happened 14 times in 3,200, and never as another word for the right type.
- **What still goes wrong is picking a type that does not fit.** When none does, the Llama models still pick one about half of the time, and `qwen3_4b_mlx` in 126 of 400.
- **Which model to use depends on your texts.** If your list of types covers nearly everything, `llama3.2_3b`, `qwen3_4b_mlx` and `llama3.1_8b` lead, with no difference detected between them. If many things have no type on it, `qwen3_8b` is the safer choice: 68.0% and 81.5%.
- **Version 2 is not the "before" here.** It ran on other sentences, and those were easier when a type fits: the same `qwen3_1.7b` got 68.2% there and 61.3% here.

### Does a graph help to answer? (2026-12-23)

This prepares benchmark [Q1](benchmarks.md#q1-does-a-knowledge-graph-help-an-llm-answer) on development questions. The conclusion comes from [the test run of version 2](#the-test-run-of-q1-version-2-2026-12-24); [the first test run was not valid](#the-first-test-run-of-q1-was-not-valid-2026-12-24).

- **The questions:** 2WikiMultiHopQA has 12,576 questions about Wikipedia texts. Every one needs more than one text, such as "Who is the spouse of the director of film Confidentially Connie?".
- **The comparison:** one model answers every question. What changes is what it reads: nothing, the passages closest in meaning (the control), or what was found through a graph. All may fill the same 500 tokens.
- **Two graphs:** one is built from the texts by `gliner_relation_extractor`. The other is made of the dataset's own facts, which no extractor would get all right, so it shows what a graph can do at best.

Preparing it found three faults in the library. Each is fixed, with a test that failed before:

| # | Fault | What it did | Before → after |
|---|---|---|---|
| 12 | `knowledge_view` lost the names of entities that a relation extractor found: the search index called them "canonical_entity_bca1…" | a question never matched the name of anything in such a graph, with any of the six relation extractors | evidence found through the graph built from texts, for 40 questions: 1% → 77% |
| 13 | the same view showed where a name stands in its text (`start`, `end`, `surface_form`) as if it were knowledge | 5,883 of the 8,935 facts in that graph were such numbers. It is counted together with fault 12 | 8,935 → 3,052 facts |
| 14 | `rebel_relation_extractor` ran several facts about one subject together into one | REBEL writes a subject once and then all its facts, so most of them were lost | gold facts found in 24 paragraphs: 2 → 13 |

What was chosen on development questions, and why:

| Choice | Tried | Chosen, because |
|---|---|---|
| The model that answers | five models on 24 questions. F1 from plain passages: `llama3.1:8b` 0.37, `llama3.2:3b` 0.35, `qwen3_4b_mlx` 0.26, `qwen3:8b` 0.18, `qwen3:1.7b` 0.05 | `llama3.1:8b`, the best at reading plain passages. Choosing by how much a graph helps a model would have favoured the graph |
| The encoder | three on 100 questions. Evidence found by the passage search: `bge-m3` 65%, `bge-small-en-v1.5` 62%, the library's default 58% | `bge-m3`, for the same reason: the control should be strong |
| The extractor | on 24 paragraphs that hold a gold fact: `gliner_relation_extractor` found 18, `rebel_relation_extractor` 13 | `gliner_relation_extractor`, which is new. It has to be told which relations to look for |
| One decision or four | answers differ so much from question to question that 100 questions of a kind would only show a difference of about 14 points | one decision over all four kinds, with 600 questions, which can show about 6 points |

[The development run](../reports/benchmarks/q1_graph_answers/2026-12-23_dev/report.md), on 40 questions. It shows that the benchmark works, and it is far too small for a conclusion:

| What the model reads | Technique | Answer F1 | Evidence found | Tokens |
|---|---|---:|---:|---:|
| the dataset's own facts | `gold_graph_neighbourhood` | 74.8 | 86% | 358 |
| the graph built from the texts | `text_graph_pagerank` | 42.6 | 76% | 496 |
| the graph built from the texts | `text_graph_neighbourhood` | 37.9 | 77% | 472 |
| the closest passages, the control | `passages` | 35.4 | 70% | 472 |
| the graph built from the texts, and passages by meaning and by words | `text_graph_hybrid` | 34.7 | 74% | 492 |
| passages by meaning and by words | `passages_and_words` | 28.5 | 62% | 470 |
| nothing | `model_alone` | 15.6 | – | 0 |

- **A graph can help:** with the right facts in it, the model answers twice as well from fewer tokens. This is the only difference that 40 questions can show (+39 points, with a 95% interval of +25 to +55).
- **Whether the graph we can build helps is open.** Its searches are 1 point behind to 7 points ahead of the plain passages, with intervals about 30 points wide.
- **The model often gives up.** From plain passages it says for 16 of the 40 questions that the text does not hold the answer.

### The first test run of Q1 was not valid (2026-12-24)

[The test run of version 1](../reports/benchmarks/q1_graph_answers/2026-12-24_test/report.md) answered all 600 questions and reported no failure. Its numbers must not be used:

1. **Two models shared the graphics chip.** The one that answers held 22 GB of its memory, and the encoder 6 GB.
2. **Its memory ran full** when another program on the computer used the chip too.
3. **The system left calculations out.** It printed a line about each, and no error reached Python.
4. **The search went on with wrong vectors,** and the harness recorded the answers as if nothing had happened.

| What was checked | Result |
|---|---|
| The log of the run | the line "Insufficient Memory" 70 times, all while the first technique, `passages`, was answering |
| The same search again, with nothing else on the chip | other passages for 193 of the 600 questions. They hold 61% of the evidence, and the run had found 39% |
| Who was hurt | every technique that searches by meaning, because each question is encoded once for all. `passages` is the control and has nothing else to search by, so the graphs probably looked better than they are |
| The answers of the model in Ollama | not affected: 4,175 replies, none of them an error |
| The logs of the twelve earlier test runs | the line is in none of them |

What was changed, each with a test that failed before:

| # | Fault | Now |
|---|---|---|
| 15 | the harness did not notice that the graphics chip had left out calculations | it reads along with what the system prints, stops the run and records nothing |
| 16 | questions were encoded one by one, beside the model that answers | all are encoded together before the first one is asked |
| 17 | a run that measured wrongly could not be told from a sound one | a `not_valid.txt` in its folder says why. The run stays listed, and counts nowhere |

- **Version 2** has the same hypotheses, techniques and rule. The model that answers gets a context window of 4,096 tokens instead of the 131,072 that Ollama had chosen, and so takes 5.3 GB of memory instead of 22 GB.
- **The changes alter no result by themselves:** on the 40 development questions, all seven techniques have [exactly the same F1 as before](../reports/benchmarks/q1_graph_answers/2026-12-24_dev/changes.md).
- **Other questions:** the test run of version 2 has 600 questions that version 1 did not use, because the numbers of version 1 have been seen.
- **Outside the benchmarks** nothing noticed such wrong vectors then. [The library does now](#the-library-notices-a-full-graphics-chip-2026-12-24).

### The test run of Q1, version 2 (2026-12-24)

- **A graph helps a lot when its facts are right,** and all four hypotheses hold. With the dataset's own facts the model scores almost twice as high as with plain passages, and reads fewer tokens.
- **The graph we can build helps a little, and only with one search.** `pagerank_retriever` is 5.1 points ahead of plain passages, which is just significant. The other two searches through the same graph make no real difference.
- **What holds the graph back is how well it is built,** more than how it is searched.

[600 questions](../reports/benchmarks/q1_graph_answers/2026-12-24_test_2/report.md) that no version had used. The spec was committed before the run:

| What the model reads | Technique | Answer F1 | Against plain passages | Evidence found | Tokens |
|---|---|---:|---|---:|---:|
| the dataset's own facts, which nobody has in practice | `gold_graph_neighbourhood` | 64.9 | 🟢 +29.7 [25.5, 33.9] | 84% | 347 |
| **the graph built from the texts** | **`text_graph_pagerank`** | **40.4** | 🟢 **+5.1** [1.1, 9.0] | 66% | 497 |
| the graph built from the texts | `text_graph_neighbourhood` | 35.8 | ⚪ +0.6 [−3.2, 4.3] | 62% | 484 |
| the closest passages, the control | `passages` | 35.2 | – | 61% | 466 |
| the graph built from the texts, and passages by meaning and by words | `text_graph_hybrid` | 34.1 | ⚪ −1.1 [−4.6, 2.4] | 65% | 497 |
| passages by meaning and by words | `passages_and_words` | 31.9 | 🟡 −3.3 [−6.4, −0.4] | 60% | 471 |
| nothing | `model_alone` | 20.3 | 🔴 −14.9 [−19.0, −11.0] | – | 0 |

🟢 better · 🔴 worse · ⚪ no real difference (inside ±5 points) · 🟡 too close to call. In brackets, the 95% interval of the difference.

| Hypothesis | Holds | Why |
|---|---|---|
| H1: a graph of the dataset's own facts beats the closest passages | yes | by 29.7 points |
| H2: at least one search through the graph built from the texts beats them | yes, just | `text_graph_pagerank`, by 5.1 points. Its p-value after Holm is 0.046, and the limit is 0.05 |
| H3: the gain with the dataset's own facts is at least twice the best gain with the graph built from the texts | yes | 29.7 against 5.1 points, almost six times as much |
| H4: the model alone does worse than with the closest passages | yes | by 14.9 points |

By kind of question, which describes this run and is no conclusion, because 150 questions of a kind are too few:

| Kind of question | Example of what it takes | Plain passages | `text_graph_pagerank` | The dataset's own facts |
|---|---|---:|---:|---:|
| compositional | the birthplace of the director of a film | 9.1 | 16.0 | 63.8 |
| inference | a grandfather, from two facts about parents | 25.2 | 28.8 | 40.7 |
| comparison | which of two people was born first | 81.5 | 73.2 | 91.0 |
| bridge and comparison | which of two films has the older director | 25.0 | 43.5 | 64.3 |

- **Where a graph seems to help:** with questions that go through something they do not name. Most of the gain comes from questions that do this twice, for two films and their directors. Where the question names everything, as in a plain comparison, passages did at least as well.
- **What it costs:** building the graph took 9.6 minutes for about 4,000 paragraphs, and the passages alone were ready in 1.3 minutes. A question takes about as long either way (1.4 to 1.7 seconds).
- **Finding the evidence is most of the work.** From plain passages the model scores 74 when all the evidence was found and 18 when some was missing.
- **The run was checked before its numbers were read:** no calculation was left out, and the search by itself finds the same evidence for all 600 questions. In the invalid run `text_graph_pagerank` had seemed 19.3 points ahead instead of 5.1.

### The library notices a full graphics chip (2026-12-24)

- **Searching by meaning on a Mac is safe again.** When the chip leaves out a calculation, the library notices, says so, and does that batch again on the CPU. The caller gets the right numbers, only later.
- **It covers every search model,** the encoders and the cross-encoders, because both come from one loader each.
- **Nothing else changes.** On 1,787 paragraphs and 894 pairs the numbers are exactly the same as before, and there was no false alarm.

How a batch is checked:

1. **While a model loads,** the CPU works out the answers to eight known texts.
2. **Every batch on the chip carries two of them.** When they come back right, the batch counts.
3. **When they come back wrong,** the batch is done again on the CPU, with a warning in the log.

It was tested on the real chip. A step of the model was left out at random, so that its result was memory nobody had written to:

| Model | Calls with a step left out | Wrong without the check | Wrong with it | Time for many long texts |
|---|---:|---:|---:|---|
| `all-MiniLM-L6-v2` | 572 | 423 | 0 | 5% more |
| `bge-m3` | 103 | 73 | 0 | 9% more |
| `stsb-roberta-base` | 177 | 167 | 0 | 6% more |
| `bge-reranker-v2-m3` | 96 | 82 | 0 | 9% more |

Two things that looked good enough and were not:

| First idea | What it missed | Now |
|---|---|---|
| the same known text in every batch | the memory can still hold its right answer from the batch before. This hid one wrong batch for each of the two models it was tried on | the two known texts change from batch to batch |
| known answers may be 1% off | a step whose loss moved the known scores by 0.6% and the others by up to 16% | 0.02%, which is still about ten times what the chip and the CPU normally differ by |

- **One text alone** takes 2 to 13 thousandths of a second longer, and `bge-m3` loads in 5 seconds instead of 3.
- **Models in half precision,** such as `Qwen3-Reranker-0.6B`, differ by up to 20% between the chip and the CPU anyway. For them only a large error is noticed.
- **Not covered:** the models that find entities and relations, and language models run by Transformers. The benchmarks stop for those too.
- **Not tried:** a chip whose memory is really full. Forcing that would have put the whole computer at risk, so the steps were left out one at a time instead.

### What comes next

| Order | Next | Why | Judged by |
|---|---|---|---|
| 1 | How few tokens are enough (T1) | it uses the questions and the task of Q1 with other budgets and formats, and Q1 is now answered | [T1](benchmarks.md#t1-token-optimisation-context-graphs) |
| 2 | A better graph from the same texts | with the right facts a graph gains almost six times as much as with the ones we extract, so this is where most is to be won | the evidence found, on the development questions of Q1, then a version 3 of it |

[The progress page](progress.md) follows every piece of work, this one included.

### What is left out, and why

| Left out | Why |
|---|---|
| Four of the five prompt tasks in M1 | their gold answers would come from Text2KGBench and WebNLG, which are not downloaded |
| Relational databases in C1 | the W3C mapping tests, their gold standard, are not downloaded beyond one case |
| `alias_table_resolver`, and linking to Wikidata or DBpedia, in E1 | the four datasets have no aliases, and linking needs a dataset of its own |
| `deepseek-r1:8b` in M1 | about 5 seconds per question, which would make the test run take over an hour |
| A graph of 1,000,000 edges, memory and disk use in S1 | to be added once loading is fast enough |

## 🙋 Decisions for you

| Decision | Options | Recommendation |
|---|---|---|
| Which public name stays (D12) | `construct_kg` or `convert` | `construct_kg`: it is the name in the README, the CLI and every guide. Done in Phase 0 as recommended; restoring `convert` would be a one-line alias |
| New dependencies | Docling (MIT), GLiNER2, GLiREL, Maverick, Oxigraph, Splink (installed but undeclared) | add each with the change that uses it, after checking its licence; none is added in Phase 0 |
| Downloads | models for the new variants and datasets for the benchmarks | each is asked for separately, with its name, source and size, before it is fetched |
| Order of work | Phase 0, then Phase 1 by benchmark, then Phase 2 | Phase 0 first, because every Phase 1 item touches the duplicated code. Phase 3 was added on 2026-12-22: measure first, then improve |

## 📚 Sources

- **Your research collection:** `catalog/taxonomy.yaml` (pitfalls and tests per capability) and `catalog/generated/backlog.json` (sources, trend, priority, order).

The survey (2024–2026):

- Extract, Define, Canonicalize (EMNLP 2024): <https://aclanthology.org/2024.emnlp-main.548/>
- Text2KGBench (ISWC 2023): <https://arxiv.org/abs/2308.02357>; ontology-aware multi-prompt construction: <https://journals.sagepub.com/doi/10.3233/SSW260009>
- GLiNER2 (EMNLP 2025 demos): <https://arxiv.org/abs/2507.18546>; GLiNER-Relex: <https://arxiv.org/pdf/2605.10108>
- Constraint tax for small models: <https://arxiv.org/pdf/2609.23742>; SLOT (EMNLP 2025 industry): <https://aclanthology.org/anthology-files/pdf/emnlp/2025.emnlp-industry.32.pdf>
- OpenSanctions Pairs: <https://arxiv.org/html/2603.11051>; LLMs for entity matching: <https://arxiv.org/html/2405.16884v3>; blocking for record linkage: <https://www.mdpi.com/1999-4893/18/11/723>
- Maverick coreference (ACL 2024): <https://aclanthology.org/2024.acl-long.722>
- ARTER entity linking: <https://arxiv.org/html/2510.20098v1>; ReFinED: <https://arxiv.org/pdf/2207.04108>; end-to-end linking evaluation: <https://arxiv.org/pdf/2305.14937>
- SemTab 2025 results: <https://ceur-ws.org/Vol-4144/om2025-SemTab-paper0.pdf>
- LLMs4OL 2025: <https://www.tib-op.org/ojs/index.php/ocp/article/view/2913>
- LLM repair of SHACL violations: <https://arxiv.org/html/2507.22419v1>; SHACL in the loop: <https://ceur-ws.org/Vol-4335/paper3.pdf>
- RDF 1.2 Concepts: <https://www.w3.org/TR/rdf12-concepts/>
- Graphiti / Zep temporal knowledge graph: <https://arxiv.org/pdf/2501.13956.pdf>
- When to use graphs in RAG (ICLR 2026): <https://arxiv.org/abs/2506.05690>, whose questions are the GraphRAG-Bench that [the benchmark plan](benchmarks.md#️-the-datasets) means; another benchmark also called GraphRAG-Bench: <https://arxiv.org/pdf/2506.02404>; LazyGraphRAG (Microsoft, vendor figures): <https://www.microsoft.com/en-us/research/blog/lazygraphrag/>; HippoRAG: <https://github.com/osu-nlp-group/hipporag>
- ULTRA: <https://arxiv.org/abs/2310.04562>; zero-shot leakage diagnostics: <https://arxiv.org/html/2606.18001>
- PDF parsers compared: <https://harningle.github.io/2025/06/11/pdf-parsers-a-benchmark.html>; olmOCR-bench write-up (third party): <https://www.marktechpost.com/2026/07/24/datalab-marker-v2-vs-mineru-docling-and-liteparse-benchmark-breakdown/>

<!-- pager -->

---

← [🚀 Progress](progress.md) · ↑ [🗺️ Plan](../catalog/generated/plan.md) · [📏 Benchmark plan](benchmarks.md) →

<!-- /pager -->
