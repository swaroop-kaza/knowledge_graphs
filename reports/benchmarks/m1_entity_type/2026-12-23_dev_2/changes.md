<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# m1_entity_type: what changed since 2026-12-23_dev

The same techniques on the same questions of the dev split, before (`2026-12-23_dev`, v2, commit `f4f747f92c83`) and after (`2026-12-23_dev_2`, v3, commit `f332085a9ae5` with uncommitted changes).

Each difference is after − before in Accuracy, paired by question, with its 95% interval and its p-value after Holm's correction within the group (10,000 resamples).

🟢 better than before · 🔴 worse · ⚪ exactly the same · 🟡 too close to call

## type_listed

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `qwen3_1.7b` | 61.0 | 61.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `qwen3_1.7b_mlx` | 47.0 | 47.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `qwen3_1.7b_transformers` | 57.0 | 57.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `llama3.2_3b` | 74.0 | 74.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `llama3.2_3b_mlx` | 72.0 | 72.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `qwen3_4b_mlx` | 70.0 | 70.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `qwen3_8b` | 67.0 | 67.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `llama3.1_8b` | 72.0 | 72.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |

## type_not_listed

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `qwen3_1.7b` | 81.0 | 81.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `qwen3_1.7b_mlx` | 96.0 | 96.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `qwen3_1.7b_transformers` | 84.0 | 84.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `llama3.2_3b` | 43.0 | 44.0 | 🟡 +1.0 | [0.0, +3.0] | 1.0000 |
| `llama3.2_3b_mlx` | 45.0 | 45.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `qwen3_4b_mlx` | 38.0 | 68.0 | 🟢 +30.0 | [+21.0, +39.0] | 0.0008 |
| `qwen3_8b` | 82.0 | 82.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `llama3.1_8b` | 34.0 | 49.0 | 🟢 +15.0 | [+9.0, +22.0] | 0.0014 |

<!-- pager -->

---

↑ [🏁 Benchmark runs: m1_entity_type](../README.md)

<!-- /pager -->
