<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# m1_entity_type: what changed since 2026-12-22_dev

The same techniques on the same questions of the dev split, before (`2026-12-22_dev`, v1, commit `f2f5874c0324`) and after (`2026-12-23_dev`, v2, commit `f4f747f92c83` with uncommitted changes).

Each difference is after − before in Accuracy, paired by question, with its 95% interval and its p-value after Holm's correction within the group (10,000 resamples).

🟢 better than before · 🔴 worse · ⚪ exactly the same · 🟡 too close to call

## type_listed

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `qwen3_1.7b` | 73.0 | 61.0 | 🔴 −12.0 | [−19.0, −5.0] | 0.0060 |
| `qwen3_1.7b_mlx` | 71.0 | 47.0 | 🔴 −24.0 | [−33.0, −16.0] | 0.0008 |
| `qwen3_1.7b_transformers` | 69.0 | 57.0 | 🔴 −12.0 | [−19.0, −6.0] | 0.0014 |
| `llama3.2_3b` | 74.0 | 74.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `llama3.2_3b_mlx` | 72.0 | 72.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `qwen3_4b_mlx` | 70.0 | 70.0 | 🟡 0.0 | [−5.0, +5.0] | 1.0000 |
| `qwen3_8b` | 73.0 | 67.0 | 🟡 −6.0 | [−11.0, −2.0] | 0.1515 |
| `llama3.1_8b` | 72.0 | 72.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |

## type_not_listed

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `qwen3_1.7b` | 5.0 | 81.0 | 🟢 +76.0 | [+67.0, +84.0] | 0.0008 |
| `qwen3_1.7b_mlx` | 28.0 | 96.0 | 🟢 +68.0 | [+59.0, +77.0] | 0.0008 |
| `qwen3_1.7b_transformers` | 26.0 | 84.0 | 🟢 +58.0 | [+48.0, +68.0] | 0.0008 |
| `llama3.2_3b` | 43.0 | 43.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `llama3.2_3b_mlx` | 43.0 | 45.0 | 🟡 +2.0 | [0.0, +5.0] | 1.0000 |
| `qwen3_4b_mlx` | 51.0 | 38.0 | 🟡 −13.0 | [−23.0, −4.0] | 0.0544 |
| `qwen3_8b` | 70.0 | 82.0 | 🟢 +12.0 | [+4.0, +20.0] | 0.0355 |
| `llama3.1_8b` | 34.0 | 34.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |

<!-- pager -->

---

↑ [🏁 Benchmark runs: m1_entity_type](../README.md)

<!-- /pager -->
