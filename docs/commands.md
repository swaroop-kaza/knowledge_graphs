<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · **[📖 Guide](README.md)**

<!-- /nav -->

# ⌨️ Commands

Every command in the repository: what it does, what it needs running, and where it writes. Run them from the repository root. `make help` prints the short list.

- [🖥️ Set up and check the machine](#️-set-up-and-check-the-machine)
- [🕸️ Build graphs](#️-build-graphs)
- [🧠 Serve a graph to an agent](#-serve-a-graph-to-an-agent)
- [🤖 Call a language model](#-call-a-language-model)
- [📚 Research, catalog and atlas](#-research-catalog-and-atlas)
- [📏 Benchmarks](#-benchmarks)
- [✅ Tests and checks](#-tests-and-checks)
- [🔒 Security](#-security)
- [📖 Documentation](#-documentation)
- [📜 Scripts](#-scripts)
- [🎛️ Options every tool shares](#️-options-every-tool-shares)

Needs, in the tables below: **Ollama** means `ollama serve` with the default model pulled; **models** means the Hugging Face models from [getting-started.md](getting-started.md#-4-get-the-models); **Neo4j** means `docker compose up -d neo4j`.

## 🖥️ Set up and check the machine

| Command | What it does | Needs |
|---|---|---|
| `make venv` | creates `.venv` with Python 3.12 | |
| `make install` | installs the package in editable mode with the dev and notebook tools, and creates the `kg-*` commands | network, once |
| `make doctor` or `kg-doctor` | checks Python, packages, models, Ollama, Neo4j, Memgraph and Ladybug; every problem is printed with the command that fixes it (`--json` for machine-readable output) | |
| `docker compose up -d neo4j` | starts Neo4j at bolt://localhost:7687 (browser at http://localhost:7474), with the n10s plugin | Docker |
| `docker compose --profile memgraph up -d memgraph` | starts Memgraph at bolt://localhost:7688 (optional) | Docker |
| `docker compose down` | stops them; the data stays in the `neo4j-data` volume | |
| `ollama pull qwen3:1.7b-q4_K_M` | fetches the default language model | Ollama |

If a `kg-*` command is not found, run `make install` again: the install is what creates them. Each one also runs as a module, for example `python -m knowledge_graphs.cli.construct`.

## 🕸️ Build graphs

| Command | What it does | Needs | Writes |
|---|---|---|---|
| `kg-construct --input FILE --source-type TYPE --output graph.json [--config FILE] [--technique NAME] [--evaluation-suite FILE]` | builds a draft graph from one file and evaluates it | models and Ollama for text | the property graph at `--output`, and next to it the RDF graph, evidence graph, Cypher, quality report and intended-use report |
| `make quickstart` | builds draft graphs from the sample CSV and text and prints one JSON summary ([examples/README.md](../examples/README.md#-quickstart) explains each field) | models, Ollama | nothing on disk |
| `make product-smoke` | runs `kg-construct` on both samples with their evaluation suites | models, Ollama | `data/processed/data_to_kg_*` |
| `kg-replay-deadletters --dead-letter-path FILE --store STORE [--dry-run]` | retries graph-store writes that failed and were kept as dead letters | the store | the store |

`--source-type` is one of: `csv`, `excel`, `sql`, `json`, `api`, `api_response`, `structured_api`, `xml`, `jsonld`, `event_payload`, `logs`, `html`, `webpage`, `text`, `markdown`, `pdf`, `email`, `chat_transcript`, `report`, `scientific_paper`. [construction.md](construction.md#️-formats-and-techniques) says which technique each one uses.

## 🧠 Serve a graph to an agent

| Command | What it does | Needs | Writes |
|---|---|---|---|
| `kg-mcp graph.json [--terms FILE] [--policy FILE] [--role ROLE] [--memory FILE [--remember]] [--log FILE]` | offers a graph to an agent as read-only tools, over the Model Context Protocol. The agent's program starts it; [agents.md](agents.md#-connect-an-agent) has the settings and every option | the embedding model; Ollama with `--memory` | the log and the memory, if named |

## 🤖 Call a language model

| Command | What it does |
|---|---|
| `kg-llm list` | lists the providers, model families and prompt tasks |
| `kg-llm plan --provider P --model M TASK key=value ...` | shows exactly the request a call would send, without sending it |
| `kg-llm ask --provider P --model M TASK key=value ...` | runs one prompt and prints the single answer |

[llm-providers.md](llm-providers.md) explains providers, model families and prompts.

## 📚 Research, catalog and atlas

| Command | What it does | Writes |
|---|---|---|
| `make research` | reads `research/*.docx`, classifies every source onto the taxonomy, and recomputes the findings, build order and intake report, and writes the atlas's views as Markdown for GitHub (`findings.md`, `landscape.md`, `capabilities/`, `sources.md`, `plan.md`), then runs `make docs` (about 40 seconds) | `catalog/generated/`, `atlas/data/` |
| `make check` | validates the taxonomy and the technique registry (fast) | nothing |
| `make next` | prints the capabilities that are ready to work on (everything they depend on is implemented), in build order, with the techniques each still lacks | nothing |
| `make atlas` | serves the website at http://127.0.0.1:8781/atlas/: the research, the plan, this guide and the benchmark results in one place | nothing |

## 📏 Benchmarks

Each benchmark is a spec in `benchmarks/<id>/spec.yaml`; [benchmarks.md](benchmarks.md) explains how a run becomes a conclusion.

| Command | What it does | Needs | Writes |
|---|---|---|---|
| `make bench BENCH=<id> ARGS=--dry-run` | checks that the spec's dataset files match their recorded digests, that every technique is registered and that every model is in the local cache; runs nothing | nothing | nothing |
| `make bench BENCH=<id>` | runs the spec on the development split, for piloting and tuning | the spec's models and data | `reports/benchmarks/<id>/<date>_dev/` |
| `make bench BENCH=<id> ARGS='--split test'` | runs the spec on the test split; refused if this spec version already used it | the spec's models and data | `reports/benchmarks/<id>/<date>_test/`, with `conclusion.md` |
| `python -m knowledge_graphs.benchmarks list` | lists the committed specs (`make bench` without `BENCH` does the same) | nothing | nothing |

## ✅ Tests and checks

| Command | What it does | Time | Needs |
|---|---|---|---|
| `make test` | the fast tier, with small stand-ins for models | about 45 s | nothing |
| `make test-real` | the real tier: real models, Ollama and Neo4j, no stand-ins | about 30 s | models (and REBEL), Ollama, Neo4j |
| `make quality` | ruff (with the bandit security rules), mypy, vulture (dead code), duplicated code (`scripts/check_duplication.py`), config examples, docs (Markdown and HTML), notebook hygiene and coverage | about 1 min | nothing |
| `make verify` | `make check`, `make test` and `make product-smoke` | about 1 min | models, Ollama |
| `make all-checks` | `make quality` and `make verify` | a few minutes | models, Ollama |
| `make docs-check` | the Markdown checks plus whether the atlas's copy and every page's navigation are up to date | seconds | nothing |
| `make config-check` | loads every example config | seconds | nothing |
| `make notebook-check` | notebooks are stored without outputs, and together use every technique | seconds | nothing |
| `make package-check` | builds the package and checks it with twine | seconds | nothing |
| `make clean` | removes caches and build output | | |

[testing.md](testing.md) explains what each tier proves.

## 🔒 Security

[SECURITY.md](../SECURITY.md) lists every check, including the ones that only run on GitHub.

| Command | What it does | Time | Needs |
|---|---|---|---|
| `make security` | ruff's security rules (bandit), then `make audit` and `make workflow-check` | about 30 s | the network |
| `make audit` | pip-audit: fails when a package in `requirements/ci.txt` (what CI installs) has a published vulnerability, except the ones [SECURITY.md](../SECURITY.md#-accepted-exceptions) accepts | about 10 s | the network |
| `make lock` | rewrites `requirements/ci.txt` and `requirements/tools.txt`, the versions and SHA-256 hashes CI installs, at the newest releases `pyproject.toml` allows; run it after changing a dependency | seconds | [uv](https://docs.astral.sh/uv/), the network |
| `make workflow-check` | zizmor: unpinned actions, excess permissions and other mistakes in `.github/workflows/` | seconds | nothing |
| `make updates` | lists dependency releases outside the ranges in `pyproject.toml` or newer than the lock, and newer releases of the pinned actions; the weekly *Dependency updates* workflow puts the same list in one issue | about 20 s | the network |

## 📖 Documentation

| Command | What it does |
|---|---|
| `make docs` | regenerates [techniques.md](techniques.md) from the registry, then compiles every documentation page and the benchmark results into `atlas/data/docs.json`, which the atlas shows as its Guide, Plan, Concepts and measured findings, and writes the atlas's navigation into every Markdown page for GitHub (the bar at the top, a section's pages, the pager at the bottom) |
| `make docs-check` | fails if a link or anchor is broken, a page is unreachable from the README, a paragraph is wrapped over several lines, or `techniques.md` or `atlas/data/docs.json` differs from what `make docs` would write; CI runs it too |

Read the documentation on GitHub or in the atlas (`make atlas`): both show the same Markdown, and the atlas's menus are the tables in [README.md](README.md). Served by `make atlas`, links to source files work as well.

## 📜 Scripts

| Script | What it does |
|---|---|
| [`build_docs.py`](../scripts/build_docs.py) | `make docs`: the generated pages (the technique list, the progress page) and the atlas's copy of every page (`--check` only compares) |
| [`check_markdown_docs.py`](../scripts/check_markdown_docs.py) | links, anchors, reachability and one-line paragraphs in every Markdown file |
| [`check_config_examples.py`](../scripts/check_config_examples.py) | loads every file in `configs/` |
| [`check_duplication.py`](../scripts/check_duplication.py) | fails on a structural clone (a function of six or more statements with the same shape as another) or a six-line block copied between files, unless the script's `ALLOWED` list names it with a reason (`--report` prints every finding) |
| [`check_notebook_hygiene.py`](../scripts/check_notebook_hygiene.py) | notebooks are saved without outputs or machine-specific metadata |
| [`check_notebook_coverage.py`](../scripts/check_notebook_coverage.py) | every registered technique is used in some notebook (`--report` prints the map) |
| [`download_experiment_datasets.py`](../scripts/download_experiment_datasets.py) | downloads the public datasets into `data/external/experiment_datasets/` and records names, sizes and digests in a manifest; `--only entity_matching` fetches one source |
| [`fetch_wikidata_slice.py`](../scripts/fetch_wikidata_slice.py) | copies a few hundred Wikidata entities into `data/external/`, slowly and resumably, for `wikidata_slice`; sends only public names and entity ids |
| [`check_question_answering.py`](../scripts/check_question_answering.py) | asks 62 questions about the Chinook database and compares the answers with SQL ([questions.md](questions.md#-how-well-it-works)); with `--questions business.yaml --terms` it asks 30 business questions through defined terms ([governance.md](governance.md#-how-well-it-works)); needs Ollama |
| [`check_fact_verification.py`](../scripts/check_fact_verification.py) | checks 45 claims about the same database, by lookup and, with `--model`, as sentences read by a language model ([questions.md](questions.md#-how-well-it-works)) |
| [`check_agent_memory.py`](../scripts/check_agent_memory.py) | tells the memory eleven statements and asks what was true on ten dates ([agents.md](agents.md#-how-well-the-memory-works)); needs Ollama |

## 🎛️ Options every tool shares

| Option | Environment variable | Effect |
|---|---|---|
| `--log-level LEVEL` | `KG_LOG_LEVEL` | `DEBUG`, `INFO` (the default) or `WARNING`; `INFO` shows each step with counts and time; `DEBUG` adds every model call |
| `--log-format FORMAT` | `KG_LOG_FORMAT` | `text` (the default) or `json`; `json` writes one JSON object per line |

[getting-started.md](getting-started.md#-environment-variables) lists every environment variable, and [troubleshooting.md](troubleshooting.md#-reading-a-run) explains how to read the log.

<!-- pager -->

---

← [🧠 Giving an agent a graph and a memory](agents.md) · ↑ [📖 Guide](README.md) · [🗂️ Repository map](repo-map.md) →

<!-- /pager -->
