<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# m1_entity_type: what changed since 2026-12-23_test

The same techniques on the same questions of the test split, before (`2026-12-23_test`, v1, commit `f4f747f92c83`) and after (`2026-12-23_test_2`, v2, commit `23bd13063785`).

Each difference is after − before in Accuracy, paired by question, with its 95% interval and its p-value after Holm's correction within the group (10,000 resamples).

🟢 better than before · 🔴 worse · ⚪ exactly the same · 🟡 too close to call

## type_listed

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `qwen3_1.7b` | 77.5 | 68.2 | 🔴 −9.3 | [−12.7, −5.8] | 0.0008 |
| `qwen3_1.7b_mlx` | 76.5 | 50.2 | 🔴 −26.3 | [−30.8, −22.0] | 0.0008 |
| `qwen3_1.7b_transformers` | 73.5 | 61.3 | 🔴 −12.2 | [−16.0, −8.8] | 0.0008 |
| `llama3.2_3b` | 78.8 | 78.8 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `llama3.2_3b_mlx` | 76.5 | 76.5 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `qwen3_4b_mlx` | 80.0 | 77.5 | 🟡 −2.5 | [−5.2, +0.2] | 0.4404 |
| `qwen3_8b` | 77.5 | 72.5 | 🔴 −5.0 | [−7.8, −2.5] | 0.0015 |
| `llama3.1_8b` | 78.8 | 78.8 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |

## type_not_listed

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `qwen3_1.7b` | 7.0 | 81.2 | 🟢 +74.2 | [+69.8, +78.5] | 0.0008 |
| `qwen3_1.7b_mlx` | 30.8 | 93.2 | 🟢 +62.5 | [+57.8, +67.2] | 0.0008 |
| `qwen3_1.7b_transformers` | 30.8 | 86.0 | 🟢 +55.2 | [+50.3, +60.2] | 0.0008 |
| `llama3.2_3b` | 36.8 | 36.8 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `llama3.2_3b_mlx` | 45.0 | 45.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `qwen3_4b_mlx` | 51.0 | 29.0 | 🔴 −22.0 | [−27.5, −16.5] | 0.0008 |
| `qwen3_8b` | 74.0 | 83.5 | 🟢 +9.5 | [+5.5, +13.5] | 0.0008 |
| `llama3.1_8b` | 33.5 | 33.5 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |

<!-- pager -->

---

↑ [🏁 Benchmark runs: m1_entity_type](../README.md)

<!-- /pager -->
