<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · **[📖 Guide](README.md)**

<!-- /nav -->

# 🗂️ Repository map

Every folder, what is in it, and whether you edit it by hand or a command writes it. Use it to find where something lives. [overview.md](overview.md) explains how the parts work together.

- [Top level](#-top-level)
- [The library: src/knowledge_graphs](#-the-library-srcknowledge_graphs)
- [Tests](#-tests)
- [What Git keeps and what stays on your machine](#-what-git-keeps-and-what-stays-on-your-machine)

## 📁 Top level

| Path | What it holds | Written by |
|---|---|---|
| [`README.md`](../README.md) | the front page: what the repository is, a quick start, and the reading order | hand |
| [`Makefile`](../Makefile) | every common command (`make help` lists them; [commands.md](commands.md) explains each) | hand |
| [`pyproject.toml`](../pyproject.toml) | the package, its dependencies, the `kg-*` command-line tools, and the settings for pytest, ruff and mypy | hand |
| [`requirements/`](../requirements/) | `ci.txt`, every package CI installs at one version with its SHA-256 hashes, and `tools.txt`, the few a small workflow job needs (from `tools.in`) | `make lock` |
| [`compose.yaml`](../compose.yaml) | Neo4j (with the n10s plugin for RDF import) and, optionally, Memgraph, in Docker | hand |
| [`research/`](../research/) | the five research appendices (Word documents of links) the catalog is built from | hand (new research is added here) |
| [`catalog/`](../catalog/) | by hand: `taxonomy.yaml` (the map of layers, capabilities and techniques), `conclusions.yaml` (the research findings) and `progress.yaml` (the pieces of work behind [progress.md](progress.md)); `generated/` is written by `make research`, including the atlas's views as Markdown for GitHub (`findings.md`, `landscape.md`, `capabilities/`, `sources.md`, `plan.md`) | hand and `make research` |
| [`atlas/`](../atlas/) | the repository's one website: `index.html`, `app.js` and `styles.css`, which show the research data (`data/atlas.json` and `data/sources.json`, written by `make research`) and this documentation with the benchmark results (`data/docs.json`, written by `make docs`) | hand, `make research` and `make docs` |
| [`src/knowledge_graphs/`](../src/knowledge_graphs/) | the library; see [below](#-the-library-srcknowledge_graphs) | hand |
| [`configs/`](../configs/) | example configuration files; each is loaded by `make quality`, so none can go stale | hand |
| [`examples/`](../examples/README.md) | three small sample inputs (CSV, JSON, text) with the script that runs them, sets of questions, claims and conversations with known answers, and example business terms with a policy | hand |
| [`notebooks/`](../notebooks/README.md) | thirteen notebooks that together run every implemented technique | hand, stored without outputs |
| [`scripts/`](../scripts/) | checks, the dataset downloader and the docs builder; [commands.md](commands.md#-scripts) lists each | hand |
| [`benchmarks/`](../benchmarks/) | `datasets.yaml` (one card per dataset: files with SHA-256 digests, split seed and sizes, fetch command) and one `<id>/spec.yaml` per benchmark, each written before it runs | hand |
| [`reports/`](../reports/README.md) | benchmark results, one folder per run under `benchmarks/<id>/`, each written by `make bench` | commands |
| [`data/`](../data/) | local workspace: [`external/`](../data/external/README.md) for downloaded datasets, [`processed/`](../data/processed/README.md) for outputs | commands |
| [`docs/`](README.md) | these pages, and `docs/images/` for the diagrams. The atlas shows the same pages as its Guide, Plan and Concepts, from `atlas/data/docs.json` (written by `make docs`) | hand, except `techniques.md` (`make docs`) |
| [`tests/`](../tests/) | the tests; see [below](#-tests) | hand |
| [`.github/`](../.github/) | the workflows (tests, security, CodeQL, OpenSSF Scorecard and the weekly dependency updates), the code owner, the issue forms and the pull request template | hand |

## 📦 The library: src/knowledge_graphs

| Package | What it does | Main files |
|---|---|---|
| [`capabilities/`](../src/knowledge_graphs/capabilities/) | the techniques: one folder per capability, each with `port.py` (its interface) and one module per technique; [techniques.md](techniques.md) lists them all | `construction_pipeline/` holds the workflow (`api.py`, `workflow.py`, `config.py`) |
| [`core/`](../src/knowledge_graphs/core/) | the registry: `@variant(...)` registers a technique and refuses duplicates; `discover()` finds them all | `registry.py`, `errors.py` |
| [`domain/`](../src/knowledge_graphs/domain/) | the data types every technique passes around: a source, an entity, a relation, a claim, its evidence, and the graph shapes | `models.py`, `evidence.py`, `claim.py`, `graph_objects.py`, `policy.py` |
| [`llm/`](../src/knowledge_graphs/llm/) | the language-model client: one `LLM` class, a plugin per provider, and single-answer prompts; [llm-providers.md](llm-providers.md) | `client.py`, `providers/`, `__main__.py` (`kg-llm`) |
| [`resources/`](../src/knowledge_graphs/resources/) | data shipped with the package: the provider, model-family and prompt YAML files (`llm/`), the governed ontology for text, and the held-out claim answers the publishing gate scores against | `llm/`, `governed_unstructured_ontology.yaml`, `unstructured_claims_gold_v1.json` |
| [`runtime/`](../src/knowledge_graphs/runtime/) | what talks to the machine: logging, loading models from the local cache only, the default model choices, and the store connections and service addresses (Neo4j, Ladybug, Ollama) | `logs.py`, `model_contracts.py`, `model_factory.py`, `neo4j.py`, `ladybug.py`, `services.py` |
| [`cli/`](../src/knowledge_graphs/cli/) | the command-line tools `kg-construct`, `kg-mcp`, `kg-doctor` and `kg-replay-deadletters` | one module per tool |
| [`research/`](../src/knowledge_graphs/research/) | the catalog builder behind `make research`, `make check` and `make next` | `docx_index.py`, `classify.py`, `insights.py`, `catalog.py`, and `pages.py`, `capability_pages.py`, `markdown.py` and `charts.py` for the Markdown copies of the atlas's views |
| [`benchmarks/`](../src/knowledge_graphs/benchmarks/) | the one benchmark harness behind `make bench`: it validates a spec, checks the data and models, runs every technique on the same items and writes the results. It holds no model or scoring code | `spec.py`, `runner.py`, `analysis.py`, `report.py`, and one module per kind of task in `tasks/` |
| [`common/`](../src/knowledge_graphs/common/) | small shared helpers: batching, files, HTTP, text, vectors | |

## 🧪 Tests

| Path | What it covers |
|---|---|
| [`tests/capabilities/`](../tests/capabilities/) | one contract suite per capability (every technique of that capability must pass it) and golden tests per technique |
| [`tests/test_*.py`](../tests/) | the workflow, evaluation, the publishing gate, logging, configs, the command-line tools and the docs checker |
| [`tests/real/`](../tests/real/) | the real tier: the same paths with the real models, Ollama and Neo4j (`make test-real`) |
| [`tests/research/`](../tests/research/), [`tests/core/`](../tests/core/) | the catalog builder and the registry |
| [`tests/fixtures/`](../tests/fixtures/) | small inputs with known answers used by the tests |

[testing.md](testing.md) explains the tiers and where a stand-in for a model is allowed.

## 💾 What Git keeps and what stays on your machine

| Stays local (ignored by Git) | Why |
|---|---|
| `.venv/` | your Python environment |
| `data/external/experiment_datasets/` | downloaded public datasets; [`download_experiment_datasets.py`](../scripts/download_experiment_datasets.py) fetches them again |
| `data/processed/*` | outputs of runs (graphs, reports, dead letters); they may contain source text |

Models are not in the repository either. They live in the Hugging Face cache and in Ollama, and [getting-started.md](getting-started.md#-4-get-the-models) lists the commands that fetch them.

<!-- pager -->

---

← [⌨️ Commands](commands.md) · ↑ [📖 Guide](README.md) · [🤖 Calling LLMs](llm-providers.md) →

<!-- /pager -->
