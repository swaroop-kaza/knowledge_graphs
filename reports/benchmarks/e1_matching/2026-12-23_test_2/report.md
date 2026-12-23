<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# e1_matching v2: test run of 2026-12-23

Which resolver finds the records of two sources that are the same product or paper, without joining different ones, with its default settings?

Metric: B³ F1, higher is better, with 95% intervals (10,000 resamples of one entity). Margin ±2.0 points; α = 0.05 after Holm, within each group.

Only a technique whose whole interval of over merge rate is below 1.0 points can be named; ✗ marks the others.

## abt_buy

800 entities from abt_buy v1, test split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `records_left_alone` (control) | 67.9 | [67.5, 68.3] | 100.0 | 51.4 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 0.5] | 0 | 0.0109 |
| `exact_key_entity_resolver` | 68.2 | [67.7, 68.8] | 99.6 | 51.9 | 2.0 | 42.1 | 1.0 | 1.4 | [0.8, 2.4] ✗ | 0 | 0.0228 |
| `normalized_string_resolver` | 68.2 | [67.7, 68.8] | 99.6 | 51.9 | 2.0 | 42.1 | 1.0 | 1.4 | [0.8, 2.4] ✗ | 0 | 0.0279 |
| `rapidfuzz_resolver` | 71.6 | [70.6, 72.6] | 95.1 | 57.4 | 18.9 | 39.7 | 12.4 | 12.0 | [9.9, 14.4] ✗ | 0 | 0.281 |
| `embedding_resolver` | 68.3 | [67.5, 69.2] | 91.3 | 54.6 | 10.0 | 19.3 | 6.8 | 19.8 | [17.1, 22.7] ✗ | 0 | 1.49 |
| `cross_encoder_resolver` | 77.6 | [76.5, 78.8] | 96.4 | 65.0 | 39.5 | 68.7 | 27.7 | 9.4 | [7.5, 11.6] ✗ | 0 | 19 |
| `probabilistic_resolver` | 67.9 | [67.5, 68.3] | 100.0 | 51.4 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 0.5] | 0 | 0.245 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 |
|---:|---|---:|---|---|---|---|---|---|---|
| 1 | `cross_encoder_resolver` ✗ | 77.6 | – | 🟢 +6.1 | 🟢 +9.3 | 🟢 +9.4 | 🟢 +9.4 | 🟢 +9.7 | 🟢 +9.7 |
| 2 | `rapidfuzz_resolver` ✗ | 71.6 | 🔴 −6.1 | – | 🟢 +3.3 | 🟢 +3.4 | 🟢 +3.4 | 🟢 +3.7 | 🟢 +3.7 |
| 3 | `embedding_resolver` ✗ | 68.3 | 🔴 −9.3 | 🔴 −3.3 | – | ⚪ +0.1 | ⚪ +0.1 | ⚪ +0.4 | ⚪ +0.4 |
| 4 | `exact_key_entity_resolver` ✗ | 68.2 | 🔴 −9.4 | 🔴 −3.4 | ⚪ −0.1 | – | ⚪ 0.0 | ⚪ +0.3 | ⚪ +0.3 |
| 5 | `normalized_string_resolver` ✗ | 68.2 | 🔴 −9.4 | 🔴 −3.4 | ⚪ −0.1 | ⚪ 0.0 | – | ⚪ +0.3 | ⚪ +0.3 |
| 6 | `records_left_alone` | 67.9 | 🔴 −9.7 | 🔴 −3.7 | ⚪ −0.4 | ⚪ −0.3 | ⚪ −0.3 | – | ⚪ 0.0 |
| 7 | `probabilistic_resolver` | 67.9 | 🔴 −9.7 | 🔴 −3.7 | ⚪ −0.4 | ⚪ −0.3 | ⚪ −0.3 | ⚪ 0.0 | – |

<details><summary>The tests behind it: 21 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `cross_encoder_resolver` | `rapidfuzz_resolver` | 6.1 | [4.9, 7.2] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `embedding_resolver` | 9.3 | [8.0, 10.6] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `exact_key_entity_resolver` | 9.4 | [8.3, 10.5] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `normalized_string_resolver` | 9.4 | [8.3, 10.5] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `records_left_alone` | 9.7 | [8.6, 10.9] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `probabilistic_resolver` | 9.7 | [8.6, 10.9] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `embedding_resolver` | 3.3 | [2.2, 4.4] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 3.4 | [2.5, 4.3] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 3.4 | [2.5, 4.3] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `records_left_alone` | 3.7 | [2.8, 4.6] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `probabilistic_resolver` | 3.7 | [2.8, 4.6] | 0.0021 | 🟢 better |
| `embedding_resolver` | `exact_key_entity_resolver` | 0.1 | [−0.7, 0.9] | 1.0000 | ⚪ no real difference |
| `embedding_resolver` | `normalized_string_resolver` | 0.1 | [−0.7, 0.9] | 1.0000 | ⚪ no real difference |
| `embedding_resolver` | `records_left_alone` | 0.4 | [−0.3, 1.3] | 1.0000 | ⚪ no real difference |
| `embedding_resolver` | `probabilistic_resolver` | 0.4 | [−0.3, 1.3] | 1.0000 | ⚪ no real difference |
| `exact_key_entity_resolver` | `normalized_string_resolver` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `exact_key_entity_resolver` | `records_left_alone` | 0.3 | [0.1, 0.7] | 0.3530 | ⚪ no real difference |
| `exact_key_entity_resolver` | `probabilistic_resolver` | 0.3 | [0.1, 0.7] | 0.3530 | ⚪ no real difference |
| `normalized_string_resolver` | `records_left_alone` | 0.3 | [0.1, 0.7] | 0.3530 | ⚪ no real difference |
| `normalized_string_resolver` | `probabilistic_resolver` | 0.3 | [0.1, 0.7] | 0.3530 | ⚪ no real difference |
| `records_left_alone` | `probabilistic_resolver` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |

</details>

**Decision (equivalent).** records_left_alone, probabilistic_resolver are equivalent within ±0.02; the simplest, records_left_alone, is named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver could not be named, because over_merge_rate is not surely below 0.01.

## amazon_google

1,000 entities from amazon_google v1, test split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `records_left_alone` (control) | 79.3 | [78.0, 80.6] | 100.0 | 65.7 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 0.4] | 0 | 0.0104 |
| `exact_key_entity_resolver` | 79.8 | [78.7, 81.0] | 97.6 | 67.5 | 12.2 | 50.0 | 6.9 | 6.8 | [5.4, 8.5] ✗ | 0 | 0.0221 |
| `normalized_string_resolver` | 79.8 | [78.7, 81.0] | 97.6 | 67.6 | 12.4 | 50.0 | 7.1 | 7.0 | [5.6, 8.8] ✗ | 0 | 0.0263 |
| `rapidfuzz_resolver` | 85.0 | [83.9, 86.1] | 89.8 | 80.7 | 45.9 | 48.5 | 43.5 | 23.1 | [20.6, 25.8] ✗ | 0 | 0.197 |
| `embedding_resolver` | 83.6 | [82.5, 84.8] | 87.6 | 80.0 | 42.8 | 42.8 | 42.9 | 24.8 | [22.2, 27.6] ✗ | 0 | 0.731 |
| `cross_encoder_resolver` | 81.3 | [80.2, 82.5] | 91.7 | 73.1 | 29.7 | 41.7 | 23.1 | 19.0 | [16.7, 21.5] ✗ | 0 | 15.9 |
| `probabilistic_resolver` | 82.4 | [81.3, 83.6] | 96.5 | 72.0 | 28.9 | 52.3 | 20.0 | 7.1 | [5.7, 8.9] ✗ | 0 | 0.277 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 |
|---:|---|---:|---|---|---|---|---|---|---|
| 1 | `rapidfuzz_resolver` ✗ | 85.0 | – | 🟢 +1.4 | 🟢 +2.6 | 🟢 +3.7 | 🟢 +5.2 | 🟢 +5.2 | 🟢 +5.7 |
| 2 | `embedding_resolver` ✗ | 83.6 | 🔴 −1.4 | – | 🟡 +1.2 | 🟢 +2.3 | 🟢 +3.8 | 🟢 +3.8 | 🟢 +4.4 |
| 3 | `probabilistic_resolver` ✗ | 82.4 | 🔴 −2.6 | 🟡 −1.2 | – | 🟡 +1.1 | 🟢 +2.6 | 🟢 +2.6 | 🟢 +3.2 |
| 4 | `cross_encoder_resolver` ✗ | 81.3 | 🔴 −3.7 | 🔴 −2.3 | 🟡 −1.1 | – | 🟢 +1.5 | 🟢 +1.5 | 🟢 +2.1 |
| 5 | `normalized_string_resolver` ✗ | 79.8 | 🔴 −5.2 | 🔴 −3.8 | 🔴 −2.6 | 🔴 −1.5 | – | ⚪ 0.0 | ⚪ +0.6 |
| 6 | `exact_key_entity_resolver` ✗ | 79.8 | 🔴 −5.2 | 🔴 −3.8 | 🔴 −2.6 | 🔴 −1.5 | ⚪ 0.0 | – | ⚪ +0.6 |
| 7 | `records_left_alone` | 79.3 | 🔴 −5.7 | 🔴 −4.4 | 🔴 −3.2 | 🔴 −2.1 | ⚪ −0.6 | ⚪ −0.6 | – |

<details><summary>The tests behind it: 21 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `rapidfuzz_resolver` | `embedding_resolver` | 1.4 | [0.3, 2.4] | 0.0450 | 🟢 better |
| `rapidfuzz_resolver` | `probabilistic_resolver` | 2.6 | [1.5, 3.7] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 3.7 | [2.6, 4.7] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 5.2 | [4.1, 6.3] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 5.2 | [4.1, 6.3] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `records_left_alone` | 5.7 | [4.5, 7.0] | 0.0021 | 🟢 better |
| `embedding_resolver` | `probabilistic_resolver` | 1.2 | [−0.0, 2.4] | 0.1885 | 🟡 too close to call |
| `embedding_resolver` | `cross_encoder_resolver` | 2.3 | [1.2, 3.4] | 0.0021 | 🟢 better |
| `embedding_resolver` | `normalized_string_resolver` | 3.8 | [2.6, 5.0] | 0.0021 | 🟢 better |
| `embedding_resolver` | `exact_key_entity_resolver` | 3.8 | [2.6, 5.0] | 0.0021 | 🟢 better |
| `embedding_resolver` | `records_left_alone` | 4.4 | [3.1, 5.7] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `cross_encoder_resolver` | 1.1 | [0.0, 2.2] | 0.1885 | 🟡 too close to call |
| `probabilistic_resolver` | `normalized_string_resolver` | 2.6 | [1.8, 3.4] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `exact_key_entity_resolver` | 2.6 | [1.8, 3.4] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `records_left_alone` | 3.2 | [2.4, 4.0] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `normalized_string_resolver` | 1.5 | [0.7, 2.3] | 0.0048 | 🟢 better |
| `cross_encoder_resolver` | `exact_key_entity_resolver` | 1.5 | [0.7, 2.3] | 0.0049 | 🟢 better |
| `cross_encoder_resolver` | `records_left_alone` | 2.1 | [1.1, 3.1] | 0.0021 | 🟢 better |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 0.0 | [−0.0, 0.1] | 1.0000 | ⚪ no real difference |
| `normalized_string_resolver` | `records_left_alone` | 0.6 | [0.0, 1.1] | 0.1885 | ⚪ no real difference |
| `exact_key_entity_resolver` | `records_left_alone` | 0.6 | [0.0, 1.1] | 0.1885 | ⚪ no real difference |

</details>

**Decision (only one).** records_left_alone is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver could not be named, because over_merge_rate is not surely below 0.01.

## dblp_acm

1,000 entities from dblp_acm v1, test split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `records_left_alone` (control) | 68.8 | [68.4, 69.3] | 100.0 | 52.5 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 0.4] | 0 | 0.0134 |
| `exact_key_entity_resolver` | 96.7 | [96.1, 97.2] | 98.6 | 94.8 | 89.7 | 90.3 | 89.1 | 2.9 | [2.0, 4.1] ✗ | 0 | 0.0513 |
| `normalized_string_resolver` | 97.1 | [96.6, 97.6] | 98.5 | 95.7 | 90.5 | 90.1 | 91.0 | 3.1 | [2.2, 4.4] ✗ | 0 | 0.064 |
| `rapidfuzz_resolver` | 98.5 | [98.1, 98.9] | 97.5 | 99.6 | 91.4 | 84.9 | 99.1 | 5.0 | [3.8, 6.5] ✗ | 0 | 0.402 |
| `embedding_resolver` | 96.6 | [96.1, 97.2] | 97.8 | 95.5 | 90.4 | 90.2 | 90.6 | 5.3 | [4.1, 6.9] ✗ | 0 | 1.01 |
| `cross_encoder_resolver` | 98.2 | [97.8, 98.6] | 97.6 | 98.8 | 91.9 | 86.8 | 97.6 | 5.1 | [3.9, 6.6] ✗ | 0 | 17.2 |
| `probabilistic_resolver` | 98.9 | [98.5, 99.2] | 99.9 | 97.9 | 97.6 | 99.7 | 95.6 | 0.3 | [0.1, 0.9] | 0 | 0.44 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 |
|---:|---|---:|---|---|---|---|---|---|---|
| 1 | `probabilistic_resolver` | 98.9 | – | ⚪ +0.4 | 🟢 +0.7 | 🟢 +1.8 | 🟢 +2.2 | 🟢 +2.3 | 🟢 +30.0 |
| 2 | `rapidfuzz_resolver` ✗ | 98.5 | ⚪ −0.4 | – | ⚪ +0.3 | 🟢 +1.4 | 🟢 +1.8 | 🟢 +1.9 | 🟢 +29.7 |
| 3 | `cross_encoder_resolver` ✗ | 98.2 | 🔴 −0.7 | ⚪ −0.3 | – | 🟢 +1.1 | 🟢 +1.5 | 🟢 +1.6 | 🟢 +29.3 |
| 4 | `normalized_string_resolver` ✗ | 97.1 | 🔴 −1.8 | 🔴 −1.4 | 🔴 −1.1 | – | 🟢 +0.4 | ⚪ +0.5 | 🟢 +28.3 |
| 5 | `exact_key_entity_resolver` ✗ | 96.7 | 🔴 −2.2 | 🔴 −1.8 | 🔴 −1.5 | 🔴 −0.4 | – | ⚪ +0.1 | 🟢 +27.8 |
| 6 | `embedding_resolver` ✗ | 96.6 | 🔴 −2.3 | 🔴 −1.9 | 🔴 −1.6 | ⚪ −0.5 | ⚪ −0.1 | – | 🟢 +27.8 |
| 7 | `records_left_alone` | 68.8 | 🔴 −30.0 | 🔴 −29.7 | 🔴 −29.3 | 🔴 −28.3 | 🔴 −27.8 | 🔴 −27.8 | – |

<details><summary>The tests behind it: 21 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `probabilistic_resolver` | `rapidfuzz_resolver` | 0.4 | [−0.1, 0.8] | 0.3868 | ⚪ no real difference |
| `probabilistic_resolver` | `cross_encoder_resolver` | 0.7 | [0.2, 1.2] | 0.0185 | 🟢 better, but inside the margin |
| `probabilistic_resolver` | `normalized_string_resolver` | 1.8 | [1.3, 2.2] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `exact_key_entity_resolver` | 2.2 | [1.7, 2.7] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `embedding_resolver` | 2.3 | [1.6, 2.9] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `records_left_alone` | 30.0 | [29.5, 30.6] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 0.3 | [−0.1, 0.7] | 0.3868 | ⚪ no real difference |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 1.4 | [0.9, 1.9] | 0.0021 | 🟢 better, but inside the margin |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 1.8 | [1.3, 2.4] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `embedding_resolver` | 1.9 | [1.3, 2.4] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `records_left_alone` | 29.7 | [29.0, 30.3] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `normalized_string_resolver` | 1.1 | [0.6, 1.5] | 0.0021 | 🟢 better, but inside the margin |
| `cross_encoder_resolver` | `exact_key_entity_resolver` | 1.5 | [1.0, 2.0] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `embedding_resolver` | 1.6 | [1.1, 2.1] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `records_left_alone` | 29.3 | [28.7, 30.0] | 0.0021 | 🟢 better |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 0.4 | [0.2, 0.7] | 0.0021 | 🟢 better, but inside the margin |
| `normalized_string_resolver` | `embedding_resolver` | 0.5 | [−0.1, 1.1] | 0.3868 | ⚪ no real difference |
| `normalized_string_resolver` | `records_left_alone` | 28.3 | [27.6, 29.0] | 0.0021 | 🟢 better |
| `exact_key_entity_resolver` | `embedding_resolver` | 0.1 | [−0.6, 0.7] | 0.8622 | ⚪ no real difference |
| `exact_key_entity_resolver` | `records_left_alone` | 27.8 | [27.1, 28.6] | 0.0021 | 🟢 better |
| `embedding_resolver` | `records_left_alone` | 27.8 | [27.0, 28.5] | 0.0021 | 🟢 better |

</details>

**Decision (best).** probabilistic_resolver is ahead of every other technique within the limit after Holm correction; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver could not be named, because over_merge_rate is not surely below 0.01.

## dblp_scholar

1,000 entities from dblp_scholar v1, test split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `records_left_alone` (control) | 76.1 | [73.7, 78.5] | 100.0 | 61.5 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 0.4] | 0 | 0.0395 |
| `exact_key_entity_resolver` | 86.7 | [84.6, 88.7] | 98.6 | 77.3 | 42.3 | 90.3 | 27.6 | 3.4 | [2.4, 4.7] ✗ | 0 | 0.0244 |
| `normalized_string_resolver` | 88.0 | [85.9, 89.9] | 98.5 | 79.5 | 47.3 | 91.2 | 31.9 | 3.8 | [2.8, 5.2] ✗ | 0 | 0.0285 |
| `rapidfuzz_resolver` | 95.5 | [94.5, 96.4] | 95.7 | 95.4 | 84.7 | 89.5 | 80.4 | 10.5 | [8.7, 12.6] ✗ | 0 | 0.271 |
| `embedding_resolver` | 93.4 | [92.2, 94.5] | 97.5 | 89.6 | 77.0 | 92.9 | 65.7 | 6.4 | [5.0, 8.1] ✗ | 0 | 0.724 |
| `cross_encoder_resolver` | 91.5 | [90.0, 92.9] | 96.2 | 87.2 | 66.7 | 87.2 | 54.0 | 9.2 | [7.6, 11.2] ✗ | 0 | 15.6 |
| `probabilistic_resolver` | 90.7 | [89.1, 92.4] | 99.6 | 83.3 | 62.4 | 98.3 | 45.7 | 1.2 | [0.7, 2.1] ✗ | 0 | 0.372 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 |
|---:|---|---:|---|---|---|---|---|---|---|
| 1 | `rapidfuzz_resolver` ✗ | 95.5 | – | 🟢 +2.1 | 🟢 +4.0 | 🟢 +4.8 | 🟢 +7.6 | 🟢 +8.8 | 🟢 +19.4 |
| 2 | `embedding_resolver` ✗ | 93.4 | 🔴 −2.1 | – | 🟢 +1.9 | 🟢 +2.7 | 🟢 +5.4 | 🟢 +6.7 | 🟢 +17.3 |
| 3 | `cross_encoder_resolver` ✗ | 91.5 | 🔴 −4.0 | 🔴 −1.9 | – | ⚪ +0.8 | 🟢 +3.5 | 🟢 +4.8 | 🟢 +15.4 |
| 4 | `probabilistic_resolver` ✗ | 90.7 | 🔴 −4.8 | 🔴 −2.7 | ⚪ −0.8 | – | 🟢 +2.8 | 🟢 +4.0 | 🟢 +14.6 |
| 5 | `normalized_string_resolver` ✗ | 88.0 | 🔴 −7.6 | 🔴 −5.4 | 🔴 −3.5 | 🔴 −2.8 | – | 🟢 +1.3 | 🟢 +11.8 |
| 6 | `exact_key_entity_resolver` ✗ | 86.7 | 🔴 −8.8 | 🔴 −6.7 | 🔴 −4.8 | 🔴 −4.0 | 🔴 −1.3 | – | 🟢 +10.6 |
| 7 | `records_left_alone` | 76.1 | 🔴 −19.4 | 🔴 −17.3 | 🔴 −15.4 | 🔴 −14.6 | 🔴 −11.8 | 🔴 −10.6 | – |

<details><summary>The tests behind it: 21 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `rapidfuzz_resolver` | `embedding_resolver` | 2.1 | [1.0, 3.4] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 4.0 | [2.9, 5.2] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `probabilistic_resolver` | 4.8 | [3.4, 6.1] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 7.6 | [5.9, 9.2] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 8.8 | [7.1, 10.6] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `records_left_alone` | 19.4 | [17.1, 21.6] | 0.0021 | 🟢 better |
| `embedding_resolver` | `cross_encoder_resolver` | 1.9 | [0.9, 3.0] | 0.0021 | 🟢 better |
| `embedding_resolver` | `probabilistic_resolver` | 2.7 | [1.4, 3.9] | 0.0021 | 🟢 better |
| `embedding_resolver` | `normalized_string_resolver` | 5.4 | [4.0, 6.9] | 0.0021 | 🟢 better |
| `embedding_resolver` | `exact_key_entity_resolver` | 6.7 | [5.2, 8.3] | 0.0021 | 🟢 better |
| `embedding_resolver` | `records_left_alone` | 17.3 | [15.3, 19.2] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `probabilistic_resolver` | 0.8 | [−0.3, 1.8] | 0.1480 | ⚪ no real difference |
| `cross_encoder_resolver` | `normalized_string_resolver` | 3.5 | [2.5, 4.6] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `exact_key_entity_resolver` | 4.8 | [3.6, 6.0] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `records_left_alone` | 15.4 | [13.7, 17.0] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `normalized_string_resolver` | 2.8 | [1.8, 3.8] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `exact_key_entity_resolver` | 4.0 | [3.0, 5.1] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `records_left_alone` | 14.6 | [13.2, 16.1] | 0.0021 | 🟢 better |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 1.3 | [0.8, 1.8] | 0.0021 | 🟢 better, but inside the margin |
| `normalized_string_resolver` | `records_left_alone` | 11.8 | [10.6, 13.1] | 0.0021 | 🟢 better |
| `exact_key_entity_resolver` | `records_left_alone` | 10.6 | [9.4, 11.7] | 0.0021 | 🟢 better |

</details>

**Decision (only one).** records_left_alone is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver could not be named, because over_merge_rate is not surely below 0.01.

## How it was run

Rule: For each dataset, only resolvers whose over-merge rate (the share of true entities with a record that was joined to another entity's) has an upper 95% bound below 1% can be named. Of those, the one with the highest B³ F1 is named if its paired difference to every other is significant after Holm correction. If every one it does not beat is equivalent to it (the whole 95% interval of the difference inside ±2 points), the simplest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size".

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `records_left_alone` | `records_left_alone` | none | 0.0 |
| `exact_key_entity_resolver` | `exact_key_entity_resolver` | none | 0.002 |
| `normalized_string_resolver` | `normalized_string_resolver` | none | 0.002 |
| `rapidfuzz_resolver` | `rapidfuzz_resolver` | none | 0.002 |
| `embedding_resolver` | `embedding_resolver` | `sentence-transformers/all-MiniLM-L6-v2@c9745ed1d9` | 2.682 |
| `cross_encoder_resolver` | `cross_encoder_resolver` | `cross-encoder/stsb-roberta-base@d576534b67` | 0.002 |
| `probabilistic_resolver` | `probabilistic_resolver` | none | 0.002 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `23bd13063785`; 77.504 s in all, peak memory 1352.7 MB. `run.json` has the full record.

## Limits

- A sample of each dataset is resolved, not the whole. With fewer records there are fewer look-alikes, so every over-merge rate here is lower than it would be on all of them.
- The true matches are the labelled candidate pairs of the DeepMatcher copies. Two records of one thing that nobody paired count as different.
- Joined entities are not independent, because one wrong merge involves at least two of them. The intervals treat each entity as independent, so they are somewhat too narrow.
- The thresholds, the rule about numbers and the grouping were chosen on the development split of these same four datasets. On another kind of record a resolver may do worse.
- alias_table_resolver is left out, because these datasets come with no aliases. The linkers to Wikidata and DBpedia are another question.
- With the 250 entities of the development split no resolver can meet the 1% limit, even one that never joins two entities (its upper bound is 1.5%). The test split is large enough.

<!-- pager -->

---

↑ [🏁 Benchmark runs: e1_matching](../README.md)

<!-- /pager -->
