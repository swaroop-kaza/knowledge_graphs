<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · **[📖 Guide](README.md)**

<!-- /nav -->

# 🏗️ What happens in a construction run

This page follows one run from input files to a published graph: what each step does, what it logs, which technique handles which format, how a draft differs from a publishable graph, and what every config key changes.

**In one minute:**

- **A run** loads your files, removes personal data, turns tables into entities and relationships by rules (or finds them in text with models), merges duplicates and checks that every fact has evidence.
- **It builds three graphs** from the result (a property graph, an RDF graph and an evidence graph) and then measures them.
- **A draft** gives you the graph and every measurement.
- **The publishing workflow** also builds twice, reads the graph back from Neo4j and scores the text extraction, and returns the graph only if all five checks of the publication gate pass.

![A construction run: load, redact, map or extract, resolve, validate, build graphs, evaluate, then the publication gate](images/construction-run.svg)

- [The steps of a run](#-the-steps-of-a-run)
- [Formats and techniques](#️-formats-and-techniques)
- [Draft or publishing](#-draft-or-publishing)
- [The publication gate](#-the-publication-gate)
- [Evaluation suites](#-evaluation-suites)
- [Identity: how ids are made](#-identity-how-ids-are-made)
- [Configuration reference](#️-configuration-reference)

## 👣 The steps of a run

Each step logs a start line and a finish line with its counts and time ([troubleshooting.md](troubleshooting.md#-reading-a-run) explains how to read them). This is the real log of the sample CSV through the publishing workflow:

```
INFO    construction_pipeline.workflow     workflow started  run_id=run_5222b931a6f012532347 source_count=1
INFO    structured_mapping.semantic_profiler Classified 5 columns of Person into modelling roles (identity=['id'], foreign keys=1)
INFO    structured_mapping.plan_resolution Resolved Person into 3 classes, 3 properties, 2 relationships (1 foreign keys)
INFO    structured_mapping.semantic_table_mapper Mapped 3 rows of Person into 6 entities and 5 relations (0 edges skipped for missing targets)
INFO    construction_pipeline.workflow     mapper catalog_table_mapper done in 1ms  source=examples/data_to_kg/sample.csv entities=6 relations=5 facts=0
INFO    construction_pipeline.workflow     resolve exact_key_entity_resolver done in 0ms  entities_in=6 entities_out=6
INFO    construction_pipeline.workflow     validate done in 0ms  entities=6 relations=5 valid=true findings=0
INFO    construction_pipeline.workflow     build graphs done in 4ms  nodes=11 edges=5 rdf_triples=224
INFO    construction_pipeline.workflow     replay the build (idempotence check) ...
        (the same steps again)
INFO    construction_pipeline.workflow     replay the build (idempotence check) done in 150ms  nodes=11 edges=5
INFO    runtime.model_contracts            load embedding model done in 125ms  model=sentence-transformers/all-MiniLM-L6-v2 device=mps
INFO    construction_pipeline.workflow     evaluate intended uses done in 2.8s  suite=kg-graph-evaluation-suite-v1 passed=true backend=neo4j-exact-readback:...
INFO    evaluation_metrics.schema_quality  Schema quality: categorical_duplication=0.0 duplicate_nodes=0.000 orphan_rate=0.000 consistency_violations=0 passed=True
INFO    construction_pipeline.workflow     publication gate  passed=true failed_gates=[] enforced=true
INFO    construction_pipeline.workflow     workflow completed  run_id=run_5222b931a6f012532347 entities=6 relations=5 validation_findings=0
```

| # | Step | What it does | In the log |
|---|---|---|---|
| 1 | **Load** (`load_sources`) | one `SourceRecord` per file, with its rows or text and a content-addressed `source_id`; a directory is loaded recursively, and any file that is not loaded is listed in the error, so nothing is skipped silently | `workflow started  source_count=…` |
| 2 | **Redact** (`production.pii_redaction`, on by default) | emails, phone numbers, SSNs, IP addresses and API keys are replaced before anything is extracted; the redacted snapshot is a new source, recorded as `DERIVED_FROM` the original | |
| 3 | **Map and extract** | structured sources go through a mapper; text goes through the extraction runtime (mentions, coreference, claims, identities, SHACL promotion) | `mapper … done`, or one `mentions from <provider>` and one `claims from <provider>` line per model |
| 4 | **Resolve** | entity resolvers merge candidates that are the same thing | `entities_in` → `entities_out` |
| 5 | **Validate** | every entity and relation must carry exact evidence; under `validation_policy: reject` an unsupported fact fails the run | `valid=… findings=…` |
| 6 | **Build graphs** | a property graph, an RDF graph and an evidence graph from the same batch | `nodes=… edges=… rdf_triples=…` |
| 7 | **Evaluate** | quality families (formation, structure, categories, NER, relations, coreference, linking, query, vector, idempotence, operational) and, when an evaluation suite is given, the seven intended uses run against the frozen graph | `evaluate intended uses …`, `Schema quality: …` |
| 8 | **Decide** | the publication gate combines the results ([below](#-the-publication-gate)) | `publication gate  passed=…` |

How the mention ensemble in step 3 settles overlapping spans:

- **Every span** any detector found is kept, and the detectors vote on its type.
- **A nested span** is dropped when the longer span around it has at least as many detectors behind it ("Turing" inside "Alan Turing").
- **A longer span** is dropped instead when it has fewer detectors: spaCy alone tags "INCIDENT-1042 affected Recommendation API" as one organisation, and the two entities inside it, each found by two detectors, are kept.

## 🗂️ Formats and techniques

- **`source_type`** is inferred from the file suffix when omitted.
- **`technique`** picks among the registered converters for that format; omitted, the default (first column) is used.

| Format | Default technique | Other techniques |
|---|---|---|
| `csv`, `excel`, `sql`, `structured_api` | `semantic_table_mapper` (declaration-aware, profiles what is not declared) | `direct_table_mapper` |
| `json`, `api_response` | `jsonpath_mapper` | `dotted_path_json_mapper` |
| `xml` | `direct_table_mapper` | |
| `jsonld` | `jsonld_mapper` | |
| `event_payload` | `event_graph_mapper` | |
| `logs` | `log_event_mapper` | |
| `html`, `webpage` | `html_metadata_mapper` plus the text runtime on the body | |
| `text`, `markdown`, `pdf`, `email`, `chat_transcript`, `report`, `scientific_paper` | `evidence_first_unstructured_pipeline` | |
| `mixed` (a directory of several formats) | each file routed to its own default | |

The text runtime is chosen by `extraction.runtime_profile`:

| Profile | What runs | Used by |
|---|---|---|
| `deterministic` | the rule pipeline | drafts, by default |
| `model_backed` | GLiNER, GLiNER RelEx, spaCy, BERT NER and the `llm:` model together, as an ensemble | the publishing workflow, always, because the held-out claim gate scores this runtime |

## 📝 Draft or publishing

- **One assembly:** a workflow is put together in one place (`_assemble_workflow` in `construction_pipeline/api.py`).
- **Shared parts:** so a draft and a publishing run use the same mappers, resolvers, validators, PII policy and quality thresholds.
- **The differences** are only where publishing needs more proof:

| | Draft: `construct_kg`, `kg-construct` | Publishing: `default_workflow_for_source_type(...).run(...)` |
|---|---|---|
| Returns | the graph and every metric, always | the graph only if every gate passes, else `PublicationGateError` |
| Idempotence | not measured: the build is not replayed | the build is replayed and both graphs are compared |
| Intended uses | run against the graph in process | run against the graph read back from Neo4j, with a Neo4j vector index |
| Held-out claims | reported if already computed, else a warning | the text runtime is scored on the packaged held-out set |
| Text runtime | `extraction.runtime_profile` | always `model_backed` |

```python
from knowledge_graphs.capabilities.construction_pipeline.api import (
    default_workflow_for_source_type, load_sources,
)
from knowledge_graphs.capabilities.construction_pipeline.config import DataToKGConfig
from knowledge_graphs.capabilities.evaluation_metrics.graph_bound_suite import VersionedGraphEvaluationSuite

config = DataToKGConfig.from_yaml("configs/data_to_kg_complete.example.yaml")
suite = VersionedGraphEvaluationSuite.from_path(config.evaluation_suite_path)
workflow = default_workflow_for_source_type("csv", config, graph_evaluation_suite=suite)
result = workflow.run(load_sources("examples/data_to_kg/sample.csv", source_type="csv"))
```

- **It needs** Neo4j for the intended uses (`docker compose up -d neo4j`).
- **How the samples fare:** [status.md](status.md#-publishing-the-sample-graphs) has the current result for the CSV and the text sample.

## 🚦 The publication gate

`result.publication_gate` is the conjunction of five checks. `failed_gates` names the ones that failed.

| Gate | Passes when | Usual reason it fails |
|---|---|---|
| `validation` | every fact has exact evidence and satisfies the validators | an extractor produced a claim with no span |
| `quality` | every applicable quality family meets its threshold | a draft has no idempotence or operational evidence; a family has no gold data |
| `intended_use` | all seven intended uses meet their thresholds | no evaluation suite; a suite whose ids do not match the graph |
| `held_out_claim` | the text runtime scores above its thresholds on held-out gold (structured-only runs pass) | the deterministic runtime has no held-out score; the model states a claim the gold does not support |
| `graph_bound_evaluation` | the intended uses ran against one frozen graph through a backend | no evaluation suite was given |

- **`PublicationGateError`** separates metrics that were measured and fell short from evidence that was never supplied, and says which fix applies ([troubleshooting.md](troubleshooting.md#-publication-gate)).
- **The thresholds** are `VersionedQualityThresholds`; override them under `evaluation_thresholds:` (the report's `thresholds_version` then ends in `+user`).

## 📊 Evaluation suites

A suite holds the gold for one fixture. The two samples are `configs/graph_evaluation_suite.sample_csv.yaml` and `configs/graph_evaluation_suite.sample_text.yaml`.

| A suite holds | Such as |
|---|---|
| expected sizes | node and relationship counts |
| the shape | required and forbidden properties, identity keys |
| cases for each intended use | SQL-like rows, traversal paths, GraphRAG answers with citations, vector relevance, held-out links, recommendations and reasoning questions |

- **Sealed:** `fixture_sha256` is the digest of the suite's own content, so a suite cannot be edited without the digest changing.
- **When ids change on purpose** (for example a fix to how ids are made): update the ids in the suite, then copy the `actual=` digest from the `fixture_sha256 mismatch` error into the file.
- **The right kind:** `construction_profile` (`structured` or `unstructured`) must match the data, or the run stops with the fix.

## 🆔 Identity: how ids are made

Ids are content-addressed, so the same input always gives the same graph.

- **Sources:** `source_id` hashes the source type, the source *name* and the content. A file's name is its path as given, so `examples/x.csv` and `/abs/path/examples/x.csv` are different sources with different citations. `load_sources(path, source_name=...)` is refused for files for this reason. Run from the repository root with repository-relative paths.
- **Rows of a declared table:** scoped by the table's declared `table_name` and its primary key, so the spelling of the file path does not matter, and foreign keys from other tables resolve to the same ids.
- **Categories** (a column materialized as nodes, such as `team`): identified by their concept scheme and value, the same wherever they are read from.
- **Undeclared tables:** scoped by the source name (`identity_scope: source`), the conservative default.
- **Text entities:** resolved by the identity resolvers (exact key, alias, embedding, cross-encoder); unresolved mentions keep their own ids.

### The same thing in two tables

Two shops may list the same product. The resolvers that compare records (`rapidfuzz_resolver`, `embedding_resolver`, `cross_encoder_resolver` and `probabilistic_resolver`) find such pairs, and ask first what each table says about its own records:

![What a pair of records goes through before it is joined: score it, check that the records do not contradict each other, check that they are not two records of a source that lists each thing once, check that no other match is about as good, then join the groups](images/joining-records.svg)

| What a table shows | What a resolver does |
|---|---|
| Its names rarely repeat, so it lists each thing once | it never joins two of the table's records, unless they say exactly the same |
| Two of its records are about equally like a record of the other table | it joins neither, because choosing one would be a guess |
| Its names often repeat, as in a collection of web pages | it treats the table's records like any others |

- **When it applies by itself:** at least two tables hold the same type, and the table has at least 50 records of which fewer than 8% share their name. One table alone is searched for its own duplicates, and text never gets the rule, because a text names the same thing many times.
- **Say it yourself:** `one_per_source=True` or `False` in the resolver's config. Use `False` when you link two tables and also look for duplicates inside each.
- **`margin`:** how much better than the next best a match must be. The default is 0.02, and 0 for `probabilistic_resolver`, which then only leaves exact ties alone.

### Pairs that stay open

`probabilistic_resolver` joins a pair only when it is close to certain. The pairs it could not decide are in the batch's metadata under `open_questions`, the likeliest first. Whoever knows the records can answer them in a table:

```python
from pathlib import Path

from knowledge_graphs.capabilities.entity_resolution.probabilistic import ProbabilisticResolver, ProbabilisticResolverConfig
from knowledge_graphs.capabilities.entity_resolution.questions import read_answers, write_questions

resolved = ProbabilisticResolver().resolve(batch)
write_questions(Path("questions.csv"), resolved)        # one row for each open pair, with the fields of both records

# Write yes or no in the column "same". An empty one stays open.

answers = read_answers(Path("questions.csv"))
resolved = ProbabilisticResolver(ProbabilisticResolverConfig(answers=answers)).resolve(batch)
```

| Answer | What it does |
|---|---|
| yes | joins the two records, and the groups they are in, whatever their score |
| no | keeps them apart, also when a third record is like both, and lets the next best match win |

- **Start at the top:** on [test data](improvement-plan.md#the-test-run-of-e1-version-4-2026-12-23), 100 right answers raised B³ F1 from 71.4 to 76.2 on the 800 products of Abt-Buy, and from 81.8 to 84.7 on the 1,000 of Amazon-Google, with no new wrong join.
- **To join more without answers,** lower `listed_threshold`, which is 0.95. At 0.5 the scores were 87.9 and 88.7, but 11% of the products of Amazon-Google were joined to another one.
- **Other resolvers:** `rapidfuzz_resolver`, `embedding_resolver` and `cross_encoder_resolver` follow `answers` too, but list no questions.
- **An answer that cannot be followed** is reported in the log, for example a yes for two records of a table that lists each thing once. Set `one_per_source=False` if the table does repeat things.

## ⚙️ Configuration reference

- **Every section, with comments:** [`configs/data_to_kg_complete.example.yaml`](../configs/data_to_kg_complete.example.yaml).
- **Always valid:** `scripts/check_config_examples.py` (part of `make quality`) loads every example config.

| Section | Keys | What it changes |
|---|---|---|
| `pipeline` | `name`, `schema_version`, `validation_policy` | Run name in manifests and logs; the version stamped on facts; `reject` fails unsupported facts |
| `evaluation_suite_path` | path | The sealed suite a run is evaluated against |
| `structured` | `require_declarations`, `tables[]` (`table_name`, `record_type`, `primary_key`, `alternate_keys`, `foreign_keys`, `datatypes`, `column_mappings`, `identity_scope`, `controlled_vocabularies`, `table_kind`) | Authoritative modelling for tables: what profiling may not override |
| `unstructured` | `gliner`, `gliner_relex`, `transformer_ner`, `spacy`, `embedding`, `cross_encoder`, `device`, `external_linking`, `governed_schema_path` | Which local models the text runtime loads; `external_linking` allows Wikidata lookups |
| `llm` | `provider`, `model`, `base_url`, `family`, `sampling`, `connection`, `config_dirs`, `strict_params` | Which LLM answers and how; see [llm-providers.md](llm-providers.md) |
| `extraction` | `runtime_profile`, `entity_labels` | `deterministic` or `model_backed` text runtime; the labels to look for |
| `evaluation_thresholds` | per-family floors, `quality_overrides[]` | Thresholds the quality report applies |
| `production.logging` | `level`, `format`, `redact_pii` | Log level and format for `kg-construct`; whether log values are redacted |
| `production.pii_redaction` | `enabled`, `replacement`, `redact_emails`, `redact_phone_numbers`, `redact_ssn`, `redact_ip_addresses`, `redact_api_keys` | What is redacted from sources before extraction |
| `production.run_manifest` | `enabled`, `output_dir` | Write one manifest per run (inputs, config hash, git commit, counts) |
| `production.incremental_sync` | `enabled`, `watermark_path`, `watermark_field` | Skip rows older than the last committed watermark |
| `production.error_quarantine` | `enabled`, `path` | Where failed sources and rejected facts are kept |
| `production.human_review_queue` | `enabled`, `path` | Where facts that need a person's decision go |
| `production.continue_on_error` | bool | Keep going when one source or component fails; the failure is logged and quarantined |

<!-- pager -->

---

← [🚀 Getting started](getting-started.md) · ↑ [📖 Guide](README.md) · [💬 Asking a graph questions](questions.md) →

<!-- /pager -->
