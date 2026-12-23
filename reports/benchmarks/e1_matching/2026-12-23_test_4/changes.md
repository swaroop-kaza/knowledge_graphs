<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# e1_matching: what changed since 2026-12-23_test_3

The same techniques on the same entities of the test split, before (`2026-12-23_test_3`, v3, commit `7735add15b1f`) and after (`2026-12-23_test_4`, v4, commit `4fa8f7c6bb39`).

Each difference is after − before in B³ F1, paired by entity, with its 95% interval and its p-value after Holm's correction within the group (10,000 resamples).

🟢 better than before · 🔴 worse · ⚪ exactly the same · 🟡 too close to call

## abt_buy

| Technique | Before | After | Difference | 95% interval | p after Holm | Over merge rate, before → after |
|---|---|---|---|---|---|---|
| `records_left_alone` | 67.9 | 67.9 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 0.0 → 0.0 [0.0, 0.5] |
| `exact_key_entity_resolver` | 68.2 | 68.2 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 1.4 → 1.4 [0.8, 2.4] |
| `normalized_string_resolver` | 68.2 | 68.2 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 1.4 → 1.4 [0.8, 2.4] |
| `rapidfuzz_resolver` | 72.6 | 72.6 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 1.1 → 1.1 [0.6, 2.1] |
| `embedding_resolver` | 70.3 | 70.3 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 1.4 → 1.4 [0.8, 2.4] |
| `cross_encoder_resolver` | 78.1 | 78.1 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 1.8 → 1.8 [1.0, 2.9] |
| `probabilistic_resolver` | 71.4 | 71.4 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 1.1 → 1.1 [0.6, 2.1] |

Not in the earlier run: `probabilistic_from_half`, `probabilistic_100_answers`.

## amazon_google

| Technique | Before | After | Difference | 95% interval | p after Holm | Over merge rate, before → after |
|---|---|---|---|---|---|---|
| `records_left_alone` | 79.3 | 79.3 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 0.0 → 0.0 [0.0, 0.4] |
| `exact_key_entity_resolver` | 79.8 | 79.8 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 6.8 → 6.8 [5.4, 8.5] |
| `normalized_string_resolver` | 79.8 | 79.8 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 7.0 → 7.0 [5.6, 8.8] |
| `rapidfuzz_resolver` | 86.6 | 86.6 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 9.4 → 9.4 [7.7, 11.4] |
| `embedding_resolver` | 86.2 | 86.2 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 5.6 → 5.6 [4.3, 7.2] |
| `cross_encoder_resolver` | 82.7 | 82.7 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 8.0 → 8.0 [6.5, 9.8] |
| `probabilistic_resolver` | 81.8 | 81.8 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 1.8 → 1.8 [1.1, 2.8] |

Not in the earlier run: `probabilistic_from_half`, `probabilistic_100_answers`.

## dblp_acm

| Technique | Before | After | Difference | 95% interval | p after Holm | Over merge rate, before → after |
|---|---|---|---|---|---|---|
| `records_left_alone` | 68.8 | 68.8 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 0.0 → 0.0 [0.0, 0.4] |
| `exact_key_entity_resolver` | 96.7 | 96.7 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 2.9 → 2.9 [2.0, 4.1] |
| `normalized_string_resolver` | 97.1 | 97.1 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 3.1 → 3.1 [2.2, 4.4] |
| `rapidfuzz_resolver` | 99.5 | 99.5 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 0.0 → 0.0 [0.0, 0.4] |
| `embedding_resolver` | 97.6 | 97.6 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 0.0 → 0.0 [0.0, 0.4] |
| `cross_encoder_resolver` | 99.2 | 99.2 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 0.0 → 0.0 [0.0, 0.4] |
| `probabilistic_resolver` | 99.8 | 99.8 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 0.0 → 0.0 [0.0, 0.4] |

Not in the earlier run: `probabilistic_from_half`, `probabilistic_100_answers`.

## dblp_scholar

| Technique | Before | After | Difference | 95% interval | p after Holm | Over merge rate, before → after |
|---|---|---|---|---|---|---|
| `records_left_alone` | 76.1 | 76.1 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 0.0 → 0.0 [0.0, 0.4] |
| `exact_key_entity_resolver` | 86.7 | 86.7 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 3.4 → 3.4 [2.4, 4.7] |
| `normalized_string_resolver` | 88.0 | 88.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 3.8 → 3.8 [2.8, 5.2] |
| `rapidfuzz_resolver` | 95.5 | 95.5 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 9.2 → 9.2 [7.6, 11.2] |
| `embedding_resolver` | 93.1 | 93.1 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 5.5 → 5.5 [4.2, 7.1] |
| `cross_encoder_resolver` | 91.3 | 91.3 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 8.3 → 8.3 [6.7, 10.2] |
| `probabilistic_resolver` | 97.0 | 97.0 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 2.4 → 2.4 [1.6, 3.5] |

Not in the earlier run: `probabilistic_from_half`, `probabilistic_100_answers`.

<!-- pager -->

---

↑ [🏁 Benchmark runs: e1_matching](../README.md)

<!-- /pager -->
