<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · **[📖 Guide](README.md)**

<!-- /nav -->

# 🧪 Testing

There are two kinds of test run:

| | The fast tier | Everything else |
|---|---|---|
| What | `make test` | the real tier, the notebooks, the examples and the benchmarks |
| Proves | the code is correct | the techniques work with the real models and services |
| Models and services | small stand-ins, only in `tests/` | the real ones, on your machine |
| Time | under a minute | minutes, depending on the models |
| A missing model or service | not needed | a failure that names its fix, never a skip |

- [The tiers](#-the-tiers)
- [Where stand-ins are allowed](#-where-stand-ins-are-allowed)
- [Running the real tier](#-running-the-real-tier)
- [Running the notebooks](#-running-the-notebooks)
- [Quality checks](#-quality-checks)

## 🪜 The tiers

| Tier | Command | What it proves | Models and services |
|---|---|---|---|
| Traceability (`tests/test_traceability.py`) | `make test` | every variant matches the taxonomy, cites catalog sources, lives next to its port and has a contract suite | none |
| Contract (`tests/capabilities/test_<capability>_contract.py`) | `make test` | the port's invariants (shapes, determinism, order independence, refusal of bad input) for every variant | stand-ins |
| Golden and pitfall (`tests/capabilities/test_<technique>.py`) | `make test` | hand-computed outputs on tiny inputs; one regression test per pitfall the sources document | stand-ins |
| Workflow and API (`tests/test_*.py`) | `make test` | construction, evaluation, the publication gate, logging, config loading, CLIs | stand-ins, embedded Ladybug |
| Real (`tests/real/`) | `make test-real` | the same paths with the real models and stores: the model-backed text runtime, REBEL, the publishing workflow on Neo4j, store round trips, the query contract on Neo4j, RDF import through n10s, semantic search, neural resolvers, `kg-llm` | real: Ollama, Hugging Face cache, Neo4j with n10s |
| Notebooks (`notebooks/`) | see below | every registered technique, run end to end with real output | real |
| Benchmarks (`benchmarks/`) | `make bench BENCH=<id>` ([benchmarks.md](benchmarks.md)) | which technique, model and representation is best, with confidence intervals | real |

- **`make test`** runs `pytest` with `-m 'not real'` (set in `pyproject.toml`).
- **`make test-real`** runs `pytest -m real tests/real`; every test under `tests/real/` gets the `real` marker automatically.

## 🎭 Where stand-ins are allowed

- **Only** in the fast tier, and only in `tests/`.
- **Never** in the library, the examples, the notebooks, the scripts or the benchmarks.

| Stand-in | Where | Replaces | Why it is enough there |
|---|---|---|---|
| `scripted_llm` (`knowledge_graphs.llm.testing`) | technique unit tests | the model's answer only | the real provider, model profile and prompt YAML are still resolved and rendered, so the request shape is tested |
| recording transport | `tests/test_llm_providers.py` | the HTTP call | pins each provider API's exact request payload |
| `HashVectorStandIn` (`tests/conftest.py`) | every non-`real` test, through an autouse fixture | MiniLM in the evaluation's vector backend | ranks by token overlap; the evaluation logic around it is what the fast tests check |
| `FakeMentionBackend`, `FakeRelationBackend` (`tests/capabilities/test_model_providers.py`) | unit tests of the model-backed detectors, passed as their `backend=` | GLiNER, BERT, spaCy and RelEx inference | the detectors' span alignment, label mapping and evidence logic is what is tested |
| `VerbExtractor` (`tests/capabilities/test_agent_memory_contract.py`) | the memory contract | a language model that extracts facts | a few verbs between two names give the facts whose times, merging and forgetting are tested; `tests/real/test_governed_answers_models.py` uses the real one |
| `WordCounts` (`tests/capabilities/test_graphrag_contract.py`) | the contracts of the retrievers, the agent tools and the memory | MiniLM | equal words get equal vectors, which is enough to test what a retriever does with an encoder; `tests/real/test_graphrag_models.py` uses the real one |

Adding a stand-in:

- give it the smallest surface that lets the test run;
- keep it in `tests/`;
- make sure a real-tier test covers the same path with the real thing.

## 🔌 Running the real tier

```bash
ollama serve                       # if the desktop app is not running
docker compose up -d neo4j
make doctor                        # every line should be ok (Memgraph may warn)
make test-real
```

| | |
|---|---|
| Time | about 30 seconds for 34 tests on an M4 Pro |
| Needs | the default models from [getting-started.md](getting-started.md#-4-get-the-models), the REBEL model, and the n10s plugin that `compose.yaml` installs |
| Another model | set `KG_REAL_OLLAMA_MODEL` to run it against another Ollama model |

## 📓 Running the notebooks

- **Stored without outputs:** `make notebook-check` enforces it.
- **Every technique covered:** `scripts/check_notebook_coverage.py` fails if a registered technique is not used in some notebook; it currently reports 115 of 115.
- **Services:** the same as the real tier; notebook 10 needs Neo4j.
- **Kernel:** the notebooks use the kernel named `python3`. It has to be this project's `.venv`; with another Python, a notebook stops at the first missing package.

To run one end to end with the real models:

```bash
cd notebooks
jupyter nbconvert --to notebook --execute 04_text_extraction_gliner_ollama_labels.ipynb --output-dir /tmp/notebooks
```


## ✅ Quality checks

```bash
make quality      # ruff, mypy, vulture (dead code), duplicated code, config examples, markdown links and layout, notebook hygiene and coverage
make verify       # registry check + fast tests + product smoke (kg-construct on the CSV and text samples)
make all-checks   # quality + verify + the research comparison smoke
make security     # ruff's security rules, pip-audit on the locked packages, zizmor on the workflows
```

- **`scripts/check_markdown_docs.py`** checks that every link in every Markdown file resolves (files and anchors) and that each paragraph is one line.
- **`tests/test_repository_hygiene.py`** fails when a workflow uses an action not pinned to a full commit, installs a package not pinned by hash, starts with more than read access, or keeps the checkout's token; when `requirements/ci.txt` no longer matches `pyproject.toml`; and when a policy file such as `SECURITY.md` is missing.
- **`make docs-check`** also fails when `docs/techniques.md` or the atlas's copy of the pages differs from what `make docs` would write; CI runs it.

<!-- pager -->

---

← [🤖 Calling LLMs](llm-providers.md) · ↑ [📖 Guide](README.md) · [🩺 Logging and troubleshooting](troubleshooting.md) →

<!-- /pager -->
