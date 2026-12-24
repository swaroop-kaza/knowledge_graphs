<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · **[📖 Guide](README.md)**

<!-- /nav -->

# 🚦 Status: what works and what has been measured

A dated snapshot of where the repository stands: what runs, what has been measured, and what is known to be wrong or missing.

Last brought up to date on 2026-12-23, on an Apple M4 Pro with 48 GB of memory.

- [At a glance](#-at-a-glance)
- [Benchmarks](#-benchmarks)
- [Publishing the sample graphs](#-publishing-the-sample-graphs)
- [Known problems and limits](#️-known-problems-and-limits)

## 👀 At a glance

| Area | State |
|---|---|
| Techniques | [progress.md](progress.md) counts what is built and what is measured; [techniques.md](techniques.md) lists every implementation |
| Fast tests (`make test`) | 1,803 pass, in under a minute; two of them need the Wikidata copy and are skipped without it |
| Real tests (`make test-real`) | 34 pass, in about 30 seconds, with Ollama, the Hugging Face cache and Neo4j |
| Notebooks | 13, stored without outputs; together they use all 115 implementations (`make notebook-check`) |
| Benchmarks | [progress.md](progress.md#-the-questions) shows which of the ten questions have an answer, and from which run |

## 📏 Benchmarks

| | |
|---|---|
| A fresh start | the earlier benchmarks, their code and every result they produced were removed on 2026-12-16; each conclusion is drawn again from scratch through one shared harness (`make bench`) |
| Where measured conclusions live | one place, [`reports/benchmarks/`](../reports/benchmarks/README.md): one folder per run with its report, conclusion and limits; the atlas shows them on its Findings page |
| Anywhere else | nothing else in the documentation claims that one technique, model or graph shape is better than another |
| What they led to | version 1 of C1, E1, M1 and S1 found [eleven faults](improvement-plan.md#what-the-baselines-found), and preparing Q1 found [three more](improvement-plan.md#does-a-graph-help-to-answer-2026-12-23). All are fixed, and [version 2](improvement-plan.md#the-test-runs-of-version-2-2026-12-23) says which fixes hold on new data |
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
| Question answering is only checked on one small database | the numbers in [questions.md](questions.md#-how-well-it-works) say nothing about other graphs, and a small model gives valid queries that answer another question | Q2 of the benchmark plan |
| The checks of business terms, claims and memory were written by the author of the code | their numbers in [governance.md](governance.md#-how-well-it-works), [questions.md](questions.md#-how-well-it-works) and [agents.md](agents.md#-how-well-the-memory-works) show that the parts work together, not how well they do on other data | Q2, T1 and G1 of the benchmark plan |
| Graphs built from texts add little to answers yet | on questions that need several texts, the best search through such a graph is 5 points better than plain passages, and a graph of the right facts is 30 points better | [a better graph from the same texts](improvement-plan.md#what-comes-next) |
| Most questions are still open | six of the ten benchmarks have a first conclusion, each about one part of its question | the rest of [benchmarks.md](benchmarks.md#-build-and-run-order) |
| Local models are often wrong about types | on the test data the default model, `qwen3:1.7b` in Ollama, is right 61.3% of the time when a type fits and 80.8% when none does | a larger model helps a little (`qwen3:8b`: 68.0% and 81.5%); [the M1 results](../reports/benchmarks/m1_entity_type/README.md) compare eight |
| Resolvers join look-alikes | on the test data, `rapidfuzz_resolver`, `embedding_resolver` and `cross_encoder_resolver` join 1% to 2% of the products of Abt-Buy to another one, 6% to 9% of those of Amazon-Google, and 6% to 9% of the papers of DBLP-Scholar. `probabilistic_resolver` joins 1% to 2% of them. On DBLP-ACM none joins any. The limit is 1% | `probabilistic_resolver` now lists [the pairs it left open](improvement-plan.md#the-pairs-left-open-2026-12-23) and follows the answers, which added 3 to 5 points of B³ F1 on products and [no wrong join](improvement-plan.md#the-test-run-of-e1-version-4-2026-12-23). [What the source of a record says](improvement-plan.md#what-the-source-of-a-record-says-2026-12-23) already cut the wrong joins of the first three to less than half where each source lists a thing once |
| A full graphics chip on a Mac can spoil what a model returns, without an error | search models are checked, and what the chip got wrong is [done again on the CPU](improvement-plan.md#the-library-notices-a-full-graphics-chip-2026-12-24). The models that find entities and relations, and language models run by Transformers, are not checked outside the benchmarks | a check for those models too. Until then [troubleshooting](troubleshooting.md#️-failures-and-their-fixes) shows the line that the system prints and what to do |
| spaCy's detector maps NORP to Organization | nationalities and political groups ("American", "Democrats") become organisation mentions | map NORP to its own type, then measure the change with a new version of `c2_entities` |

<!-- pager -->

---

← [🩺 Logging and troubleshooting](troubleshooting.md) · ↑ [📖 Guide](README.md) · [🤝 Contributing](../CONTRIBUTING.md) →

<!-- /pager -->
