<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# e1_matching: what changed since 2026-12-23_test

The same techniques on the same entities of the test split, before (`2026-12-23_test`, v1, commit `f4f747f92c83`) and after (`2026-12-23_test_2`, v2, commit `23bd13063785`).

Each difference is after − before in B³ F1, paired by entity, with its 95% interval and its p-value after Holm's correction within the group (10,000 resamples).

🟢 better than before · 🔴 worse · ⚪ exactly the same · 🟡 too close to call

## abt_buy

| Technique | Before | After | Difference | 95% interval | p after Holm | Over merge rate, before → after |
|---|---|---|---|---|---|---|
| `exact_key_entity_resolver` | 68.2 | 68.2 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 1.4 → 1.4 [0.8, 2.4] |
| `normalized_string_resolver` | 68.2 | 68.2 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 1.4 → 1.4 [0.8, 2.4] |
| `rapidfuzz_resolver` | 67.8 | 71.6 | 🟢 +3.8 | [+3.2, +4.4] | 0.0005 | 38.0 → 12.0 [9.9, 14.4] |
| `embedding_resolver` | 61.1 | 68.3 | 🟢 +7.2 | [+6.2, +8.3] | 0.0005 | 57.9 → 19.8 [17.1, 22.7] |
| `cross_encoder_resolver` | 67.9 | 77.6 | 🟢 +9.7 | [+8.6, +10.9] | 0.0005 | 0.0 → 9.4 [7.5, 11.6] |

Not in the earlier run: `records_left_alone`, `probabilistic_resolver`.

## amazon_google

| Technique | Before | After | Difference | 95% interval | p after Holm | Over merge rate, before → after |
|---|---|---|---|---|---|---|
| `exact_key_entity_resolver` | 79.8 | 79.8 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 6.8 → 6.8 [5.4, 8.5] |
| `normalized_string_resolver` | 79.8 | 79.8 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 7.0 → 7.0 [5.6, 8.8] |
| `rapidfuzz_resolver` | 78.4 | 85.0 | 🟢 +6.6 | [+5.5, +7.8] | 0.0005 | 36.6 → 23.1 [20.6, 25.8] |
| `embedding_resolver` | 80.4 | 83.6 | 🟢 +3.2 | [+2.5, +3.9] | 0.0005 | 35.1 → 24.8 [22.2, 27.6] |
| `cross_encoder_resolver` | 79.3 | 81.3 | 🟢 +2.1 | [+1.1, +3.1] | 0.0005 | 0.0 → 19.0 [16.7, 21.5] |

Not in the earlier run: `records_left_alone`, `probabilistic_resolver`.

## dblp_acm

| Technique | Before | After | Difference | 95% interval | p after Holm | Over merge rate, before → after |
|---|---|---|---|---|---|---|
| `exact_key_entity_resolver` | 96.7 | 96.7 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 2.9 → 2.9 [2.0, 4.1] |
| `normalized_string_resolver` | 97.1 | 97.1 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 3.1 → 3.1 [2.2, 4.4] |
| `rapidfuzz_resolver` | 98.4 | 98.5 | 🟢 +0.1 | [0.0, +0.3] | 0.0027 | 5.4 → 5.0 [3.8, 6.5] |
| `embedding_resolver` | 96.1 | 96.6 | 🟢 +0.5 | [+0.3, +0.8] | 0.0005 | 7.4 → 5.3 [4.1, 6.9] |
| `cross_encoder_resolver` | 68.9 | 98.2 | 🟢 +29.3 | [+28.6, +29.9] | 0.0005 | 0.0 → 5.1 [3.9, 6.6] |

Not in the earlier run: `records_left_alone`, `probabilistic_resolver`.

## dblp_scholar

| Technique | Before | After | Difference | 95% interval | p after Holm | Over merge rate, before → after |
|---|---|---|---|---|---|---|
| `exact_key_entity_resolver` | 86.7 | 86.7 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 3.4 → 3.4 [2.4, 4.7] |
| `normalized_string_resolver` | 88.0 | 88.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 3.8 → 3.8 [2.8, 5.2] |
| `rapidfuzz_resolver` | 95.7 | 95.5 | 🟡 −0.2 | [−0.8, +0.4] | 1.0000 | 12.0 → 10.5 [8.7, 12.6] |
| `embedding_resolver` | 94.6 | 93.4 | 🔴 −1.2 | [−1.8, −0.5] | 0.0008 | 7.2 → 6.4 [5.0, 8.1] |
| `cross_encoder_resolver` | 76.2 | 91.5 | 🟢 +15.4 | [+13.7, +17.0] | 0.0005 | 0.0 → 9.2 [7.6, 11.2] |

Not in the earlier run: `records_left_alone`, `probabilistic_resolver`.

<!-- pager -->

---

↑ [🏁 Benchmark runs: e1_matching](../README.md)

<!-- /pager -->
