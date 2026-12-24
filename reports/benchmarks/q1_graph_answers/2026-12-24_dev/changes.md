<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# q1_graph_answers: what changed since 2026-12-23_dev

The same techniques on the same questions of the dev split, before (`2026-12-23_dev`, v1, commit `c916c5ce6290`) and after (`2026-12-24_dev`, v2, commit `33796b060dd1` with uncommitted changes).

Each difference is after − before in Answer F1, paired by question, with its 95% interval and its p-value after Holm's correction within the group (10,000 resamples).

🟢 better than before · 🔴 worse · ⚪ exactly the same · 🟡 too close to call

## several_steps

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `passages` | 35.4 | 35.4 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `model_alone` | 15.6 | 15.6 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `passages_and_words` | 28.5 | 28.5 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `text_graph_neighbourhood` | 37.9 | 37.9 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `text_graph_pagerank` | 42.6 | 42.6 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `text_graph_hybrid` | 34.7 | 34.7 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `gold_graph_neighbourhood` | 74.8 | 74.8 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |

<!-- pager -->

---

↑ [🏁 Benchmark runs: q1_graph_answers](../README.md)

<!-- /pager -->
