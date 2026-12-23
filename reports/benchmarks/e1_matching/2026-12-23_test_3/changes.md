<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# e1_matching: what changed since 2026-12-23_test_2

The same techniques on the same entities of the test split, before (`2026-12-23_test_2`, v2, commit `23bd13063785`) and after (`2026-12-23_test_3`, v3, commit `7735add15b1f`).

Each difference is after − before in B³ F1, paired by entity, with its 95% interval and its p-value after Holm's correction within the group (10,000 resamples).

🟢 better than before · 🔴 worse · ⚪ exactly the same · 🟡 too close to call

## abt_buy

| Technique | Before | After | Difference | 95% interval | p after Holm | Over merge rate, before → after |
|---|---|---|---|---|---|---|
| `records_left_alone` | 67.9 | 67.9 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 0.0 → 0.0 [0.0, 0.5] |
| `exact_key_entity_resolver` | 68.2 | 68.2 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 1.4 → 1.4 [0.8, 2.4] |
| `normalized_string_resolver` | 68.2 | 68.2 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 1.4 → 1.4 [0.8, 2.4] |
| `rapidfuzz_resolver` | 71.6 | 72.6 | 🟢 +1.0 | [+0.6, +1.4] | 0.0007 | 12.0 → 1.1 [0.6, 2.1] |
| `embedding_resolver` | 68.3 | 70.3 | 🟢 +1.9 | [+1.5, +2.4] | 0.0007 | 19.8 → 1.4 [0.8, 2.4] |
| `cross_encoder_resolver` | 77.6 | 78.1 | 🟢 +0.5 | [+0.1, +0.8] | 0.0148 | 9.4 → 1.8 [1.0, 2.9] |
| `probabilistic_resolver` | 67.9 | 71.4 | 🟢 +3.5 | [+2.7, +4.3] | 0.0007 | 0.0 → 1.1 [0.6, 2.1] |

## amazon_google

| Technique | Before | After | Difference | 95% interval | p after Holm | Over merge rate, before → after |
|---|---|---|---|---|---|---|
| `records_left_alone` | 79.3 | 79.3 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 0.0 → 0.0 [0.0, 0.4] |
| `exact_key_entity_resolver` | 79.8 | 79.8 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 6.8 → 6.8 [5.4, 8.5] |
| `normalized_string_resolver` | 79.8 | 79.8 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 7.0 → 7.0 [5.6, 8.8] |
| `rapidfuzz_resolver` | 85.0 | 86.6 | 🟢 +1.6 | [+0.9, +2.3] | 0.0007 | 23.1 → 9.4 [7.7, 11.4] |
| `embedding_resolver` | 83.6 | 86.2 | 🟢 +2.6 | [+1.7, +3.5] | 0.0007 | 24.8 → 5.6 [4.3, 7.2] |
| `cross_encoder_resolver` | 81.3 | 82.7 | 🟢 +1.4 | [+0.8, +1.9] | 0.0007 | 19.0 → 8.0 [6.5, 9.8] |
| `probabilistic_resolver` | 82.4 | 81.8 | 🟡 −0.6 | [−1.2, −0.1] | 0.0764 | 7.1 → 1.8 [1.1, 2.8] |

## dblp_acm

| Technique | Before | After | Difference | 95% interval | p after Holm | Over merge rate, before → after |
|---|---|---|---|---|---|---|
| `records_left_alone` | 68.8 | 68.8 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 0.0 → 0.0 [0.0, 0.4] |
| `exact_key_entity_resolver` | 96.7 | 96.7 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 2.9 → 2.9 [2.0, 4.1] |
| `normalized_string_resolver` | 97.1 | 97.1 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 3.1 → 3.1 [2.2, 4.4] |
| `rapidfuzz_resolver` | 98.5 | 99.5 | 🟢 +1.0 | [+0.7, +1.3] | 0.0007 | 5.0 → 0.0 [0.0, 0.4] |
| `embedding_resolver` | 96.6 | 97.6 | 🟢 +0.9 | [+0.7, +1.2] | 0.0007 | 5.3 → 0.0 [0.0, 0.4] |
| `cross_encoder_resolver` | 98.2 | 99.2 | 🟢 +1.0 | [+0.7, +1.3] | 0.0007 | 5.1 → 0.0 [0.0, 0.4] |
| `probabilistic_resolver` | 98.9 | 99.8 | 🟢 +0.9 | [+0.6, +1.2] | 0.0007 | 0.3 → 0.0 [0.0, 0.4] |

## dblp_scholar

| Technique | Before | After | Difference | 95% interval | p after Holm | Over merge rate, before → after |
|---|---|---|---|---|---|---|
| `records_left_alone` | 76.1 | 76.1 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 0.0 → 0.0 [0.0, 0.4] |
| `exact_key_entity_resolver` | 86.7 | 86.7 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 3.4 → 3.4 [2.4, 4.7] |
| `normalized_string_resolver` | 88.0 | 88.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 3.8 → 3.8 [2.8, 5.2] |
| `rapidfuzz_resolver` | 95.5 | 95.5 | 🟡 −0.1 | [−0.5, +0.3] | 1.0000 | 10.5 → 9.2 [7.6, 11.2] |
| `embedding_resolver` | 93.4 | 93.1 | 🟡 −0.3 | [−0.7, +0.1] | 1.0000 | 6.4 → 5.5 [4.2, 7.1] |
| `cross_encoder_resolver` | 91.5 | 91.3 | 🟡 −0.2 | [−0.6, +0.1] | 1.0000 | 9.2 → 8.3 [6.7, 10.2] |
| `probabilistic_resolver` | 90.7 | 97.0 | 🟢 +6.2 | [+4.8, +7.7] | 0.0007 | 1.2 → 2.4 [1.6, 3.5] |

<!-- pager -->

---

↑ [🏁 Benchmark runs: e1_matching](../README.md)

<!-- /pager -->
