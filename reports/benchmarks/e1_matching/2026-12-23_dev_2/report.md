<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# e1_matching v3: dev run of 2026-12-23

Which resolver finds the records of two sources that are the same product or paper, without joining different ones, with its default settings?

Metric: B³ F1, higher is better, with 95% intervals (10,000 resamples of one entity). Margin ±2.0 points; α = 0.05 after Holm, within each group.

Only a technique whose whole interval of over merge rate is below 1.0 points can be named; ✗ marks the others.

## abt_buy

250 entities from abt_buy v1, dev split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `records_left_alone` (control) | 67.8 | [66.9, 68.6] | 100.0 | 51.2 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.004 |
| `exact_key_entity_resolver` | 68.1 | [67.2, 69.1] | 100.0 | 51.6 | 1.6 | 100.0 | 0.8 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.0092 |
| `normalized_string_resolver` | 68.1 | [67.2, 69.1] | 100.0 | 51.6 | 1.6 | 100.0 | 0.8 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.0094 |
| `rapidfuzz_resolver` | 73.8 | [71.9, 75.7] | 99.8 | 58.5 | 25.7 | 97.3 | 14.8 | 0.8 | [0.2, 2.9] ✗ | 0 | 0.0544 |
| `embedding_resolver` | 69.9 | [68.5, 71.3] | 100.0 | 53.7 | 9.4 | 100.0 | 4.9 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.578 |
| `cross_encoder_resolver` | 78.4 | [76.3, 80.4] | 100.0 | 64.4 | 42.2 | 100.0 | 26.7 | 0.0 | [0.0, 1.5] ✗ | 0 | 3.03 |
| `probabilistic_resolver` | 80.3 | [78.2, 82.6] | 100.0 | 67.1 | 48.6 | 100.0 | 32.1 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.0677 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 |
|---:|---|---:|---|---|---|---|---|---|---|
| 1 | `probabilistic_resolver` ✗ | 80.3 | – | 🟡 +2.0 | 🟢 +6.6 | 🟢 +10.5 | 🟢 +12.2 | 🟢 +12.2 | 🟢 +12.6 |
| 2 | `cross_encoder_resolver` ✗ | 78.4 | 🟡 −2.0 | – | 🟢 +4.6 | 🟢 +8.5 | 🟢 +10.2 | 🟢 +10.2 | 🟢 +10.6 |
| 3 | `rapidfuzz_resolver` ✗ | 73.8 | 🔴 −6.6 | 🔴 −4.6 | – | 🟢 +3.9 | 🟢 +5.7 | 🟢 +5.7 | 🟢 +6.0 |
| 4 | `embedding_resolver` ✗ | 69.9 | 🔴 −10.5 | 🔴 −8.5 | 🔴 −3.9 | – | 🟢 +1.8 | 🟢 +1.8 | 🟢 +2.1 |
| 5 | `exact_key_entity_resolver` ✗ | 68.1 | 🔴 −12.2 | 🔴 −10.2 | 🔴 −5.7 | 🔴 −1.8 | – | ⚪ 0.0 | ⚪ +0.4 |
| 6 | `normalized_string_resolver` ✗ | 68.1 | 🔴 −12.2 | 🔴 −10.2 | 🔴 −5.7 | 🔴 −1.8 | ⚪ 0.0 | – | ⚪ +0.4 |
| 7 | `records_left_alone` ✗ | 67.8 | 🔴 −12.6 | 🔴 −10.6 | 🔴 −6.0 | 🔴 −2.1 | ⚪ −0.4 | ⚪ −0.4 | – |

<details><summary>The tests behind it: 21 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `probabilistic_resolver` | `cross_encoder_resolver` | 2.0 | [0.2, 3.7] | 0.1144 | 🟡 too close to call |
| `probabilistic_resolver` | `rapidfuzz_resolver` | 6.6 | [4.7, 8.5] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `embedding_resolver` | 10.5 | [8.1, 12.8] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `exact_key_entity_resolver` | 12.2 | [10.1, 14.4] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `normalized_string_resolver` | 12.2 | [10.1, 14.4] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `records_left_alone` | 12.6 | [10.5, 14.7] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `rapidfuzz_resolver` | 4.6 | [2.5, 6.7] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `embedding_resolver` | 8.5 | [6.3, 10.7] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `exact_key_entity_resolver` | 10.2 | [8.3, 12.3] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `normalized_string_resolver` | 10.2 | [8.3, 12.3] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `records_left_alone` | 10.6 | [8.6, 12.6] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `embedding_resolver` | 3.9 | [1.9, 5.9] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 5.7 | [4.0, 7.4] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 5.7 | [4.0, 7.4] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `records_left_alone` | 6.0 | [4.3, 7.8] | 0.0021 | 🟢 better |
| `embedding_resolver` | `exact_key_entity_resolver` | 1.8 | [0.7, 3.0] | 0.0306 | 🟢 better |
| `embedding_resolver` | `normalized_string_resolver` | 1.8 | [0.7, 3.0] | 0.0306 | 🟢 better |
| `embedding_resolver` | `records_left_alone` | 2.1 | [1.1, 3.3] | 0.0028 | 🟢 better |
| `exact_key_entity_resolver` | `normalized_string_resolver` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `exact_key_entity_resolver` | `records_left_alone` | 0.4 | [−0.0, 0.9] | 1.0000 | ⚪ no real difference |
| `normalized_string_resolver` | `records_left_alone` | 0.4 | [−0.0, 0.9] | 1.0000 | ⚪ no real difference |

</details>

**Decision (none within limit).** no technique may be named; records_left_alone, exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver could not be named, because over_merge_rate is not surely below 0.01.

## amazon_google

1,000 entities from amazon_google v2, dev split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `records_left_alone` (control) | 79.1 | [77.8, 80.4] | 100.0 | 65.4 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 0.4] | 0 | 0.0112 |
| `exact_key_entity_resolver` | 80.5 | [79.3, 81.7] | 99.2 | 67.7 | 14.6 | 78.5 | 8.1 | 2.4 | [1.6, 3.5] ✗ | 0 | 0.0312 |
| `normalized_string_resolver` | 80.7 | [79.5, 81.9] | 99.2 | 68.0 | 16.0 | 80.0 | 8.9 | 2.4 | [1.6, 3.5] ✗ | 0 | 0.0297 |
| `rapidfuzz_resolver` | 87.7 | [86.6, 88.9] | 97.9 | 79.5 | 53.4 | 88.0 | 38.3 | 6.4 | [5.0, 8.1] ✗ | 0 | 0.242 |
| `embedding_resolver` | 87.2 | [86.1, 88.4] | 99.1 | 77.9 | 49.9 | 93.5 | 34.0 | 2.8 | [1.9, 4.0] ✗ | 0 | 0.816 |
| `cross_encoder_resolver` | 83.2 | [82.0, 84.4] | 98.4 | 72.1 | 31.5 | 83.1 | 19.5 | 5.0 | [3.8, 6.5] ✗ | 0 | 6.54 |
| `probabilistic_resolver` | 82.7 | [81.5, 83.9] | 99.3 | 70.9 | 27.6 | 90.4 | 16.3 | 2.2 | [1.5, 3.3] ✗ | 0 | 0.24 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 |
|---:|---|---:|---|---|---|---|---|---|---|
| 1 | `rapidfuzz_resolver` ✗ | 87.7 | – | ⚪ +0.5 | 🟢 +4.5 | 🟢 +5.0 | 🟢 +7.1 | 🟢 +7.3 | 🟢 +8.6 |
| 2 | `embedding_resolver` ✗ | 87.2 | ⚪ −0.5 | – | 🟢 +4.0 | 🟢 +4.5 | 🟢 +6.6 | 🟢 +6.8 | 🟢 +8.1 |
| 3 | `cross_encoder_resolver` ✗ | 83.2 | 🔴 −4.5 | 🔴 −4.0 | – | ⚪ +0.5 | 🟢 +2.5 | 🟢 +2.7 | 🟢 +4.1 |
| 4 | `probabilistic_resolver` ✗ | 82.7 | 🔴 −5.0 | 🔴 −4.5 | ⚪ −0.5 | – | 🟢 +2.1 | 🟢 +2.3 | 🟢 +3.6 |
| 5 | `normalized_string_resolver` ✗ | 80.7 | 🔴 −7.1 | 🔴 −6.6 | 🔴 −2.5 | 🔴 −2.1 | – | ⚪ +0.2 | 🟢 +1.5 |
| 6 | `exact_key_entity_resolver` ✗ | 80.5 | 🔴 −7.3 | 🔴 −6.8 | 🔴 −2.7 | 🔴 −2.3 | ⚪ −0.2 | – | 🟢 +1.3 |
| 7 | `records_left_alone` | 79.1 | 🔴 −8.6 | 🔴 −8.1 | 🔴 −4.1 | 🔴 −3.6 | 🔴 −1.5 | 🔴 −1.3 | – |

<details><summary>The tests behind it: 21 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `rapidfuzz_resolver` | `embedding_resolver` | 0.5 | [−0.4, 1.4] | 0.5987 | ⚪ no real difference |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 4.5 | [3.6, 5.5] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `probabilistic_resolver` | 5.0 | [4.0, 6.0] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 7.1 | [6.1, 8.0] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 7.3 | [6.3, 8.2] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `records_left_alone` | 8.6 | [7.5, 9.7] | 0.0021 | 🟢 better |
| `embedding_resolver` | `cross_encoder_resolver` | 4.0 | [3.1, 5.1] | 0.0021 | 🟢 better |
| `embedding_resolver` | `probabilistic_resolver` | 4.5 | [3.5, 5.5] | 0.0021 | 🟢 better |
| `embedding_resolver` | `normalized_string_resolver` | 6.6 | [5.6, 7.5] | 0.0021 | 🟢 better |
| `embedding_resolver` | `exact_key_entity_resolver` | 6.8 | [5.8, 7.7] | 0.0021 | 🟢 better |
| `embedding_resolver` | `records_left_alone` | 8.1 | [7.1, 9.1] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `probabilistic_resolver` | 0.5 | [−0.4, 1.3] | 0.5987 | ⚪ no real difference |
| `cross_encoder_resolver` | `normalized_string_resolver` | 2.5 | [1.9, 3.2] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `exact_key_entity_resolver` | 2.7 | [2.0, 3.4] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `records_left_alone` | 4.1 | [3.2, 4.9] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `normalized_string_resolver` | 2.1 | [1.4, 2.8] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `exact_key_entity_resolver` | 2.3 | [1.6, 3.0] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `records_left_alone` | 3.6 | [2.9, 4.4] | 0.0021 | 🟢 better |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 0.2 | [0.0, 0.4] | 0.1932 | ⚪ no real difference |
| `normalized_string_resolver` | `records_left_alone` | 1.5 | [1.0, 2.1] | 0.0021 | 🟢 better |
| `exact_key_entity_resolver` | `records_left_alone` | 1.3 | [0.8, 1.9] | 0.0021 | 🟢 better, but inside the margin |

</details>

**Decision (only one).** records_left_alone is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver could not be named, because over_merge_rate is not surely below 0.01.

## dblp_acm

1,000 entities from dblp_acm v2, dev split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `records_left_alone` (control) | 69.2 | [68.7, 69.7] | 100.0 | 52.9 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 0.4] | 0 | 0.0141 |
| `exact_key_entity_resolver` | 96.5 | [95.9, 97.0] | 98.3 | 94.7 | 88.8 | 88.8 | 88.8 | 3.6 | [2.6, 4.9] ✗ | 0 | 0.036 |
| `normalized_string_resolver` | 97.1 | [96.5, 97.6] | 98.3 | 95.8 | 90.1 | 89.0 | 91.1 | 3.6 | [2.6, 4.9] ✗ | 0 | 0.0364 |
| `rapidfuzz_resolver` | 99.3 | [99.0, 99.6] | 99.9 | 98.7 | 98.5 | 99.9 | 97.2 | 0.2 | [0.1, 0.7] | 0 | 0.457 |
| `embedding_resolver` | 97.1 | [96.5, 97.6] | 100.0 | 94.3 | 93.5 | 100.0 | 87.9 | 0.0 | [0.0, 0.4] | 0 | 1.11 |
| `cross_encoder_resolver` | 98.8 | [98.5, 99.1] | 100.0 | 97.7 | 97.5 | 100.0 | 95.1 | 0.0 | [0.0, 0.4] | 0 | 9.32 |
| `probabilistic_resolver` | 99.7 | [99.5, 99.9] | 99.9 | 99.5 | 99.4 | 99.9 | 98.9 | 0.2 | [0.1, 0.7] | 0 | 0.468 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 |
|---:|---|---:|---|---|---|---|---|---|---|
| 1 | `probabilistic_resolver` | 99.7 | – | 🟢 +0.4 | 🟢 +0.9 | 🟢 +2.6 | 🟢 +2.7 | 🟢 +3.2 | 🟢 +30.5 |
| 2 | `rapidfuzz_resolver` | 99.3 | 🔴 −0.4 | – | 🟢 +0.5 | 🟢 +2.2 | 🟢 +2.2 | 🟢 +2.8 | 🟢 +30.1 |
| 3 | `cross_encoder_resolver` | 98.8 | 🔴 −0.9 | 🔴 −0.5 | – | 🟢 +1.8 | 🟢 +1.8 | 🟢 +2.3 | 🟢 +29.6 |
| 4 | `embedding_resolver` | 97.1 | 🔴 −2.6 | 🔴 −2.2 | 🔴 −1.8 | – | ⚪ 0.0 | ⚪ +0.6 | 🟢 +27.9 |
| 5 | `normalized_string_resolver` ✗ | 97.1 | 🔴 −2.7 | 🔴 −2.2 | 🔴 −1.8 | ⚪ 0.0 | – | 🟢 +0.6 | 🟢 +27.9 |
| 6 | `exact_key_entity_resolver` ✗ | 96.5 | 🔴 −3.2 | 🔴 −2.8 | 🔴 −2.3 | ⚪ −0.6 | 🔴 −0.6 | – | 🟢 +27.3 |
| 7 | `records_left_alone` | 69.2 | 🔴 −30.5 | 🔴 −30.1 | 🔴 −29.6 | 🔴 −27.9 | 🔴 −27.9 | 🔴 −27.3 | – |

<details><summary>The tests behind it: 21 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `probabilistic_resolver` | `rapidfuzz_resolver` | 0.4 | [0.2, 0.7] | 0.0030 | 🟢 better, but inside the margin |
| `probabilistic_resolver` | `cross_encoder_resolver` | 0.9 | [0.6, 1.2] | 0.0021 | 🟢 better, but inside the margin |
| `probabilistic_resolver` | `embedding_resolver` | 2.6 | [2.1, 3.2] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `normalized_string_resolver` | 2.7 | [2.2, 3.2] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `exact_key_entity_resolver` | 3.2 | [2.7, 3.8] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `records_left_alone` | 30.5 | [30.0, 31.0] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 0.5 | [0.2, 0.8] | 0.0028 | 🟢 better, but inside the margin |
| `rapidfuzz_resolver` | `embedding_resolver` | 2.2 | [1.7, 2.8] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 2.2 | [1.8, 2.7] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 2.8 | [2.3, 3.3] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `records_left_alone` | 30.1 | [29.6, 30.6] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `embedding_resolver` | 1.8 | [1.2, 2.3] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `normalized_string_resolver` | 1.8 | [1.4, 2.2] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `exact_key_entity_resolver` | 2.3 | [1.9, 2.8] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `records_left_alone` | 29.6 | [29.1, 30.2] | 0.0021 | 🟢 better |
| `embedding_resolver` | `normalized_string_resolver` | 0.0 | [−0.6, 0.6] | 0.9955 | ⚪ no real difference |
| `embedding_resolver` | `exact_key_entity_resolver` | 0.6 | [−0.1, 1.3] | 0.2112 | ⚪ no real difference |
| `embedding_resolver` | `records_left_alone` | 27.9 | [27.2, 28.6] | 0.0021 | 🟢 better |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 0.6 | [0.3, 0.8] | 0.0021 | 🟢 better, but inside the margin |
| `normalized_string_resolver` | `records_left_alone` | 27.9 | [27.1, 28.6] | 0.0021 | 🟢 better |
| `exact_key_entity_resolver` | `records_left_alone` | 27.3 | [26.5, 28.0] | 0.0021 | 🟢 better |

</details>

**Decision (best).** probabilistic_resolver is ahead of every other technique within the limit after Holm correction; exact_key_entity_resolver, normalized_string_resolver could not be named, because over_merge_rate is not surely below 0.01.

## dblp_scholar

1,000 entities from dblp_scholar v2, dev split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `records_left_alone` (control) | 76.5 | [74.0, 79.0] | 100.0 | 62.0 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 0.4] | 0 | 0.0125 |
| `exact_key_entity_resolver` | 86.2 | [84.0, 88.4] | 98.7 | 76.5 | 38.9 | 82.8 | 25.4 | 2.6 | [1.8, 3.8] ✗ | 0 | 0.0585 |
| `normalized_string_resolver` | 87.2 | [85.0, 89.3] | 98.6 | 78.1 | 42.4 | 83.9 | 28.4 | 3.0 | [2.1, 4.3] ✗ | 0 | 0.0684 |
| `rapidfuzz_resolver` | 95.5 | [94.5, 96.4] | 96.2 | 94.7 | 83.8 | 86.7 | 81.0 | 8.4 | [6.8, 10.3] ✗ | 0 | 0.334 |
| `embedding_resolver` | 93.6 | [92.3, 94.9] | 98.3 | 89.4 | 77.7 | 96.1 | 65.2 | 4.4 | [3.3, 5.9] ✗ | 0 | 0.743 |
| `cross_encoder_resolver` | 90.9 | [89.3, 92.3] | 96.9 | 85.5 | 63.1 | 86.0 | 49.8 | 7.4 | [5.9, 9.2] ✗ | 0 | 15 |
| `probabilistic_resolver` | 96.9 | [96.1, 97.6] | 99.1 | 94.8 | 91.3 | 98.3 | 85.2 | 2.5 | [1.7, 3.7] ✗ | 0 | 0.365 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 |
|---:|---|---:|---|---|---|---|---|---|---|
| 1 | `probabilistic_resolver` ✗ | 96.9 | – | 🟢 +1.4 | 🟢 +3.2 | 🟢 +6.0 | 🟢 +9.7 | 🟢 +10.7 | 🟢 +20.4 |
| 2 | `rapidfuzz_resolver` ✗ | 95.5 | 🔴 −1.4 | – | 🟢 +1.8 | 🟢 +4.6 | 🟢 +8.3 | 🟢 +9.2 | 🟢 +19.0 |
| 3 | `embedding_resolver` ✗ | 93.6 | 🔴 −3.2 | 🔴 −1.8 | – | 🟢 +2.8 | 🟢 +6.5 | 🟢 +7.4 | 🟢 +17.1 |
| 4 | `cross_encoder_resolver` ✗ | 90.9 | 🔴 −6.0 | 🔴 −4.6 | 🔴 −2.8 | – | 🟢 +3.7 | 🟢 +4.6 | 🟢 +14.3 |
| 5 | `normalized_string_resolver` ✗ | 87.2 | 🔴 −9.7 | 🔴 −8.3 | 🔴 −6.5 | 🔴 −3.7 | – | 🟢 +0.9 | 🟢 +10.7 |
| 6 | `exact_key_entity_resolver` ✗ | 86.2 | 🔴 −10.7 | 🔴 −9.2 | 🔴 −7.4 | 🔴 −4.6 | 🔴 −0.9 | – | 🟢 +9.7 |
| 7 | `records_left_alone` | 76.5 | 🔴 −20.4 | 🔴 −19.0 | 🔴 −17.1 | 🔴 −14.3 | 🔴 −10.7 | 🔴 −9.7 | – |

<details><summary>The tests behind it: 21 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `probabilistic_resolver` | `rapidfuzz_resolver` | 1.4 | [0.4, 2.4] | 0.0056 | 🟢 better |
| `probabilistic_resolver` | `embedding_resolver` | 3.2 | [2.0, 4.6] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `cross_encoder_resolver` | 6.0 | [4.6, 7.6] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `normalized_string_resolver` | 9.7 | [7.7, 11.8] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `exact_key_entity_resolver` | 10.7 | [8.7, 12.8] | 0.0021 | 🟢 better |
| `probabilistic_resolver` | `records_left_alone` | 20.4 | [18.0, 22.8] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `embedding_resolver` | 1.8 | [0.8, 2.9] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 4.6 | [3.3, 6.0] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 8.3 | [6.5, 10.2] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 9.2 | [7.3, 11.2] | 0.0021 | 🟢 better |
| `rapidfuzz_resolver` | `records_left_alone` | 19.0 | [16.6, 21.3] | 0.0021 | 🟢 better |
| `embedding_resolver` | `cross_encoder_resolver` | 2.8 | [1.7, 4.0] | 0.0021 | 🟢 better |
| `embedding_resolver` | `normalized_string_resolver` | 6.5 | [4.9, 8.1] | 0.0021 | 🟢 better |
| `embedding_resolver` | `exact_key_entity_resolver` | 7.4 | [5.8, 9.1] | 0.0021 | 🟢 better |
| `embedding_resolver` | `records_left_alone` | 17.1 | [15.1, 19.2] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `normalized_string_resolver` | 3.7 | [2.6, 4.8] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `exact_key_entity_resolver` | 4.6 | [3.5, 5.8] | 0.0021 | 🟢 better |
| `cross_encoder_resolver` | `records_left_alone` | 14.3 | [12.7, 16.0] | 0.0021 | 🟢 better |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 0.9 | [0.6, 1.3] | 0.0021 | 🟢 better, but inside the margin |
| `normalized_string_resolver` | `records_left_alone` | 10.7 | [9.5, 11.8] | 0.0021 | 🟢 better |
| `exact_key_entity_resolver` | `records_left_alone` | 9.7 | [8.6, 10.8] | 0.0021 | 🟢 better |

</details>

**Decision (only one).** records_left_alone is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver could not be named, because over_merge_rate is not surely below 0.01.

## How it was run

Rule: For each dataset, only resolvers whose over-merge rate (the share of true entities with a record that was joined to another entity's) has an upper 95% bound below 1% can be named. Of those, the one with the highest B³ F1 is named if its paired difference to every other is significant after Holm correction. If every one it does not beat is equivalent to it (the whole 95% interval of the difference inside ±2 points), the simplest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size".

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `records_left_alone` | `records_left_alone` | none | 0.0 |
| `exact_key_entity_resolver` | `exact_key_entity_resolver` | none | 0.004 |
| `normalized_string_resolver` | `normalized_string_resolver` | none | 0.003 |
| `rapidfuzz_resolver` | `rapidfuzz_resolver` | none | 0.003 |
| `embedding_resolver` | `embedding_resolver` | `sentence-transformers/all-MiniLM-L6-v2@c9745ed1d9` | 2.936 |
| `cross_encoder_resolver` | `cross_encoder_resolver` | `cross-encoder/stsb-roberta-base@d576534b67` | 0.003 |
| `probabilistic_resolver` | `probabilistic_resolver` | none | 0.003 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `fdb0e0822ae3` with uncommitted changes; 43.022 s in all, peak memory 1252.8 MB. `run.json` has the full record.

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
