<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · **[📖 Guide](README.md)**

<!-- /nav -->

# 🔭 How the repository fits together

Read this page first: what the repository is for, its three parts, and how a piece of data travels through it. Every other page goes deeper into one part.

- [What the repository does](#-what-the-repository-does)
- [The three parts](#-the-three-parts)
- [Part 1: research, catalog and atlas](#-part-1-research-catalog-and-atlas)
- [Part 2: the library that builds graphs](#️-part-2-the-library-that-builds-graphs)
- [Part 3: benchmarks and reports](#-part-3-benchmarks-and-reports)
- [The ideas that hold it together](#-the-ideas-that-hold-it-together)

## 🎯 What the repository does

A knowledge graph stores facts as things and the relationships between them: "INCIDENT-1042 affected Recommendation API", "Ada reports to Grace".

| | |
|---|---|
| **Input** | ordinary data: spreadsheets, databases, JSON, logs, emails, PDFs and plain text |
| **Output** | knowledge graphs in which every fact traces back to the exact place in the source it came from |
| **Questions** | asked of a finished graph in Cypher, SPARQL or plain words; every answer shows what it rests on ([questions.md](questions.md)) |
| **Rules and agents** | business words with one meaning, rules on who may read what, and tools and a memory for AI agents ([governance.md](governance.md), [agents.md](agents.md)) |
| **Built from** | a collection of about 50,000 research sources on how to do each step |
| **The promise** | each published method is implemented once, tested with the same contract as the methods it competes with, and measured on real data |
| **Runs on** | your own machine: local language models (Ollama, MLX), local machine-learning models (GLiNER, spaCy, BERT, sentence-transformers) and local graph databases (Neo4j in Docker, Ladybug inside Python) |
| **Faked** | nothing, outside the fast unit tests |

## 🧱 The three parts

![The three parts of the repository: research becomes a catalog and the atlas; the library turns data into graphs; benchmarks measure the library and write reports](images/big-picture.svg)

| Part | What it is | Where it lives | Start with |
|---|---|---|---|
| 1. Research, catalog and atlas | the research collection, sorted into a map of every job and method in knowledge-graph work, and a website that explains it | [`research/`](../research/), [`catalog/`](../catalog/), [`atlas/`](../atlas/) | `make research`, then `make atlas` |
| 2. The library | the code that turns data into graphs, one implementation per method, plus the layer that calls language models | [`src/knowledge_graphs/`](../src/knowledge_graphs/) | [getting-started.md](getting-started.md), then [construction.md](construction.md), [questions.md](questions.md), [governance.md](governance.md) and [agents.md](agents.md) |
| 3. Benchmarks and reports | the measurements that say which method, model and graph shape works best, run by one harness, with a report for every run | [`benchmarks/`](../benchmarks/), [`reports/benchmarks/`](../reports/benchmarks/README.md) | [benchmarks.md](benchmarks.md) |

How the parts feed each other:

- **Research → library:** the research says what is worth building, and in what order.
- **Library → benchmarks:** the library builds it, and the benchmarks measure whether it works.
- **Benchmarks → atlas:** each measured result goes back into the atlas, next to the findings drawn from the research.

## 📚 Part 1: research, catalog and atlas

- **The research:** [`research/`](../research/) holds five Word documents of links (papers, GitHub repositories, posts and articles, models and datasets, and patents), about 50,000 distinct sources in all.
- **The catalog:** `make research` reads them and writes the files below.
- **New research:** [research-intake.md](research-intake.md) explains how it is added and how it turns into work.

| File | What it holds | Written by |
|---|---|---|
| [`catalog/taxonomy.yaml`](../catalog/taxonomy.yaml) | the map: 9 layers (model, construct, curate, store, learn, retrieve and generate, apply, evaluate, govern), 52 capabilities (the jobs) and the techniques (the methods for each job) | hand |
| [`catalog/conclusions.yaml`](../catalog/conclusions.yaml) | the findings the research supports, each tied to figures recomputed from the catalog | hand |
| [`catalog/generated/`](../catalog/generated/) | every source classified onto the map, the figures behind the findings, the atlas's views as Markdown for GitHub ([Findings](../catalog/generated/findings.md), [Concepts & techniques](../catalog/generated/landscape.md) with a page per capability, [Sources](../catalog/generated/sources.md) and [Plan](../catalog/generated/plan.md)), and the [intake report](../catalog/generated/intake_report.md) for the latest research | `make research` |
| [`atlas/`](../atlas/) | the repository's one website (`make atlas`, then open http://127.0.0.1:8781/atlas/): the findings beside the measured results, the concepts and every implemented technique, a searchable list of sources, the plan, and this guide | `make research` (research data) and `make docs` (documentation) |

## 🏗️ Part 2: the library that builds graphs

The library is the Python package `knowledge_graphs` in [`src/knowledge_graphs/`](../src/knowledge_graphs/). It has three layers:

| Layer | What it is | Where | More |
|---|---|---|---|
| **Techniques** | one folder per capability (a job, such as entity extraction), with one interface (`port.py`) and one module per technique. Every technique registers itself with `@variant(...)`; the registry refuses a name already taken and a class registered twice, so a method cannot be added again under another name | [`capabilities/`](../src/knowledge_graphs/capabilities/) | [techniques.md](techniques.md) lists every one, generated from the registry |
| **The construction workflow** | what most people use: it runs your files through the techniques in a fixed order (load, remove personal data, map or extract, merge duplicates, validate, build the graphs, evaluate, and decide whether the graph can be published) | `capabilities/construction_pipeline/` | [construction.md](construction.md) follows one run, with its real log |
| **The support code** | the data types every technique passes around (`domain/`), logging and model loading (`runtime/`), the command-line tools (`cli/`) and the language-model layer (`llm/`), which calls any provider with YAML prompts that each ask for exactly one answer | `domain/`, `runtime/`, `cli/`, `llm/` | [llm-providers.md](llm-providers.md) |

![A construction run: load, redact, map or extract, resolve, validate, build graphs, evaluate, then the publication gate](images/construction-run.svg)

A run is one of two kinds; [construction.md](construction.md#-draft-or-publishing) compares them:

- **Draft:** always returns the graph and every measurement.
- **Publishing run:** returns the graph only if it passes every check.

## 📏 Part 3: benchmarks and reports

- **A benchmark** answers one question with a measurement on real data, such as "which method finds the most correct entities in news text?" or "does giving a language model a graph instead of the raw document save tokens without losing accuracy?".
- **A fresh start:** the earlier benchmarks, their code and their results were removed on 2026-12-16, so every conclusion is drawn again through one shared harness.
- **The plan:** [benchmarks.md](benchmarks.md) states each question, its data, its measurements and the rule that decides it.
- **The results:** `make bench` writes every run under [`reports/benchmarks/`](../reports/benchmarks/README.md), so anyone can rerun it and compare; the atlas shows each measured conclusion on its Findings page, beside the findings drawn from the research.
- **One home for claims:** nothing else in the documentation claims that one technique is better than another.

## 💡 The ideas that hold it together

| Idea | What it means in practice |
|---|---|
| One implementation per method | the registry refuses duplicates; to change a method you extend it, you do not copy it. [implementation-pattern.md](implementation-pattern.md#-rules) has every rule |
| Every fact has evidence | each entity and relationship records the exact source and character span it came from; a fact without evidence fails validation |
| The same input gives the same graph | ids are computed from content, so rebuilding gives identical ids, and the publishing workflow checks this |
| Real models, real data | notebooks, examples, benchmarks and the real test tier run the actual models; only the fast unit tests use small stand-ins |
| Failures say how to fix them | every step logs when it starts and finishes, with counts and time; a failure is logged once with a `fix:` line |

The words used across the docs (capability, variant, evidence, gate, suite and so on) are defined in [glossary.md](glossary.md), and [README.md](README.md) lists every page.

<!-- pager -->

---

↑ [📖 Guide](README.md) · [🚀 Getting started](getting-started.md) →

<!-- /pager -->
