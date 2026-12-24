<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · **[📖 Guide](README.md)**

<!-- /nav -->

# 🩺 Logging and troubleshooting

Every step of a run says when it starts, what it produced and how long it took, and, when it fails, why and what to do about it. When something goes wrong:

1. **Read the `fix:` line** under the first `ERROR`; it names the command or change that fixes it ([Reading a run](#-reading-a-run)).
2. **Look the message up** in [Failures and their fixes](#️-failures-and-their-fixes).
3. **Run `make doctor`**, which catches most of them before a run starts.
4. **Run again with `--log-level DEBUG`** for every model call and the full traceback.

- [Turning logging on](#-turning-logging-on)
- [Reading a run](#-reading-a-run)
- [JSON logs](#-json-logs)
- [Failures and their fixes](#️-failures-and-their-fixes)
- [Publication gate](#-publication-gate)
- [When a number looks wrong](#-when-a-number-looks-wrong)

## 🔈 Turning logging on

The CLIs (`kg-construct`, `kg-llm`, `kg-replay-deadletters`) and the scripts configure logging themselves. Where each looks, in order:

1. the options `--log-level` and `--log-format`;
2. the variables `KG_LOG_LEVEL` and `KG_LOG_FORMAT`;
3. for `kg-construct` only, `production.logging` in its config.

| Level | Shows |
|---|---|
| `INFO` (default) | every step's start and finish with counts and time, warnings, failures with their fix |
| `DEBUG` | also every model call (prompt ref, provider, model, answer, seconds) and full tracebacks |
| `WARNING` | only problems |

In your own code or a notebook, call it once:

```python
from knowledge_graphs.runtime.logs import configure_logging

configure_logging("INFO")              # or configure_logging() to read KG_LOG_LEVEL / KG_LOG_FORMAT
```

- **The library is quiet by default:** it only creates loggers under `knowledge_graphs` and never adds handlers, so importing it prints nothing until an application configures logging.
- **`configure_logging`** writes to stderr (stdout stays free for results), can be called again to change the level, routes Python warnings into the same stream, and silences the progress bars and chatter of Hugging Face, Transformers and tokenizers.

## 📖 Reading a run

A step is a start line (`name ...`) and a finish line (`name done in <time>`) carrying what it counted:

```
INFO    llm_kg_construction.claims         claims from gliner_relex ...
INFO    llm_kg_construction.claims         claims from gliner_relex done in 5.9s  claims=0
```

| Part of the line | What it is |
|---|---|
| The second column | the module, without the `knowledge_graphs.` prefix |
| The message | the step, then `...` when it starts and `done in <time>` when it finishes |
| The fields after it | the step's inputs and counts: `entities_in=6 entities_out=6` on a resolver, `nodes=11 edges=5 rdf_triples=224` on the graph build, `mentions=8` on mention detection |

A count of zero where you expected some is usually the first clue: in the line above, GLiNER RelEx found no relation in the text.

How a failure looks:

- **Once, where it happened,** with the fix on the next line.
- **Then one short line per enclosing step,** so you can see how far the run got without reading the same error four times:

```
ERROR   llm_kg_construction.claims         claims from llm_ollama failed: ProviderUnavailable: ollama: model 'qwen3:not-pulled' is not available.
    fix: `ollama pull qwen3:not-pulled`
ERROR   construction_pipeline.unstructured_pipeline extract claims stopped (cause logged above)  mentions=8
ERROR   construction_pipeline.workflow     extractor model_backed_unstructured_runtime stopped (cause logged above)  source=examples/data_to_kg/sample.txt
ERROR   construction_pipeline.workflow     construction run stopped (cause logged above)  run_id=run_6b8e9c1cfe47fbcccd6b
kg-construct stopped (cause logged above)
```

- **The CLI then exits** with status 1; run again with `--log-level DEBUG` for the traceback.
- **To keep going instead:** with `production.continue_on_error: true` a failing source or component is logged as a warning (`..._skipped`), recorded in the manifest and quarantine, and the run goes on.

## 🧾 JSON logs

`--log-format json` (or `KG_LOG_FORMAT=json`) writes one object per line, with the same information as fields:

```json
{"edges": 5, "event": "step_completed", "level": "INFO", "logger": "knowledge_graphs.construction_pipeline.workflow", "message": "build graphs done in 4ms", "nodes": 11, "rdf_triples": 224, "seconds": 0.004, "step": "build graphs", "timestamp": "2026-12-16T11:15:51.930262+00:00"}
```

- **`event`** is one of `step_started`, `step_completed`, `step_failed` and `step_stopped`, or a named event such as `workflow_started`, `publication_gate` or `technique_failed`.
- **Personal data:** with `production.logging.redact_pii: true` (the default), string values are passed through the PII redaction policy; identifiers (`run_id`, `*_id`, `model`, `step` and the like) are left as they are.

## 🛠️ Failures and their fixes

Most of these are also caught by `kg-doctor` before a run starts.

| Message | Cause | Fix |
|---|---|---|
| `ollama: cannot reach http://localhost:11434/api/chat (Connection refused)` | Ollama is not running | `ollama serve`, or set `OLLAMA_BASE_URL` |
| `ollama: model 'X' is not available` | the model is not pulled | `ollama pull X` |
| `X is not in the Hugging Face cache` | a local model is missing; the library never downloads | `hf download X` |
| `the API key was refused (HTTP 401)` | a hosted provider rejected the key | check the variable named in `api_key_env` |
| `Neo4j ... ServiceUnavailable` | Neo4j is not running | `docker compose up -d neo4j` |
| `Neo4j at ... has no n10s (neosemantics) procedures` | the container was created before `NEO4J_PLUGINS` was set | `docker compose up -d --force-recreate neo4j` |
| `n10s refused the RDF import (...)` | n10s answered `KO`; the parentheses hold its reason | do what the reason says, then write the graph again |
| `Neo4j ... AuthError` | credentials differ from `compose.yaml` | `NEO4J_USER` / `NEO4J_PASSWORD` (default `neo4j` / `knowledge-graphs`) |
| `cannot import: ...` | the package is not installed in this environment | `pip install -e .` |
| `source_name=... cannot rename the file ...` | `source_name` was passed with a file path | pass the path itself in the form you want recorded |
| `fixture_sha256 mismatch: declared=..., actual=...` | an evaluation suite was edited | if the edit was intended, put the `actual=` value in `fixture_sha256` |
| `... must resolve exactly one source node; resolved=[]` | the suite's node ids do not match the graph | the graph's ids changed (a modelling change); update the suite, then its digest |
| `construction_profile ... Fix: pass an evaluation suite whose construction_profile is ...` | a structured suite on text, or the reverse | use `configs/graph_evaluation_suite.sample_csv.yaml` for tables, `..._text.yaml` for text |
| `Error: command buffer exited with error status` and `Insufficient Memory`, on a Mac | the graphics chip's memory was full and it left a calculation out. A model then returns wrong numbers without an error. Search models are checked and need nothing from you; `make bench` stops the run; other models are not checked | do the step again with other programs that use the chip closed, or give a model in Ollama a smaller window: `sampling: {context_window: 4096}` |
| `the graphics chip left out a calculation ... doing N items again on the CPU` | the same, noticed by the check on search models | the numbers are right. To make it fast again, do what the row above says |
| `DBpedia Lookup unreachable` | lookup.dbpedia.org is down or blocked | use the Wikidata linker, or retry later |

## 🚦 Publication gate

`PublicationGateError` means the publishing workflow built the graph but will not publish it. The message separates what was measured and fell short from what was never measured:

| The message says | It means | Fix |
|---|---|---|
| **quality below threshold**, **intended uses failed** | measured, and short of the requirement; the message names the metric, its value and the requirement | build the same graph with `construct_kg()` to see every metric, then fix the data, the declarations or the technique |
| **quality families with no evidence**, **intended uses with no evaluation cases** | nothing was supplied to measure them | pass `graph_evaluation_suite=` a sealed suite for the data |
| **held-out claim evaluation failed or did not run** | text only: the model-backed runtime is scored on the packaged held-out set, and it must pass | a stronger model under `llm:`, or a fix to the extraction |

- **Expected on a draft:** `construct_kg` always fails `quality` on `idempotence` and `operational`, because it does not replay the build; only the publishing workflow can prove those.
- **The five gates** are listed in [construction.md](construction.md#-the-publication-gate).

## 🔍 When a number looks wrong

| Symptom | Likely cause |
|---|---|
| `citation_f1 = 0` while the paths and answers are right | the source name differs from the one the suite was sealed with. Source ids hash the name, so run from the repository root with repository-relative paths. With PII redaction on, citations point at the redacted snapshot, which is `DERIVED_FROM` the file |
| vector latency of several seconds on the first query | an older build timed the model load. The evaluation now loads the model and embeds the nodes in an untimed `prepare` step |
| `llm_ollama` contributes 0 claims | the model answered NONE for every pair. Look at the DEBUG lines (`relation_statement@1/... -> None`) and try a larger model |
| the LLM graph extractor returns sentences as entities | a small model (`qwen3:1.7b`) does this; set a larger model under `llm:`. [benchmarks.md](benchmarks.md) plans how models will be compared on it |
| two runs of the same file give different ids | the path was spelled differently and the table is undeclared. Declare the table under `structured.tables`, or always pass the same path |

<!-- pager -->

---

← [🧪 Testing](testing.md) · ↑ [📖 Guide](README.md) · [🚦 Status](status.md) →

<!-- /pager -->
