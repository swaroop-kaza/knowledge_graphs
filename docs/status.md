<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · **[📖 Guide](README.md)**

<!-- /nav -->

# 🚦 Status: what works and what has been measured

A dated snapshot of where the repository stands: what runs, what has been measured, and what is known to be wrong or missing.

Last brought up to date on 2026-12-22, on an Apple M4 Pro with 48 GB of memory.

- [At a glance](#-at-a-glance)
- [Benchmarks](#-benchmarks)
- [Publishing the sample graphs](#-publishing-the-sample-graphs)
- [Known problems and limits](#️-known-problems-and-limits)

## 👀 At a glance

| Area | State |
|---|---|
| Techniques | 114 implementations in 32 of the 52 capabilities; [techniques.md](techniques.md) has the live list |
| Fast tests (`make test`) | 1,636 pass, in under a minute; two of them need the Wikidata copy and are skipped without it |
| Real tests (`make test-real`) | 34 pass, in about 30 seconds, with Ollama, the Hugging Face cache and Neo4j |
| Notebooks | 13, stored without outputs; together they use all 114 implementations (`make notebook-check`) |
| Benchmarks | one has run: `c2_entities`, the entity layer of C2 (see below) |

## 📏 Benchmarks

| | |
|---|---|
| A fresh start | the earlier benchmarks, their code and every result they produced were removed on 2026-12-16; each conclusion is drawn again from scratch through one shared harness (`make bench`) |
| Where measured conclusions live | one place, [`reports/benchmarks/`](../reports/benchmarks/README.md): one folder per run with its report, conclusion and limits; the atlas shows them on its Findings page |
| Anywhere else | nothing else in the documentation claims that one technique, model or graph shape is better than another |
| The plan | [benchmarks.md](benchmarks.md) for the measurements, [improvement-plan.md](improvement-plan.md) for what will be improved and built |

## 📤 Publishing the sample graphs

- **Not benchmarks:** these are checks of the library on its own sample files.
- **Five checks:** the publishing workflow only returns a graph that passes all of them ([construction.md](construction.md#-the-publication-gate)).

| Input | Result |
|---|---|
| [`examples/data_to_kg/sample.csv`](../examples/data_to_kg/sample.csv) | passes all five checks, with every intended use run against the graph read back from Neo4j |
| [`examples/data_to_kg/sample.txt`](../examples/data_to_kg/sample.txt) | passes four of five. It fails `held_out_claim`: with `qwen3:1.7b`, one of the nine claims the model states in the held-out case `claims-qualifiers-001` is not in the correct answers (an unsupported rate of 0.111 against a limit of 0.02) |

## ⚠️ Known problems and limits

| Problem | Effect | What would fix it |
|---|---|---|
| DBLP answers automated downloads with a "not a bot" check page | `download_experiment_datasets.py` records DBLP as failed and skips it | a manual download, or another source of publication metadata |
| Small local models are weak at open-ended steps | the text sample fails the held-out check; label proposal and entity discovery are poor with `qwen3:1.7b` | a larger model under `llm:` in the config |
| Question answering is only checked on one small database | the numbers in [questions.md](questions.md#-how-well-it-works) say nothing about other graphs, and a small model gives valid queries that answer another question | Q1 and Q2 of the benchmark plan |
| The checks of business terms, claims and memory were written by the author of the code | their numbers in [governance.md](governance.md#-how-well-it-works), [questions.md](questions.md#-how-well-it-works) and [agents.md](agents.md#-how-well-the-memory-works) show that the parts work together, not how well they do on other data | Q2, T1 and G1 of the benchmark plan |
| Few benchmarks | only the entity layer of C2 is measured, so most choices between techniques have no evidence yet | run the rest of [benchmarks.md](benchmarks.md#-build-and-run-order) through `make bench` |
| spaCy's detector maps NORP to Organization | nationalities and political groups ("American", "Democrats") become organisation mentions | map NORP to its own type, then measure the change with a new version of `c2_entities` |

<!-- pager -->

---

← [🩺 Logging and troubleshooting](troubleshooting.md) · ↑ [📖 Guide](README.md) · [🤝 Contributing](../CONTRIBUTING.md) →

<!-- /pager -->
