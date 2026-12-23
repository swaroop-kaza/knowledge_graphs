<!-- nav -->

**[🏠 Home](README.md)** · [💡 Findings](catalog/generated/findings.md) · [🧩 Concepts & techniques](catalog/generated/landscape.md) · [📚 Sources](catalog/generated/sources.md) · [🗺️ Plan](catalog/generated/plan.md) · [📖 Guide](docs/README.md)

<!-- /nav -->

# 🕸️ Knowledge graphs: research, implementations and benchmarks

[![Tests](https://github.com/swaroop-kaza/knowledge_graphs/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/swaroop-kaza/knowledge_graphs/actions/workflows/ci.yml) [![Security](https://github.com/swaroop-kaza/knowledge_graphs/actions/workflows/security.yml/badge.svg?branch=main)](https://github.com/swaroop-kaza/knowledge_graphs/actions/workflows/security.yml) [![CodeQL](https://github.com/swaroop-kaza/knowledge_graphs/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/swaroop-kaza/knowledge_graphs/actions/workflows/codeql.yml) [![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/swaroop-kaza/knowledge_graphs/badge)](https://scorecard.dev/viewer/?uri=github.com/swaroop-kaza/knowledge_graphs) [![Licence: Apache 2.0](https://img.shields.io/badge/licence-Apache%202.0-blue.svg)](LICENSE) [![Python 3.11 and 3.12](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue.svg)](pyproject.toml)

This repository turns ordinary data (spreadsheets, databases, JSON, logs, emails, PDFs and plain text) into knowledge graphs, where every fact can be traced to the exact place in the source it came from. It is built from a large collection of research on knowledge graphs: each method found there is implemented in one place, tested with the same contract as the methods it competes with, and measured on real data. Everything runs on your own machine, with local models and local graph databases.

![The three parts of the repository: research becomes a catalog and the atlas; the library turns data into graphs; benchmarks measure the library and write reports](docs/images/big-picture.svg)

## 🧭 Find your way

The repository has five parts, the same five as its website, the atlas (`make atlas`, then open http://127.0.0.1:8781/atlas/). The bar at the top of every page moves between them, as the atlas's header does, and the bottom of a page links to the next one.

| Part | What it shows | Start with |
|---|---|---|
| [💡 Findings](catalog/generated/findings.md) | what about 50,000 research sources say about knowledge graphs, with the live figures and charts, and what has been measured on this machine | [the benchmark results](reports/benchmarks/README.md) |
| [🧩 Concepts & techniques](catalog/generated/landscape.md) | the core ideas, the nine layers and 52 capabilities with a page each, and every implemented technique | [the glossary](docs/glossary.md), [the techniques](docs/techniques.md) |
| [📚 Sources](catalog/generated/sources.md) | the most-cited, most-starred and most-discussed sources, and how to search all of them | |
| [🗺️ Plan](catalog/generated/plan.md) | how a method becomes code, how new research turns into work, the build order, the benchmarks, and how far all of it is | [the progress](docs/progress.md) |
| [📖 Guide](docs/README.md) | how to install, build a graph, ask it questions, find a command or a file, and fix an error | [the overview](docs/overview.md), then [getting started](docs/getting-started.md) |

👋 New here? Read [the overview](docs/overview.md) first. 🚦 [The status page](docs/status.md) says what works today, and 🚀 [the progress page](docs/progress.md) what is built, measured and next.

## 🚀 Quick start

```bash
make venv && make install    # Python 3.12, the package and its tools
make doctor                  # checks Python, models and services; each problem comes with its fix
make quickstart              # builds graphs from the sample CSV and text, and prints a summary
```

[docs/getting-started.md](docs/getting-started.md) has the full setup (the language model, Neo4j and the text models) and a first graph from your own file; [docs/commands.md](docs/commands.md) has every command.

## 🤝 Contributing and security

| | Page | Read it to |
|---|---|---|
| 🤝 | [CONTRIBUTING.md](CONTRIBUTING.md) | set up, run the checks a change must pass, and open a pull request |
| 🔒 | [SECURITY.md](SECURITY.md) | report a vulnerability privately, and see the security checks the repository runs on itself |
| 🫶 | [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | know how everyone taking part is expected to behave |
| ⚖️ | [LICENSE](LICENSE) | reuse the code: it is licensed under the Apache License 2.0 |
