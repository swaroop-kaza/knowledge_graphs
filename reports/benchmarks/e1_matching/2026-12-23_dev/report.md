<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# e1_matching v2: dev run of 2026-12-23

Which resolver finds the records of two sources that are the same product or paper, without joining different ones, with its default settings?

Metric: B³ F1, higher is better, with 95% intervals (10,000 resamples of one entity). Margin ±2.0 points; α = 0.05 after Holm, within each group.

Only a technique whose whole interval of over merge rate is below 1.0 points can be named; ✗ marks the others.

## abt_buy

250 entities from abt_buy v1, dev split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `records_left_alone` (control) | 67.8 | [66.9, 68.6] | 100.0 | 51.2 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.0045 |
| `exact_key_entity_resolver` | 68.1 | [67.2, 69.1] | 100.0 | 51.6 | 1.6 | 100.0 | 0.8 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.0073 |
| `normalized_string_resolver` | 68.1 | [67.2, 69.1] | 100.0 | 51.6 | 1.6 | 100.0 | 0.8 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.0089 |
| `rapidfuzz_resolver` | 73.9 | [72.0, 75.9] | 99.2 | 58.9 | 27.3 | 90.7 | 16.0 | 3.2 | [1.6, 6.2] ✗ | 0 | 0.0444 |
| `embedding_resolver` | 69.6 | [68.3, 71.0] | 97.6 | 54.1 | 11.0 | 51.7 | 6.2 | 6.8 | [4.3, 10.6] ✗ | 0 | 0.524 |
| `cross_encoder_resolver` | 78.5 | [76.5, 80.6] | 99.8 | 64.8 | 43.1 | 98.5 | 27.6 | 0.8 | [0.2, 2.9] ✗ | 0 | 5.79 |
| `probabilistic_resolver` | 68.6 | [67.6, 69.8] | 100.0 | 52.3 | 4.0 | 100.0 | 2.1 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.0664 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 |
|---:|---|---:|---|---|---|---|---|---|---|
| 1 | `cross_encoder_resolver` ✗ | 78.5 | – | 🟢 +4.6 | 🟢 +8.9 | 🟢 +9.9 | 🟢 +10.4 | 🟢 +10.4 | 🟢 +10.8 |
| 2 | `rapidfuzz_resolver` ✗ | 73.9 | 🔴 −4.6 | – | 🟢 +4.3 | 🟢 +5.3 | 🟢 +5.8 | 🟢 +5.8 | 🟢 +6.2 |
| 3 | `embedding_resolver` ✗ | 69.6 | 🔴 −8.9 | 🔴 −4.3 | – | 🟡 +1.0 | 🟡 +1.5 | 🟡 +1.5 | 🟢 +1.9 |
| 4 | `probabilistic_resolver` ✗ | 68.6 | 🔴 −9.9 | 🔴 −5.3 | 🟡 −1.0 | – | ⚪ +0.5 | ⚪ +0.5 | ⚪ +0.9 |
| 5 | `exact_key_entity_resolver` ✗ | 68.1 | 🔴 −10.4 | 🔴 −5.8 | 🟡 −1.5 | ⚪ −0.5 | – | ⚪ 0.0 | ⚪ +0.4 |
| 6 | `normalized_string_resolver` ✗ | 68.1 | 🔴 −10.4 | 🔴 −5.8 | 🟡 −1.5 | ⚪ −0.5 | ⚪ 0.0 | – | ⚪ +0.4 |
| 7 | `records_left_alone` ✗ | 67.8 | 🔴 −10.8 | 🔴 −6.2 | 🔴 −1.9 | ⚪ −0.9 | ⚪ −0.4 | ⚪ −0.4 | – |

<details><summary>The tests behind it: 21 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `cross_encoder_resolver` | `rapidfuzz_resolver` | 4.6 | [2.5, 6.7] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `embedding_resolver` | 8.9 | [6.7, 11.1] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `probabilistic_resolver` | 9.9 | [7.9, 11.9] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `exact_key_entity_resolver` | 10.4 | [8.4, 12.5] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `normalized_string_resolver` | 10.4 | [8.4, 12.5] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `records_left_alone` | 10.8 | [8.8, 12.8] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `embedding_resolver` | 4.3 | [2.3, 6.3] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `probabilistic_resolver` | 5.3 | [3.6, 7.1] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 5.8 | [4.1, 7.6] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 5.8 | [4.1, 7.6] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `records_left_alone` | 6.2 | [4.4, 8.0] | 0.0021 | 🟢 better |
| `embedding_resolver` | `probabilistic_resolver` | 1.0 | [−0.4, 2.3] | 0.9713 | 🟡 too close to call |
| `embedding_resolver` | `exact_key_entity_resolver` | 1.5 | [0.3, 2.7] | 0.1368 | 🟡 too close to call |
| `embedding_resolver` | `normalized_string_resolver` | 1.5 | [0.3, 2.7] | 0.1368 | 🟡 too close to call |
| `embedding_resolver` | `records_left_alone` | 1.9 | [0.7, 3.1] | 0.0210 | 🟢 better |
| `probabilistic_resolver` | `exact_key_entity_resolver` | 0.5 | [−0.0, 1.2] | 1.0000 | ⚪ no real difference |
| `probabilistic_resolver` | `normalized_string_resolver` | 0.5 | [−0.0, 1.2] | 1.0000 | ⚪ no real difference |
| `probabilistic_resolver` | `records_left_alone` | 0.9 | [0.2, 1.8] | 0.4284 | ⚪ no real difference |
| `exact_key_entity_resolver` | `normalized_string_resolver` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `exact_key_entity_resolver` | `records_left_alone` | 0.4 | [−0.0, 0.9] | 1.0000 | ⚪ no real difference |
| `normalized_string_resolver` | `records_left_alone` | 0.4 | [−0.0, 0.9] | 1.0000 | ⚪ no real difference |

</details>

**Decision (none within limit).** no technique may be named; records_left_alone, exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver could not be named, because over_merge_rate is not surely below 0.01.

## amazon_google

250 entities from amazon_google v1, dev split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `records_left_alone` (control) | 79.5 | [76.8, 82.2] | 100.0 | 66.0 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.003 |
| `exact_key_entity_resolver` | 80.6 | [78.2, 83.2] | 100.0 | 67.5 | 11.8 | 100.0 | 6.3 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.0055 |
| `normalized_string_resolver` | 80.9 | [78.5, 83.5] | 100.0 | 68.0 | 14.0 | 100.0 | 7.5 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.0067 |
| `rapidfuzz_resolver` | 88.1 | [85.6, 90.4] | 98.0 | 80.0 | 55.1 | 84.4 | 40.9 | 4.0 | [2.2, 7.2] ✗ | 0 | 0.0213 |
| `embedding_resolver` | 88.2 | [85.9, 90.5] | 97.7 | 80.5 | 57.1 | 86.1 | 42.8 | 5.2 | [3.1, 8.7] ✗ | 0 | 0.198 |
| `cross_encoder_resolver` | 82.9 | [80.2, 85.5] | 98.2 | 71.7 | 27.7 | 75.0 | 17.0 | 4.0 | [2.2, 7.2] ✗ | 0 | 3.67 |
| `probabilistic_resolver` | 84.2 | [81.9, 86.6] | 98.7 | 73.4 | 38.7 | 77.4 | 25.8 | 2.4 | [1.1, 5.1] ✗ | 0 | 0.059 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 |
|---:|---|---:|---|---|---|---|---|---|---|
| 1 | `embedding_resolver` ✗ | 88.2 | – | 🟡 +0.2 | 🟢 +4.0 | 🟢 +5.4 | 🟢 +7.3 | 🟢 +7.6 | 🟢 +8.8 |
| 2 | `rapidfuzz_resolver` ✗ | 88.1 | 🟡 −0.2 | – | 🟢 +3.8 | 🟢 +5.2 | 🟢 +7.1 | 🟢 +7.4 | 🟢 +8.6 |
| 3 | `probabilistic_resolver` ✗ | 84.2 | 🔴 −4.0 | 🔴 −3.8 | – | 🟡 +1.4 | 🟢 +3.3 | 🟢 +3.6 | 🟢 +4.7 |
| 4 | `cross_encoder_resolver` ✗ | 82.9 | 🔴 −5.4 | 🔴 −5.2 | 🟡 −1.4 | – | 🟢 +1.9 | 🟢 +2.3 | 🟢 +3.4 |
| 5 | `normalized_string_resolver` ✗ | 80.9 | 🔴 −7.3 | 🔴 −7.1 | 🔴 −3.3 | 🔴 −1.9 | – | ⚪ +0.3 | 🟢 +1.4 |
| 6 | `exact_key_entity_resolver` ✗ | 80.6 | 🔴 −7.6 | 🔴 −7.4 | 🔴 −3.6 | 🔴 −2.3 | ⚪ −0.3 | – | 🟢 +1.1 |
| 7 | `records_left_alone` ✗ | 79.5 | 🔴 −8.8 | 🔴 −8.6 | 🔴 −4.7 | 🔴 −3.4 | 🔴 −1.4 | 🔴 −1.1 | – |

<details><summary>The tests behind it: 21 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `embedding_resolver` | `rapidfuzz_resolver` | 0.2 | [−1.8, 2.2] | 0.9889 | 🟡 too close to call |
| `embedding_resolver` | `probabilistic_resolver` | 4.0 | [1.6, 6.3] | 0.0080 | 🟢 better |
| `embedding_resolver` | `cross_encoder_resolver` | 5.4 | [3.0, 7.7] | 0.0021 | 🟢 better |
| `embedding_resolver` | `normalized_string_resolver` | 7.3 | [5.2, 9.5] | 0.0021 | 🟢 better |
| `embedding_resolver` | `exact_key_entity_resolver` | 7.6 | [5.5, 9.7] | 0.0021 | 🟢 better |
| `embedding_resolver` | `records_left_alone` | 8.8 | [6.4, 11.1] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `probabilistic_resolver` | 3.8 | [1.6, 6.0] | 0.0054 | 🟢 better |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 5.2 | [3.2, 7.1] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 7.1 | [5.1, 9.1] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 7.4 | [5.4, 9.4] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `records_left_alone` | 8.6 | [6.4, 10.7] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `cross_encoder_resolver` | 1.4 | [−0.6, 3.6] | 0.7028 | 🟡 too close to call |
| `probabilistic_resolver` | `normalized_string_resolver` | 3.3 | [1.5, 5.3] | 0.0040 | 🟢 better |
| `probabilistic_resolver` | `exact_key_entity_resolver` | 3.6 | [1.8, 5.5] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `records_left_alone` | 4.7 | [2.9, 6.8] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `normalized_string_resolver` | 1.9 | [0.6, 3.3] | 0.0240 | 🟢 better |
| `cross_encoder_resolver` | `exact_key_entity_resolver` | 2.3 | [0.9, 3.7] | 0.0108 | 🟢 better |
| `cross_encoder_resolver` | `records_left_alone` | 3.4 | [1.9, 4.9] | 0.0021 | 🟢 better |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 0.3 | [−0.0, 0.8] | 0.9889 | ⚪ no real difference |
| `normalized_string_resolver` | `records_left_alone` | 1.4 | [0.6, 2.4] | 0.0105 | 🟢 better |
| `exact_key_entity_resolver` | `records_left_alone` | 1.1 | [0.4, 2.0] | 0.0296 | 🟢 better, but inside the margin |

</details>

**Decision (none within limit).** no technique may be named; records_left_alone, exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver could not be named, because over_merge_rate is not surely below 0.01.

## dblp_acm

250 entities from dblp_acm v1, dev split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `records_left_alone` (control) | 69.2 | [68.3, 70.1] | 100.0 | 52.9 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.004 |
| `exact_key_entity_resolver` | 96.7 | [95.5, 97.7] | 98.9 | 94.5 | 92.1 | 96.1 | 88.3 | 2.8 | [1.4, 5.7] ✗ | 0 | 0.0066 |
| `normalized_string_resolver` | 97.8 | [96.8, 98.6] | 98.9 | 96.6 | 94.5 | 96.3 | 92.8 | 2.8 | [1.4, 5.7] ✗ | 0 | 0.008 |
| `rapidfuzz_resolver` | 99.2 | [98.6, 99.6] | 98.7 | 99.6 | 97.6 | 96.1 | 99.1 | 3.6 | [1.9, 6.7] ✗ | 0 | 0.036 |
| `embedding_resolver` | 96.7 | [95.5, 97.7] | 98.3 | 95.1 | 90.9 | 92.2 | 89.7 | 3.6 | [1.9, 6.7] ✗ | 0 | 0.28 |
| `cross_encoder_resolver` | 98.6 | [97.8, 99.3] | 98.7 | 98.5 | 95.8 | 94.7 | 96.9 | 3.2 | [1.6, 6.2] ✗ | 0 | 4.06 |
| `probabilistic_resolver` | 99.8 | [99.5, 100.0] | 100.0 | 99.6 | 99.5 | 100.0 | 99.1 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.0871 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 |
|---:|---|---:|---|---|---|---|---|---|---|
| 1 | `probabilistic_resolver` ✗ | 99.8 | – | 🟢 +0.6 | 🟢 +1.2 | 🟢 +2.0 | 🟢 +3.1 | 🟢 +3.1 | 🟢 +30.6 |
| 2 | `rapidfuzz_resolver` ✗ | 99.2 | 🔴 −0.6 | – | ⚪ +0.5 | 🟢 +1.4 | 🟢 +2.5 | 🟢 +2.5 | 🟢 +30.0 |
| 3 | `cross_encoder_resolver` ✗ | 98.6 | 🔴 −1.2 | ⚪ −0.5 | – | 🟢 +0.8 | 🟢 +1.9 | 🟢 +1.9 | 🟢 +29.4 |
| 4 | `normalized_string_resolver` ✗ | 97.8 | 🔴 −2.0 | 🔴 −1.4 | 🔴 −0.8 | – | 🟡 +1.1 | 🟢 +1.1 | 🟢 +28.6 |
| 5 | `embedding_resolver` ✗ | 96.7 | 🔴 −3.1 | 🔴 −2.5 | 🔴 −1.9 | 🟡 −1.1 | – | ⚪ 0.0 | 🟢 +27.5 |
| 6 | `exact_key_entity_resolver` ✗ | 96.7 | 🔴 −3.1 | 🔴 −2.5 | 🔴 −1.9 | 🔴 −1.1 | ⚪ 0.0 | – | 🟢 +27.5 |
| 7 | `records_left_alone` ✗ | 69.2 | 🔴 −30.6 | 🔴 −30.0 | 🔴 −29.4 | 🔴 −28.6 | 🔴 −27.5 | 🔴 −27.5 | – |

<details><summary>The tests behind it: 21 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `probabilistic_resolver` | `rapidfuzz_resolver` | 0.6 | [0.1, 1.2] | 0.0420 | 🟢 better, but inside the margin |
| `probabilistic_resolver` | `cross_encoder_resolver` | 1.2 | [0.4, 2.0] | 0.0140 | 🟢 better |
| `probabilistic_resolver` | `normalized_string_resolver` | 2.0 | [1.1, 3.0] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `embedding_resolver` | 3.1 | [2.1, 4.2] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `exact_key_entity_resolver` | 3.1 | [2.0, 4.3] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `records_left_alone` | 30.6 | [29.6, 31.5] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 0.5 | [−0.0, 1.2] | 0.2298 | ⚪ no real difference |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 1.4 | [0.6, 2.2] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `embedding_resolver` | 2.5 | [1.4, 3.6] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 2.5 | [1.5, 3.5] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `records_left_alone` | 30.0 | [28.7, 31.1] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `normalized_string_resolver` | 0.8 | [0.2, 1.5] | 0.0415 | 🟢 better, but inside the margin |
| `cross_encoder_resolver` | `embedding_resolver` | 1.9 | [0.8, 3.1] | 0.0056 | 🟢 better |
| `cross_encoder_resolver` | `exact_key_entity_resolver` | 1.9 | [1.0, 2.9] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `records_left_alone` | 29.4 | [28.1, 30.7] | 0.0021 | 🟢 better |
| `normalized_string_resolver` | `embedding_resolver` | 1.1 | [−0.1, 2.3] | 0.2298 | 🟡 too close to call |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 1.1 | [0.4, 1.8] | 0.0168 | 🟢 better, but inside the margin |
| `normalized_string_resolver` | `records_left_alone` | 28.6 | [27.2, 29.9] | 0.0021 | 🟢 better |
| `embedding_resolver` | `exact_key_entity_resolver` | 0.0 | [−1.4, 1.4] | 0.9971 | ⚪ no real difference |
| `embedding_resolver` | `records_left_alone` | 27.5 | [26.0, 28.9] | 0.0021 | 🟢 better |
| `exact_key_entity_resolver` | `records_left_alone` | 27.5 | [26.0, 28.9] | 0.0021 | 🟢 better |

</details>

**Decision (none within limit).** no technique may be named; records_left_alone, exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver could not be named, because over_merge_rate is not surely below 0.01.

## dblp_scholar

250 entities from dblp_scholar v1, dev split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `records_left_alone` (control) | 74.5 | [69.3, 79.7] | 100.0 | 59.4 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.0028 |
| `exact_key_entity_resolver` | 84.2 | [79.5, 88.5] | 99.5 | 72.9 | 35.3 | 97.9 | 21.5 | 1.6 | [0.6, 4.0] ✗ | 0 | 0.0062 |
| `normalized_string_resolver` | 85.3 | [80.6, 89.6] | 99.5 | 74.6 | 38.5 | 98.1 | 24.0 | 1.6 | [0.6, 4.0] ✗ | 0 | 0.0074 |
| `rapidfuzz_resolver` | 96.6 | [94.8, 98.1] | 97.9 | 95.4 | 90.9 | 96.9 | 85.5 | 5.6 | [3.4, 9.2] ✗ | 0 | 0.0334 |
| `embedding_resolver` | 93.6 | [90.9, 96.0] | 99.5 | 88.3 | 77.3 | 99.3 | 63.3 | 1.6 | [0.6, 4.0] ✗ | 0 | 0.232 |
| `cross_encoder_resolver` | 91.5 | [88.3, 94.6] | 98.8 | 85.2 | 67.7 | 97.4 | 51.8 | 3.6 | [1.9, 6.7] ✗ | 0 | 3.73 |
| `probabilistic_resolver` | 97.2 | [95.9, 98.4] | 100.0 | 94.6 | 93.6 | 100.0 | 88.0 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.0887 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 |
|---:|---|---:|---|---|---|---|---|---|---|
| 1 | `probabilistic_resolver` ✗ | 97.2 | – | 🟡 +0.6 | 🟢 +3.6 | 🟢 +5.7 | 🟢 +11.9 | 🟢 +13.0 | 🟢 +22.7 |
| 2 | `rapidfuzz_resolver` ✗ | 96.6 | 🟡 −0.6 | – | 🟡 +3.0 | 🟢 +5.1 | 🟢 +11.4 | 🟢 +12.5 | 🟢 +22.1 |
| 3 | `embedding_resolver` ✗ | 93.6 | 🔴 −3.6 | 🟡 −3.0 | – | 🟡 +2.1 | 🟢 +8.3 | 🟢 +9.4 | 🟢 +19.1 |
| 4 | `cross_encoder_resolver` ✗ | 91.5 | 🔴 −5.7 | 🔴 −5.1 | 🟡 −2.1 | – | 🟢 +6.3 | 🟢 +7.4 | 🟢 +17.0 |
| 5 | `normalized_string_resolver` ✗ | 85.3 | 🔴 −11.9 | 🔴 −11.4 | 🔴 −8.3 | 🔴 −6.3 | – | ⚪ +1.1 | 🟢 +10.7 |
| 6 | `exact_key_entity_resolver` ✗ | 84.2 | 🔴 −13.0 | 🔴 −12.5 | 🔴 −9.4 | 🔴 −7.4 | ⚪ −1.1 | – | 🟢 +9.6 |
| 7 | `records_left_alone` ✗ | 74.5 | 🔴 −22.7 | 🔴 −22.1 | 🔴 −19.1 | 🔴 −17.0 | 🔴 −10.7 | 🔴 −9.6 | – |

<details><summary>The tests behind it: 21 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `probabilistic_resolver` | `rapidfuzz_resolver` | 0.6 | [−1.4, 2.7] | 0.6225 | 🟡 too close to call |
| `probabilistic_resolver` | `embedding_resolver` | 3.6 | [1.1, 6.4] | 0.0255 | 🟢 better |
| `probabilistic_resolver` | `cross_encoder_resolver` | 5.7 | [2.6, 8.9] | 0.0024 | 🟢 better |
| `probabilistic_resolver` | `normalized_string_resolver` | 11.9 | [7.7, 16.5] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `exact_key_entity_resolver` | 13.0 | [8.8, 17.6] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `records_left_alone` | 22.7 | [17.6, 27.7] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `embedding_resolver` | 3.0 | [0.5, 5.9] | 0.0723 | 🟡 too close to call |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 5.1 | [2.2, 8.4] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 11.4 | [7.3, 15.7] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 12.5 | [8.3, 16.8] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `records_left_alone` | 22.1 | [17.0, 27.1] | 0.0021 | 🟢 better |
| `embedding_resolver` | `cross_encoder_resolver` | 2.1 | [−0.3, 4.5] | 0.1906 | 🟡 too close to call |
| `embedding_resolver` | `normalized_string_resolver` | 8.3 | [5.2, 11.5] | 0.0021 | 🟢 better |
| `embedding_resolver` | `exact_key_entity_resolver` | 9.4 | [6.3, 12.6] | 0.0021 | 🟢 better |
| `embedding_resolver` | `records_left_alone` | 19.1 | [15.0, 23.0] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `normalized_string_resolver` | 6.3 | [3.8, 8.8] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `exact_key_entity_resolver` | 7.4 | [4.8, 9.9] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `records_left_alone` | 17.0 | [13.5, 20.3] | 0.0021 | 🟢 better |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 1.1 | [0.4, 2.0] | 0.0684 | ⚪ no real difference |
| `normalized_string_resolver` | `records_left_alone` | 10.7 | [8.6, 12.8] | 0.0021 | 🟢 better |
| `exact_key_entity_resolver` | `records_left_alone` | 9.6 | [7.7, 11.6] | 0.0021 | 🟢 better |

</details>

**Decision (none within limit).** no technique may be named; records_left_alone, exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver could not be named, because over_merge_rate is not surely below 0.01.

## How it was run

Rule: For each dataset, only resolvers whose over-merge rate (the share of true entities with a record that was joined to another entity's) has an upper 95% bound below 1% can be named. Of those, the one with the highest B³ F1 is named if its paired difference to every other is significant after Holm correction. If every one it does not beat is equivalent to it (the whole 95% interval of the difference inside ±2 points), the simplest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size".

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `records_left_alone` | `records_left_alone` | none | 0.0 |
| `exact_key_entity_resolver` | `exact_key_entity_resolver` | none | 0.003 |
| `normalized_string_resolver` | `normalized_string_resolver` | none | 0.003 |
| `rapidfuzz_resolver` | `rapidfuzz_resolver` | none | 0.002 |
| `embedding_resolver` | `embedding_resolver` | `sentence-transformers/all-MiniLM-L6-v2@c9745ed1d9` | 2.682 |
| `cross_encoder_resolver` | `cross_encoder_resolver` | `cross-encoder/stsb-roberta-base@d576534b67` | 0.003 |
| `probabilistic_resolver` | `probabilistic_resolver` | none | 0.003 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `f4f747f92c83` with uncommitted changes; 22.03 s in all, peak memory 1046.8 MB. `run.json` has the full record.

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
