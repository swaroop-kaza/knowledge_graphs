<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · **[📖 Guide](README.md)**

<!-- /nav -->

# 🚀 Getting started

This page takes you from a fresh clone to a graph you built and evaluated yourself.

- **Everything is local:** language models through Ollama, MLX and Transformers; GLiNER, spaCy and sentence-transformers; Neo4j in Docker and Ladybug inside Python.
- **Nothing is mocked** outside the fast unit tests.
- **About six steps**, shown below; each section of this page is one of them.

![From a fresh clone to a first graph in six steps: install, check the machine, start the services, get the models, build a first graph, explore](images/setup-path.svg)

- [1. Install](#-1-install)
- [2. Check the machine](#-2-check-the-machine)
- [3. Start the services](#-3-start-the-services)
- [4. Get the models](#-4-get-the-models)
- [5. Build a first graph](#️-5-build-a-first-graph)
- [6. Notebooks, examples and the atlas](#-6-notebooks-examples-and-the-atlas)
- [Environment variables](#-environment-variables)

## 📦 1. Install

You need:

- Python 3.11 or newer;
- Docker and [Ollama](https://ollama.com);
- Apple Silicon for MLX models (everything else runs on macOS or Linux).

```bash
python3 -m venv .venv
make install
```

`make install` runs `pip install -e . --group all`, which installs:

| Part | What it contains |
|---|---|
| the package | every runtime dependency; all are required, none are optional extras |
| the `dev` group | pytest, ruff, mypy, vulture, build, and the docs builder's Markdown renderer |
| the `notebook` group | Jupyter |
| the command-line tools | `kg-construct`, `kg-doctor`, `kg-llm`, `kg-replay-deadletters` |

- **Library only:** use `pip install -e .` instead.
- **A `kg-*` command is not found:** run `make install` again.
- **You moved the repository folder:** run `make install` again, because an editable install records the folder's path.

## 🩺 2. Check the machine

```bash
make doctor        # or: kg-doctor, kg-doctor --json
```

```
kg-doctor: 6 ok, 1 warning(s), 0 failed
  ok    python    Python 3.12.9
  ok    packages  20 required packages import
  ok    models    6 default models in the Hugging Face cache
  ok    ollama    qwen3:1.7b-q4_K_M at http://localhost:11434
  ok    neo4j     bolt://localhost:7687 (Neo4j/5.26.28)
  warn  memgraph  bolt://localhost:7688 unreachable (ServiceUnavailable); needed only for graph-store ingestion and its notebooks
                  fix: `docker compose --profile memgraph up -d memgraph`
  ok    ladybug   embedded database opens (ladybug 0.16.1)
```

- Every line that is not `ok` carries the command that fixes it.
- A `fail` makes `kg-doctor` exit 1.
- Neo4j and Memgraph are only warnings, because the library runs without them; the publishing workflow, notebook 10 and the graph-store benchmark S1 need Neo4j.

## 🐳 3. Start the services

```bash
docker compose up -d neo4j                          # bolt://localhost:7687, browser http://localhost:7474
docker compose --profile memgraph up -d memgraph    # optional, bolt://localhost:7688
docker compose down                                 # stop them (data stays in the neo4j-data volume)
```

| Service | Notes |
|---|---|
| Neo4j | the credentials in [`compose.yaml`](../compose.yaml) (`neo4j` / `knowledge-graphs`) match the defaults in `src/knowledge_graphs/runtime/services.py`; if you change them, set `NEO4J_USER` and `NEO4J_PASSWORD` too |
| The n10s plugin | `compose.yaml` installs neosemantics for RDF import (`NEO4J_PLUGINS`); Neo4j downloads it from GitHub when it creates the container, so the first `docker compose up` needs network access |
| Ollama | runs as its own service: `ollama serve` (the desktop app starts it for you) |

## 🧠 4. Get the models

The library never downloads a model:

- it loads from the local caches only (`HF_HUB_OFFLINE=1` is set before any Hugging Face import);
- a missing model stops the run with the exact command to fetch it.

Fetch the defaults once:

```bash
ollama pull qwen3:1.7b-q4_K_M
hf download gliner-community/gliner_small-v2.5
hf download microsoft/deberta-v3-small  # GLiNER's tokenizer
hf download knowledgator/gliner-relex-large-v1.0
hf download dslim/bert-base-NER
hf download spacy/en_core_web_sm
hf download sentence-transformers/all-MiniLM-L6-v2
hf download cross-encoder/stsb-roberta-base
```

| Model | Used for |
|---|---|
| `qwen3:1.7b-q4_K_M` (Ollama) | the default language model, set under `llm:` (provider and model); see [llm-providers.md](llm-providers.md) |
| `gliner-community/gliner_small-v2.5`, with `microsoft/deberta-v3-small` | GLiNER entity extraction |
| `knowledgator/gliner-relex-large-v1.0` | GLiNER RelEx relation extraction (`gliner_relation_extractor` and `gliner_relex_claim_extractor`) |
| `dslim/bert-base-NER` | the BERT entity extractor |
| `spacy/en_core_web_sm` | the spaCy entity extractor |
| `sentence-transformers/all-MiniLM-L6-v2` | embeddings: the embedding resolver and vector search |
| `cross-encoder/stsb-roberta-base` | the cross-encoder resolver |

- **Where the defaults come from:** `ModelSettings` in `src/knowledge_graphs/runtime/model_factory.py`; override any of them under `unstructured:` in a config file.
- **REBEL (optional):** `hf download Babelscape/rebel-large --exclude pytorch_model.bin`, about 1.6 GB; without `--exclude` it also fetches a second copy of the weights that is never loaded.
- **More Ollama or MLX models (optional):** only for the model comparison in [benchmarks.md](benchmarks.md).

## 🕸️ 5. Build a first graph

From the command line, on the bundled sample CSV:

```bash
kg-construct --input examples/data_to_kg/sample.csv --source-type csv \
  --config configs/data_to_kg_complete.example.yaml \
  --output data/processed/sample_graph.json
```

- **It writes** the property graph plus RDF, the evidence graph, Cypher, and the quality and intended-use reports next to it.
- **It logs** every step on stderr with its counts and time; [troubleshooting.md](troubleshooting.md) explains how to read it.

From Python:

```python
from knowledge_graphs.capabilities.construction_pipeline.api import construct_kg

result = construct_kg("examples/data_to_kg/sample.csv", source_type="csv",
                      config="configs/data_to_kg_complete.example.yaml")
result.property_graph        # nodes and edges, each with exact evidence
result.quality_report        # formation, structure, category ... families
result.intended_use_report   # SQL-like, traversal, GraphRAG, vector, link prediction, recommendation, reasoning
result.publication_gate      # what would block publishing, and why
```

- **A draft:** `construct_kg` always gives you the graph and every metric. Publishing goes through a stricter workflow that replays the build and reads the graph back from Neo4j; [construction.md](construction.md) explains both.
- **Paths:** run from the repository root with repository-relative paths. Source ids hash the source name, and the sample evaluation suites were sealed against names like `examples/data_to_kg/sample.csv`.

## 📓 6. Notebooks, examples and the atlas

```bash
make quickstart                    # CSV and text samples end to end, with a summary
jupyter lab notebooks/             # thirteen notebooks, one per area; see notebooks/README.md
make atlas                         # research atlas and documentation at http://127.0.0.1:8781/atlas/
```

| Where | What you find |
|---|---|
| [`notebooks/README.md`](../notebooks/README.md) | which notebook runs which technique; together they run every registered technique (`make notebook-check` fails if one is missing) |
| [`examples/README.md`](../examples/README.md) | the example scripts and sample inputs |
| [commands.md](commands.md) | every other command |

## 🔧 Environment variables

| Variable | Default | Effect |
|---|---|---|
| `KG_LOG_LEVEL` | `INFO` | `DEBUG` adds every model call; `WARNING` shows only problems |
| `KG_LOG_FORMAT` | `text` | `json` writes one JSON object per line |
| `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`, `NEO4J_DATABASE` | `bolt://localhost:7687`, `neo4j`, `knowledge-graphs`, `neo4j` | Where Neo4j runs |
| `MEMGRAPH_URI` | `bolt://localhost:7688` | Where Memgraph runs |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Where Ollama runs |
| `OLLAMA_MODEL` | `qwen3:1.7b-q4_K_M` | The model `kg-doctor` checks for |
| `KG_LLM_CONFIG_PATH` | unset | Extra directories of provider, model and prompt YAML (see [llm-providers.md](llm-providers.md)) |
| `KG_HTTP_USER_AGENT` | a generic client name | User-Agent for Wikidata, DBpedia and OpenRefine lookups |
| `KG_REAL_OLLAMA_MODEL` | `qwen3:1.7b-q4_K_M` | The model the real test tier uses |
| `HF_HUB_CACHE` | the Hugging Face default | Where cached models are read from |

<!-- pager -->

---

← [🔭 How the repository fits together](overview.md) · ↑ [📖 Guide](README.md) · [🏗️ What happens in a construction run](construction.md) →

<!-- /pager -->
