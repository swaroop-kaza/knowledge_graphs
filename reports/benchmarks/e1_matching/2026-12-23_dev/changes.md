<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# e1_matching: what changed since 2026-12-22_dev

The same techniques on the same entities of the dev split, before (`2026-12-22_dev`, v1, commit `f2f5874c0324`) and after (`2026-12-23_dev`, v2, commit `f4f747f92c83` with uncommitted changes).

Each difference is after − before in B³ F1, paired by entity, with its 95% interval and its p-value after Holm's correction within the group (10,000 resamples).

🟢 better than before · 🔴 worse · ⚪ exactly the same · 🟡 too close to call

## abt_buy

| Technique | Before | After | Difference | 95% interval | p after Holm | Over merge rate, before → after |
|---|---|---|---|---|---|---|
| `exact_key_entity_resolver` | 68.1 | 68.1 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 0.0 → 0.0 [0.0, 1.5] |
| `normalized_string_resolver` | 68.1 | 68.1 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 0.0 → 0.0 [0.0, 1.5] |
| `rapidfuzz_resolver` | 73.3 | 73.9 | 🟡 +0.7 | [−0.2, +1.6] | 0.3510 | 14.8 → 3.2 [1.6, 6.2] |
| `embedding_resolver` | 67.3 | 69.6 | 🟢 +2.3 | [+1.2, +3.4] | 0.0005 | 36.4 → 6.8 [4.3, 10.6] |
| `cross_encoder_resolver` | 67.8 | 78.5 | 🟢 +10.8 | [+8.8, +12.8] | 0.0005 | 0.0 → 0.8 [0.2, 2.9] |

Not in the earlier run: `records_left_alone`, `probabilistic_resolver`.

## amazon_google

| Technique | Before | After | Difference | 95% interval | p after Holm | Over merge rate, before → after |
|---|---|---|---|---|---|---|
| `exact_key_entity_resolver` | 80.6 | 80.6 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 0.0 → 0.0 [0.0, 1.5] |
| `normalized_string_resolver` | 80.9 | 80.9 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 0.0 → 0.0 [0.0, 1.5] |
| `rapidfuzz_resolver` | 88.1 | 88.1 | 🟡 0.0 | [−0.7, +0.5] | 1.0000 | 5.2 → 4.0 [2.2, 7.2] |
| `embedding_resolver` | 87.3 | 88.2 | 🟡 +1.0 | [−0.1, +2.1] | 0.2668 | 11.2 → 5.2 [3.1, 8.7] |
| `cross_encoder_resolver` | 79.5 | 82.9 | 🟢 +3.4 | [+1.9, +4.9] | 0.0005 | 0.0 → 4.0 [2.2, 7.2] |

Not in the earlier run: `records_left_alone`, `probabilistic_resolver`.

## dblp_acm

| Technique | Before | After | Difference | 95% interval | p after Holm | Over merge rate, before → after |
|---|---|---|---|---|---|---|
| `exact_key_entity_resolver` | 96.7 | 96.7 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 2.8 → 2.8 [1.4, 5.7] |
| `normalized_string_resolver` | 97.8 | 97.8 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 2.8 → 2.8 [1.4, 5.7] |
| `rapidfuzz_resolver` | 99.2 | 99.2 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 3.6 → 3.6 [1.9, 6.7] |
| `embedding_resolver` | 96.7 | 96.7 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 3.6 → 3.6 [1.9, 6.7] |
| `cross_encoder_resolver` | 69.5 | 98.6 | 🟢 +29.1 | [+27.7, +30.4] | 0.0005 | 0.0 → 3.2 [1.6, 6.2] |

Not in the earlier run: `records_left_alone`, `probabilistic_resolver`.

## dblp_scholar

| Technique | Before | After | Difference | 95% interval | p after Holm | Over merge rate, before → after |
|---|---|---|---|---|---|---|
| `exact_key_entity_resolver` | 84.2 | 84.2 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 1.6 → 1.6 [0.6, 4.0] |
| `normalized_string_resolver` | 85.3 | 85.3 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 | 1.6 → 1.6 [0.6, 4.0] |
| `rapidfuzz_resolver` | 96.9 | 96.6 | 🟡 −0.3 | [−1.0, 0.0] | 1.0000 | 5.6 → 5.6 [3.4, 9.2] |
| `embedding_resolver` | 94.7 | 93.6 | 🟡 −1.1 | [−2.2, −0.2] | 0.5123 | 1.6 → 1.6 [0.6, 4.0] |
| `cross_encoder_resolver` | 74.9 | 91.5 | 🟢 +16.6 | [+13.0, +20.0] | 0.0005 | 0.0 → 3.6 [1.9, 6.7] |

Not in the earlier run: `records_left_alone`, `probabilistic_resolver`.

<!-- pager -->

---

↑ [🏁 Benchmark runs: e1_matching](../README.md)

<!-- /pager -->
