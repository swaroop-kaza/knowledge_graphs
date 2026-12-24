<!-- nav -->

[🏠 Home](../../../README.md) · **[💡 Findings](../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../catalog/generated/landscape.md) · [📚 Sources](../../../catalog/generated/sources.md) · [🗺️ Plan](../../../catalog/generated/plan.md) · [📖 Guide](../../../docs/README.md)

<!-- /nav -->

# 🏁 Benchmark runs: q1_graph_answers

Written by `make bench BENCH=q1_graph_answers`, one row per run, by date. The spec is [benchmarks/q1_graph_answers/spec.yaml](../../../benchmarks/q1_graph_answers/spec.yaml), and [benchmarks.md](../../../docs/benchmarks.md) explains how a run becomes a conclusion.

| Run | Spec | Split | Items | Decision | Files |
|---|---|---|---|---|---|
| 2026-12-23_dev | v1 | dev | 40 | better than passages: gold_graph_neighbourhood; too close to call: model_alone, passages_and_words, text_graph_neighbourhood, text_graph_pagerank, text_graph_hybrid | [report](2026-12-23_dev/report.md) |
| 2026-12-24_dev | v2 | dev | 40 | better than passages: gold_graph_neighbourhood; too close to call: model_alone, passages_and_words, text_graph_neighbourhood, text_graph_pagerank, text_graph_hybrid | [report](2026-12-24_dev/report.md) · [changes](2026-12-24_dev/changes.md) |
| 2026-12-24_test | v1 | test | 600 | ❌ not valid, decides nothing: The graphics chip ran out of memory while the first technique was answering, and returned wrong search vectors without an error. Repeated with nothing else on the chip, the closest passages differ for 193 of the 600 questions, and hold 61% of the evidence instead of the 39% measured here. The control finds its passages by these vectors alone, so the lead of the others is probably too large. Version 2 repeats the test with 600 other questions. | [report](2026-12-24_test/report.md) |
| 2026-12-24_test_2 | v2 | test | 600 | better than passages: text_graph_pagerank, gold_graph_neighbourhood; worse than passages: model_alone; no real difference to passages (inside ±0.05): text_graph_neighbourhood, text_graph_hybrid; too close to call: passages_and_words<br>⚠️ gold_graph_neighbourhood holds the dataset's own facts, so it shows what a graph can do at best and is nothing anyone can use. Of the graphs built from the texts only text_graph_pagerank helps, and only a little: by 5.1 points, with a 95% interval from 1.1 to 9.0 and a p-value of 0.046 against a limit of 0.05. | [report](2026-12-24_test_2/report.md) · [conclusion](2026-12-24_test_2/conclusion.md) |

<!-- pager -->

---

↑ [🏁 Benchmark runs](../README.md)

<!-- /pager -->
