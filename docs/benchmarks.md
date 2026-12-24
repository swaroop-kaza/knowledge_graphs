<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · **[🗺️ Plan](../catalog/generated/plan.md)** · [📖 Guide](README.md)

<!-- /nav -->

# 📏 Benchmark plan

The plan for measuring the library and drawing conclusions about knowledge-graph concepts and techniques.

| | |
|---|---|
| Starting point | nothing: on 2026-12-16 every earlier benchmark, result and conclusion was removed, and none of them counts |
| A conclusion is published | only after a benchmark written down on this page has run and its decision rule has been met |
| Run on its test split | `c2_entities`, the entity layer of [C2](#c2-text-to-graph), and the first parts of [C1](#c1-structured-and-semi-structured-data-to-graph), [E1](#e1-the-same-entity-across-sources), [M1](#m1-best-local-model-and-provider) and [S1](#s1-graph-stores), each at least twice: before and after the faults were fixed that version 1 found ([Phase 3](improvement-plan.md#-phase-3-measure-what-is-built)). [The progress page](progress.md#-the-questions) has the latest run of each. The results are in [`reports/benchmarks/`](../reports/benchmarks/README.md) |

- [The questions](#-the-questions)
- [From a question to a conclusion](#-from-a-question-to-a-conclusion)
- [Rules every benchmark follows](#-rules-every-benchmark-follows)
- [Statistics](#-statistics)
- [The harness](#-the-harness)
- [The benchmarks](#-the-benchmarks)
- [The datasets](#️-the-datasets)
- [Build and run order](#-build-and-run-order)
- [Where results and conclusions go](#-where-results-and-conclusions-go)

## ❓ The questions

- **One question** per benchmark.
- **"Research expects"** is the claim from the literature that the benchmark tests on this machine, so every result also says whether that claim held here.

| ID | Question | Research expects | The answer looks like |
|---|---|---|---|
| [C1](#c1-structured-and-semi-structured-data-to-graph) | Which technique turns each kind of structured data (tables, CSV, JSON, XML, logs) into the most faithful graph? | standard mappings (R2RML, RML, CSVW) are exact when the mapping is right; LLMs now lead table-to-KG matching (SemTab 2025) | the best technique per data type, or "tied, so use the simplest" |
| [C2](#c2-text-to-graph) | Which technique turns each kind of text into the most correct graph? | small specialised models (GLiNER) come close to large LLMs on entities; LLM extraction drifts from the schema and invents facts unless canonicalised | the best entity, relation and end-to-end technique per kind of text, with its cost |
| [E1](#e1-the-same-entity-across-sources) | Which resolver merges the same real-world thing across sources without merging different things? | blocking and clustering now matter more than better pair scoring | the best resolver under a strict over-merge limit, and the best linker with "not in the knowledge base" handled |
| [M1](#m1-best-local-model-and-provider) | Which local model and provider should each prompt task use? | small models lose accuracy when forced into a schema; one answer per prompt suits them | for each prompt task, the cheapest model within the margin of the best, and whether the per-family prompts help |
| [Q1](#q1-does-a-knowledge-graph-help-an-llm-answer) | Does a knowledge graph help a language model answer questions? | graphs help multi-hop questions, not single facts; graph RAG often does worse than plain RAG | for each question type: helps, hurts or no difference, at what token cost |
| [Q2](#q2-the-semantic-layer) | Does a semantic layer (a governed graph over the data) give better answers over structured data than querying the raw tables? | a knowledge-graph layer raised enterprise question accuracy from 16.7% to 54.2% in one 2023 study | answer accuracy with and without the layer, by number of joins, and whether better-built graphs give better answers |
| [T1](#t1-token-optimisation-context-graphs) | How small can the graph context sent to the model get before answers suffer? | compact subgraphs keep most of the value; the serialisation format changes the token count a lot | the smallest token budget and the format that keep accuracy within the margin of the full context |
| [G1](#g1-the-harness-layer-a-governance-graph) | Can a governance graph answer audit questions that logs cannot, and catch policy violations? | decision records (policy, version, inputs, decision, time) and lineage make agent actions auditable | audit questions answered against the log baseline, and the recall on retraction impact |
| [S1](#s1-graph-stores) | Which graph store suits which workload on this machine? | no store wins every workload | per workload: throughput, latency and memory, after every store passes one contract suite |
| [L1](#l1-learning-on-the-graph) | Which graph-learning method predicts missing links best? | results depend on filtered evaluation, equal tuning budgets and leakage between splits | filtered MRR and Hits@k per method, checked against published numbers first |

## 🔀 From a question to a conclusion

![From a question to a conclusion in seven steps: write the spec, freeze the splits, check first with a dry run, run, analyse, decide by the rule, write the conclusion](images/benchmark-flow.svg)

1. **Write the spec.** Before any run, the benchmark's spec states the question, the hypotheses with their direction, the data and splits, the techniques and the controls, the metrics, the unit of resampling, the equivalence margin, the planned comparisons and the decision rule. The spec is committed; changing it afterwards starts a new version of the benchmark.
2. **Freeze the splits.** Each dataset has a development split and a test split. Prompts, thresholds and settings are tuned on development data only. The test split is used once per spec version.
3. **Check before spending time.** A dry run confirms that every dataset is present with the recorded checksum, every model is available locally and every technique resolves in the registry. A missing model or file stops the run with the command that fixes it.
4. **Run.** Every technique runs on the same items, so comparisons are paired. Randomised techniques run with fixed seeds (below).
5. **Analyse.** Scores per item are stored, then aggregated with confidence intervals and paired tests (see [Statistics](#-statistics)).
6. **Decide.** The decision rule is applied as written. If it is not met, the conclusion is "no difference detected at this sample size", which is reported as a result.
7. **Write the conclusion.** One claim, its scope (data, models, machine), the evidence (effect size, confidence interval, number of items), its limits and what would overturn it.

## 📐 Rules every benchmark follows

| Rule | What it means |
|---|---|
| Real inputs | public datasets with gold answers, downloaded only with your permission and recorded with file names, sizes and SHA-256 digests. Where no gold exists, a fixed sample is labelled by hand and the labels are committed |
| Real calls | models run locally (Ollama, MLX, Transformers, GLiNER, spaCy, sentence-transformers) and stores run locally (Neo4j in Docker, Ladybug in process). No scripted replies |
| Controls always run | every comparison includes the simplest baseline (for example plain chunk retrieval in Q1, exact matching in E1, raw text-to-SQL in Q2). A technique is never compared only with other complex techniques |
| Cost beside quality | every saving in time, calls or tokens is reported next to what it cost in accuracy or retained content. A representation can always be made cheaper by dropping content |
| Failures count | an item a technique fails on (crash, timeout, invalid answer) scores zero and is counted; failed items are never dropped |
| A broken measurement is not a result | on a Mac, a full graphics chip makes a model return wrong numbers without an error. The harness reads along with what the system prints about it, stops the run and records nothing |
| Nothing tuned on test | test splits are not looked at while prompts, thresholds or settings are chosen |
| The run is recorded | machine (chip, memory, OS), Python and package versions, git commit, model ids with their digest or revision, prompt refs (`task@version/family`) with resolved sampling settings, seeds, config hash, wall time, peak memory and, for LLMs, calls and tokens in and out |

## 📊 Statistics

All of it lives in one module, `capabilities/evaluation_metrics/statistics.py`, and no other module computes intervals or tests:

| Part | What it does |
|---|---|
| Wilson and bootstrap intervals | confidence intervals for proportions and for any statistic |
| `paired_comparison` | the paired difference of two techniques, with its interval and a permutation test |
| `holm_adjust` | Holm's correction across the planned comparisons |
| `equivalent` | whether a difference lies wholly inside the equivalence margin |

| Topic | Rule |
|---|---|
| Unit of resampling | the independent item: a document for extraction (mentions in one document are not independent), a question for question answering, a gold entity for resolution, a test triple for link prediction |
| Confidence intervals | 95% bootstrap intervals with 10,000 resamples over the unit; Wilson intervals for simple proportions |
| Comparing two techniques | the paired difference on the same items, with its bootstrap interval and a paired sign-flip permutation test. The difference and its interval are reported, not only a p-value |
| Comparing many techniques | the planned comparisons listed in the spec are corrected together with Holm's method, separately for each group that gets a decision of its own (a dataset, or a kind of request). Any comparison not in the spec is labelled exploratory |
| "No real difference" | each spec sets an equivalence margin (for example 2 F1 points). Two techniques are called equivalent when the whole interval of their difference lies inside the margin; then the cheaper or simpler one is preferred |
| Sample size | chosen from a pilot on development data so that the interval is narrow enough to decide. As a guide, a proportion near 50% needs about 400 items for ±5 points and about 1,000 for ±3 points; paired comparisons usually need fewer |
| Seeds | at least 3 seeds for anything random and 5 for training (embeddings, GNNs). The spread across seeds is reported beside the interval; a difference smaller than that spread is not treated as a difference |
| Language models | temperature 0 where the provider supports it, and a seed where it honours one; the record says which |
| Language-model judges | used only where exact scoring is impossible (long answers, faithfulness). The judge is never the model being tested, and it is checked first against at least 200 human labels; if agreement (Cohen's kappa) is below 0.6, the judge is not used |

## 🧰 The harness

One harness runs every benchmark, so no benchmark has its own runner, metrics or dataset code.

```bash
make bench BENCH=c2_entities ARGS=--dry-run       # check data, models and techniques first
make bench BENCH=c2_entities                      # the development split (the default)
make bench BENCH=c2_entities ARGS="--split test"  # the test split, once per spec version
make bench-compare BENCH=c1_records BEFORE=2026-12-22_dev AFTER=2026-12-23_dev  # did a change help?
```

A spec names its **kind of task**, and the task says what one item is, how a technique is called and which numbers are kept for each item:

| Task | Benchmark | One item | What is compared |
|---|---|---|---|
| `entity_spans` | C2 | a sentence | strict span F1 |
| `record_to_graph` | C1 | a record of a file | value F1: were the record's values kept, and nothing else stated |
| `entity_matching` | E1 | a real thing with all its records | B³ F1, under a limit on wrong merges |
| `entity_type` | M1 | a question to a model | accuracy, with the time per answer beside it |
| `store_requests` | S1 | a request to a store | the typical time of a right answer |
| `question_answering` | Q1 | a question with a short answer | the words shared with the right answer (F1), with the share of the evidence that was found and the tokens read beside it |

| Part | Where it lives | What it reuses |
|---|---|---|
| Spec | `benchmarks/<id>/spec.yaml`: id and version, question, hypotheses, dataset (id and version), techniques (registry names, configs and how their output types map to the gold types), control, metric, unit, margin, planned comparisons, decision rule and limits. `knowledge_graphs/benchmarks/spec.py` validates it | the registry's variant names, so a spec can only name techniques that exist |
| Datasets | `benchmarks/datasets.yaml` has one card per dataset: its files with SHA-256 and size, the split seed and sizes, and the command that fetches it. `construction_benchmark_loader` reads a card, refuses a missing or changed file, and returns the fixed development or test split. A new version of a card can add development data (`more_dev`) and leave the test split as it was | `common/files.py` for digests, `data/external/` for storage and `scripts/download_experiment_datasets.py` for the download |
| Runner | `python -m knowledge_graphs.benchmarks run <id>` and `make bench BENCH=<id>`, with `--dry-run` and `--split dev` (the default) or `--split test` | it only orchestrates: techniques come from the registry and run through their role's own interface (one module per kind of task in `benchmarks/tasks/`), metrics from `evaluation_metrics`, statistics from `statistics.py`, model calls from `knowledge_graphs.llm` |
| Results | `reports/benchmarks/<id>/<date>_<split>/`: `run.json` (the run record), `items.jsonl` (every item's numbers and output, so any statistic can be recomputed), `results.json` (estimates, intervals, comparisons and the decision of each group), `report.md` and, for a test run, `conclusion.md`. Item text is not stored, so results never redistribute a dataset | the run logs from `runtime/logs.py` |

- **No metric or model code in the runner:** a test fails if any module of the harness imports a model library or defines a scoring function.
- **Every pair, or only the control:** a spec says which comparisons it plans (`comparisons`). `all_pairs` asks which technique is best. `with_control` asks which ones beat the control, as Q1 does; fewer comparisons need less correction, but those that beat it are then not ranked against each other.
- **One decision per group:** a spec may name several datasets, or a task may divide its items (S1 by kind of request). Each group is analysed and decided on its own.
- **A limit comes before the ranking:** a spec may say that a technique can only be named if another number stays below a bound, as E1 does with wrong merges. Doing nothing meets such a limit, so it must be one of the techniques; version 1 of E1 lacked it and named a resolver that joined almost nothing.
- **Before and after:** `make bench-compare` compares each technique with itself in an earlier run on the same items, with the same paired tests, and writes `changes.md` beside the later results. It refuses two runs whose items differ.
- **One test run per spec version:** the runner refuses a second one, and refuses a test run whose spec is not committed.

## 🏁 The benchmarks

- **Technique names** are the registered names in [techniques.md](techniques.md).
- **"To build"** items come from [improvement-plan.md](improvement-plan.md).
- **The first run is the baseline:** a benchmark first runs with what exists today, and the improvements must beat that run.

### C1 Structured and semi-structured data to graph

| | |
|---|---|
| Techniques | relational: `direct_table_mapper`, `semantic_table_mapper`, `r2rml_mapper`, `obda_virtual_graph_mapper`; CSV: `csvw_mapper`, `semantic_column_profiler`; JSON: `jsonpath_mapper`, `dotted_path_json_mapper`, `jsonld_mapper`, `rml_mapper`; logs and events: `log_event_mapper`, `event_graph_mapper`. To build: the LLM column-role profiler |
| Control | `direct_table_mapper` for tables (one node per row, one property per column) |
| Data | the W3C RDB2RDF test suite (an expected graph per case); SemTab tables (column types and cell links against Wikidata); Loghub HDFS, whose structured CSV is the gold parse of the raw log; SEC companyfacts, PubMed and NYC 311 samples for round-trip checks |
| Metrics | triple precision, recall and F1 against the expected graph; pass rate on the W3C cases; column-type and cell-link F1 (SemTab); round-trip fidelity (every source value appears in the graph exactly once, and nothing appears that is not in the source); SHACL conformance; orphan and duplicate-node rates (`schema_quality.py`); time per 1,000 records |
| Decision rule | per data type, the technique with the highest F1 (or fidelity where there is no gold graph) whose paired difference to every other is significant after Holm; if the leaders are equivalent, the simplest one is named |
| So far | `c1_records`: fidelity on NYC 311 (CSV), SEC facts (JSON), PubMed (XML) and HDFS (log). Not yet: databases and the W3C cases, SemTab, SHACL conformance |

### C2 Text to graph

| | |
|---|---|
| Techniques | entities: `regex_entity_extractor`, `gazetteer_entity_extractor`, `spacy_ner_extractor`, `transformer_ner_extractor`, `gliner_entity_extractor`; relations: `dependency_pattern_relation_extractor`, `openie_relation_extractor`, `rebel_relation_extractor`, `gliner_relation_extractor`, `gliner_relex_claim_extractor`, `gliner_llm_relation_typing_extractor`; end to end: `llm_graph_extractor`, `evidence_first_unstructured_pipeline`. To build: GLiNER2, GLiREL, the canonicalisation step, model-backed coreference |
| Control | `spacy_ner_extractor` for entities and `dependency_pattern_relation_extractor` for relations |
| Data | WikiANN (on disk) and CrossNER for entities across domains; Re-DocRED for document-level relations; Text2KGBench and WebNLG for sentence-to-triples with an ontology; hand-labelled samples of the Enron emails and PubMed abstracts (on disk) for email and scientific text |
| Metrics | span F1, strict and partial (`accuracy_metrics.py`); relation-triple precision, recall and F1; ontology conformance and the subject, relation and object hallucination rates of Text2KGBench; share of facts with a supporting span; time per 1,000 tokens; LLM calls per document |
| Decision rule | as C1, separately for each kind of text (news, Wikipedia, science, email) and each layer (entities, relations, end to end) |

### E1 The same entity across sources

| | |
|---|---|
| Techniques | resolution: `exact_key_entity_resolver`, `normalized_string_resolver`, `alias_table_resolver`, `rapidfuzz_resolver`, `embedding_resolver`, `cross_encoder_resolver`, `probabilistic_resolver`; linking: `wikidata_linker`, `dbpedia_linker`, `openrefine_reconciler`. To build: an LLM step for uncertain pairs only, a calibrated "not in the knowledge base" threshold |
| Control | `records_left_alone`, which joins nothing and so is never wrong; `exact_key_entity_resolver` is the simplest resolver |
| Data | the Leipzig entity-resolution benchmarks (Abt-Buy, Amazon-Google, DBLP-ACM, DBLP-Scholar), which give the true matching pairs; an entity-linking test set that includes mentions with no knowledge-base entry |
| Metrics | pairwise precision, recall and F1; B³ F1 over clusters; the over-merge rate (share of true entities with a record that was joined to another entity's); for blocking, the reduction ratio and the share of true pairs kept; linking accuracy split into in-knowledge-base and not-in-knowledge-base mentions; time (`entity_resolution_metrics.py`) |
| Decision rule | the resolver with the highest B³ F1 among those whose over-merge rate has an upper interval bound below 1%; for linking, the highest accuracy among linkers whose not-in-knowledge-base accuracy is at least 90% |
| So far | `e1_matching`: six resolvers with default settings, and leaving the records alone, on samples of all four datasets. Version 4 is the latest test run: `probabilistic_resolver` is named on DBLP-ACM, and no resolver is within the limit on the other three. Answering 100 of [the pairs it left open](improvement-plan.md#the-test-run-of-e1-version-4-2026-12-23) adds 3 to 5 points on products, and no wrong join. Not yet: `alias_table_resolver` (these datasets have no aliases), blocking measured on its own, and linking |

### M1 Best local model and provider

| | |
|---|---|
| Tasks | the five prompt tasks: `entity_label`, `entity_type`, `next_entity`, `relation_statement`, `relation_type` |
| Models | Ollama: `qwen3:1.7b`, `qwen3:8b`, `llama3.2:3b`, `llama3.1:8b`, `deepseek-r1:8b`; MLX: Qwen3-1.7B 4-bit, Qwen3-4B-Instruct 4-bit, Llama-3.2-3B-Instruct 4-bit; Transformers: Qwen3-1.7B. The same Qwen3-1.7B on three providers separates the provider's effect from the model's |
| Prompt variants | each model family's own prompt against the `default` prompt, which tests the per-family prompt design |
| Data | gold answers per task drawn from Text2KGBench, WebNLG and WikiANN development and test splits |
| Metrics | task accuracy after normalisation; invalid-answer rate (more than one answer, or none); latency median and 95th percentile; tokens per second; peak memory |
| Decision rule | for each task, the accuracy-against-latency front; the recommendation is the fastest model whose accuracy is equivalent to the best; a family prompt is kept only where it beats `default` significantly |
| So far | `m1_entity_type`: one task, `entity_type`, asked with and without the right type among the choices, because a model that always picks something would pass the first and fail the second. Version 3 counts [a type that is not on the list](improvement-plan.md#a-type-that-is-not-on-the-list-2026-12-23) as "none of these". [Its test run](improvement-plan.md#the-test-run-of-m1-version-3-2026-12-23) names `qwen3_1.7b_mlx` when no type fits and finds no best model when one does. On a tie the smallest model is named, and the time is shown beside it. Not yet: the four tasks whose gold answers are not on disk, `deepseek-r1:8b`, tokens per second and memory |

### Q1 Does a knowledge graph help an LLM answer?

| | |
|---|---|
| Conditions | no retrieval (the model alone); chunk retrieval (the control); graph retrieval: entity neighbourhood, personalised PageRank, community summaries, a context graph; graph plus chunks |
| Graphs | each corpus's graph built by the best C2 technique, and, where the dataset provides evidence triples, the gold graph as an upper bound, which separates "the graph is badly built" from "graphs do not help" |
| Data | GraphRAG-Bench (questions labelled by type and difficulty); 2WikiMultiHopQA (multi-hop, with evidence triples); MuSiQue (multi-hop, built to resist shortcuts) |
| Metrics | answer exact match and F1 for short answers; evidence recall (`retrieval_metrics.py`); faithfulness (share of answer claims supported by the context), using a judge only after it passes the agreement check; prompt tokens; latency; the cost of building the index (time, LLM calls) |
| Decision rule | for each question type, graph retrieval "helps" if it beats chunk retrieval after Holm with no more prompt tokens, "hurts" if it is significantly worse, and otherwise "no difference". The two hypotheses tested are: graphs help multi-hop questions, and graphs do not help single-fact questions |
| So far | `q1_graph_answers`: 600 questions of 2WikiMultiHopQA that need more than one text, answered by one model from memory, from the closest passages (the control), through a graph built from the texts, and through a graph of the dataset's own facts. All fill the same 500 tokens, and each is compared with the control only. [Its test run](improvement-plan.md#the-test-run-of-q1-version-2-2026-12-24) found that the dataset's own facts help a lot, and a graph built from the texts a little and with one search only. Not yet: questions that one text answers, community summaries, MuSiQue and GraphRAG-Bench, whose long answers need a judge |

### Q2 The semantic layer

| | |
|---|---|
| Conditions | text-to-SQL over the raw schema (the control); text-to-SQL with schema documentation; text-to-Cypher or text-to-SPARQL over the graph built by C1 with its ontology; questions answered through the semantic layer (business terms mapped to governed queries) |
| Data | Chinook (on disk), with about 100 questions and gold result sets written by hand and committed, tagged by the number of joins; the enterprise question benchmark of Sequeda and others (2023), which has questions over an insurance schema with gold queries |
| Metrics | execution accuracy (the result set equals the gold result set), by number of joins; invalid-query rate; prompt tokens; latency |
| Second analysis | "the best retrieval from the best-built graph": across construction techniques from C1 and C2, the correlation between build quality and answer accuracy in Q1 and Q2 (Spearman, with a bootstrap interval) |
| Decision rule | the semantic layer earns its place if its execution accuracy beats raw text-to-SQL on questions with two or more joins, paired and significant |
| Still to build | the text-to-SQL control. The other conditions exist: `text_to_query_answerer` and `semantic_layer_answerer` ([governance.md](governance.md)). The 30 business questions used to develop the latter are not test questions |

### T1 Token optimisation: context graphs

| | |
|---|---|
| Representations | raw chunks; the full graph around the question; a context graph (the subgraph around the question's entities, duplicates merged, the schema stated once, audit properties left out); the context graph cut to 256, 512, 1,000 and 2,000 tokens |
| Formats | triples, a compact table per entity, plain sentences, JSON |
| Data | the Q1 questions, so accuracy is comparable |
| Metrics | prompt tokens per answer; answer accuracy; share of the gold evidence kept in the context |
| Decision rule | the smallest budget, and the format at that budget, whose accuracy is equivalent to the full-context accuracy; the token saving is reported at that point |

### G1 The harness layer: a governance graph

| | |
|---|---|
| The graph | run records as a graph: runs, source versions, models, prompts, techniques, facts, validation results, review decisions and policies, linked with PROV-O, plus a decision record for every checked action (policy id and version, inputs, decision, time) |
| Scenarios with known answers | retract a source (which facts must go?); upgrade a model (which facts came from the old version?); inject personal data (was it caught and redacted?); inject an unsupported claim (was it quarantined?); change the schema (was the drift caught?) |
| Data | built from this library's own runs with the scenarios injected; there is no public dataset for this, so the scenarios and their answers are committed with the benchmark and labelled as constructed |
| Control | the same 30 audit questions answered from the JSON run logs and manifests with scripted queries |
| Metrics | share of audit questions answered correctly; precision and recall of retraction impact; catch rate per violation scenario; time to answer; storage overhead |
| Decision rule | the governance graph earns its place if it answers more audit questions correctly than the log control and reaches at least 95% recall on retraction impact |
| Still to build | graph versions, and the run records as a graph. Facts with two times and decision records exist ([agents.md](agents.md#-facts-with-two-times), [governance.md](governance.md#-read-the-log)) |

### S1 Graph stores

| | |
|---|---|
| Stores | `neo4j_ingestion_adapter`, `ladybug_ingestion_adapter`, `rdf_exporter` with rdflib, `networkx_exporter`; to build: an embedded SPARQL store (Oxigraph) |
| Prerequisite | every store passes one contract suite (round trip, idempotent re-load, constraints) before it is timed |
| Data | `synthetic_property_graph` at 10,000, 100,000 and 1,000,000 edges, and the Chinook graph from C1 |
| Workloads | bulk load; re-load of the same data; point lookup; two-hop expansion; shortest path; aggregation |
| Metrics | throughput; latency median and 95th percentile; peak memory; disk use; cold and warm cache reported separately |
| Decision rule | results per workload; a store is named best overall only if it is best or equivalent on every workload |
| So far | `s1_stores`: 10,000 and 100,000 edges of a generated graph, every answer checked against one worked out from the graph itself. Not yet: 1,000,000 edges, the Chinook graph, memory, disk use and the cold cache |

### L1 Learning on the graph

| | |
|---|---|
| Methods | `transe_embedder`, `graphsage_link_predictor`, and the neighbourhood heuristics in `link_prediction_enricher` as the control; to build: DistMult, ComplEx and RotatE on the shared PyKEEN path |
| Data | FB15k-237, WN18RR and CoDEx, which are built to avoid the inverse-relation leakage of older sets |
| Metrics | filtered MRR and Hits@1, 3 and 10, with ties ranked fairly (`ranking.py`); training time; equal tuning budget per method |
| Sanity check | each method's result is compared with its published number first; a large gap means the setup is wrong, and the run is not used |
| Decision rule | ranking by filtered MRR with paired bootstrap over test triples and 5 seeds; a method is named better only if it beats the others after Holm by more than the spread across seeds |

## 🗃️ The datasets

- **Nothing is downloaded without your permission.**
- **Each request** states the file names, the source and the size, and the licence is checked at that point.
- **A name in the last column** is a card in [`benchmarks/datasets.yaml`](../benchmarks/datasets.yaml): the files, their checksums, the fixed split and what the dataset cannot show.
- **A public graph to look things up in** has its card in [`benchmarks/reference_graphs.yaml`](../benchmarks/reference_graphs.yaml): so far 500 Wikidata entities, `wikidata_slice` ([questions.md](questions.md#-look-things-up-in-wikidata-offline)).

| Dataset | Used by | Gold it provides | On disk |
|---|---|---|---|
| W3C RDB2RDF test suite | C1 | an expected graph per test case | one case (D001): `w3c_rdb2rdf` |
| SemTab (2023 to 2025 rounds) | C1 | column types, cell links and column relations against Wikidata | no |
| Loghub HDFS 2k | C1 | the structured CSV is the gold parse of the raw log | `loghub_hdfs`, version 2 |
| SEC companyfacts, PubMed, NYC 311 samples | C1 | round-trip checks; PubMed abstracts also get hand labels for C2 | `sec_apple_facts`, `pubmed_articles`, `nyc_311` |
| Chinook | Q2, S1 | none; the questions and gold results are written by hand. [62 development questions](questions.md#-how-well-it-works) exist; Q2 needs its own | yes; its card comes with the Q2 questions |
| WikiANN English | C2, M1 | person, organisation and location spans | `wikiann_en`, version 2 |
| Enron sample | C2, G1 | none; a sample is labelled by hand | yes; its card comes with the labels |
| CrossNER | C2 | entity spans in five domains | no |
| Re-DocRED | C2 | document-level relation triples | no |
| Text2KGBench | C2, M1 | triples and an ontology per sentence | no |
| WebNLG 2020 | C2, M1 | triples per text | no |
| Leipzig entity-resolution benchmarks (Abt-Buy, Amazon-Google, DBLP-ACM, DBLP-Scholar) | E1 | true matching pairs, in the DeepMatcher copies: only the pairs its authors labelled | `abt_buy`, `amazon_google`, `dblp_acm`, `dblp_scholar` |
| An entity-linking set with not-in-knowledge-base mentions | E1 | links, including "no entry"; chosen with you before download | no |
| GraphRAG-Bench (the one of [arXiv 2506.05690](https://arxiv.org/abs/2506.05690); another set has the same name and states no licence) | Q1, T1 | questions with answers, labelled by type and difficulty. Its long answers need a judge | no |
| 2WikiMultiHopQA | Q1, T1 | short answers, ten paragraphs per question and the facts behind each answer; every question needs more than one paragraph | `two_wiki_multihop` |
| MuSiQue | Q1 | answers and supporting paragraphs, and each question also split into single steps, which could test questions about one fact | no |
| Enterprise question benchmark (Sequeda and others, 2023) | Q2 | questions with gold queries over an insurance schema | no |
| FB15k-237, WN18RR, CoDEx | L1 | standard splits (PyKEEN downloads them on first use, so that also needs permission) | no |
| Synthetic property graphs | S1 | none needed; made by `synthetic_property_graph` | generated |
| Governance scenarios | G1 | constructed scenarios with their answers | to build |

**A correction.** In version 1 of the WikiANN split, 7 of the 2,000 test sentences are also in the development split and 9 more repeat inside the test split. Version 2 has none. The published `c2_entities` run used version 1. Scored again without those 16 sentences, strict F1 is 36.74 instead of 36.66 for spaCy, 49.32 instead of 49.27 for BERT and 56.15 instead of 55.99 for GLiNER. Nothing was tuned on the development split, and the conclusion stands. Its next spec version uses version 2; a test refuses any new spec that uses version 1.

## 🔢 Build and run order

| Stage | What | Why in this order |
|---|---|---|
| 1 | the harness, the paired tests in `statistics.py`, and dataset loaders for what is on disk | every benchmark needs them |
| 2 | Phase 0 of [improvement-plan.md](improvement-plan.md#-phase-0-remove-duplicated-code) | so each benchmark measures one implementation per technique |
| 3 | C1, C2, E1, M1, S1 on today's implementations | they need no new capability, only datasets; their results are the baselines |
| 4 | L1, after the PyKEEN datasets are approved | uses existing methods |
| 5 | Phase 1 improvements, each re-run against its baseline | an improvement is kept only if its benchmark shows it |
| 6 | Q1 and T1, after the GraphRAG retrievers | the "does a KG help" and token questions |
| 7 | Q2, after graph query, KG question answering and the semantic layer | the semantic-layer question |
| 8 | G1, after bitemporal facts and governance records | the harness-layer question |

## 📂 Where results and conclusions go

| What | Where |
|---|---|
| Each run | `reports/benchmarks/<id>/<run-date>_<split>/`, as described in [The harness](#-the-harness) |
| The current conclusion per question | the latest valid test run in [`reports/benchmarks/`](../reports/benchmarks/README.md), which the atlas shows on its Findings page |
| What the research literature concludes | `catalog/conclusions.yaml`, also on the atlas's Findings page, but kept apart: the atlas can show "the literature says X; on this machine we measured Y", and one is never presented as the other |

- **Replacing a conclusion:** only a newer run of a newer spec version can.
- **When a rule turns out to be poor:** the decision stands, because the rule was written first. A `note.txt` in the run's folder says how to read it, and is shown beside the decision in the index and on the Findings page.
- **When a run measured wrongly:** it decides nothing. A `not_valid.txt` in its folder says what went wrong and stands in the index in place of the decision. The run has used its test split all the same, so repeating it takes a new spec version.
- **Nothing is lost:** the old run stays in `reports/benchmarks/`, so the change can be traced.

<!-- pager -->

---

← [🔧 Improvement plan](improvement-plan.md) · ↑ [🗺️ Plan](../catalog/generated/plan.md)

<!-- /pager -->
