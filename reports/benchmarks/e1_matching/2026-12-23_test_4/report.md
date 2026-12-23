<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# e1_matching v4: test run of 2026-12-23

Which resolver finds the records of two sources that are the same product or paper, without joining different ones, with its default settings, and what is it worth to join its open pairs or to answer 100 of them?

Metric: B³ F1, higher is better, with 95% intervals (10,000 resamples of one entity). Margin ±2.0 points; α = 0.05 after Holm, within each group.

Only a technique whose whole interval of over merge rate is below 1.0 points can be named; ✗ marks the others.

## abt_buy

800 entities from abt_buy v1, test split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `records_left_alone` (control) | 67.9 | [67.5, 68.3] | 100.0 | 51.4 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 0.5] | 0 | 0.0106 |
| `exact_key_entity_resolver` | 68.2 | [67.7, 68.8] | 99.6 | 51.9 | 2.0 | 42.1 | 1.0 | 1.4 | [0.8, 2.4] ✗ | 0 | 0.0245 |
| `normalized_string_resolver` | 68.2 | [67.7, 68.8] | 99.6 | 51.9 | 2.0 | 42.1 | 1.0 | 1.4 | [0.8, 2.4] ✗ | 0 | 0.0285 |
| `rapidfuzz_resolver` | 72.6 | [71.6, 73.6] | 99.6 | 57.1 | 20.5 | 89.9 | 11.6 | 1.1 | [0.6, 2.1] ✗ | 0 | 0.304 |
| `embedding_resolver` | 70.3 | [69.5, 71.1] | 99.6 | 54.3 | 11.2 | 80.7 | 6.0 | 1.4 | [0.8, 2.4] ✗ | 0 | 1.34 |
| `cross_encoder_resolver` | 78.1 | [76.9, 79.3] | 99.4 | 64.3 | 41.1 | 94.0 | 26.3 | 1.8 | [1.0, 2.9] ✗ | 0 | 8.27 |
| `probabilistic_resolver` | 71.4 | [70.5, 72.3] | 99.6 | 55.6 | 15.6 | 86.8 | 8.6 | 1.1 | [0.6, 2.1] ✗ | 0 | 0.295 |
| `probabilistic_from_half` | 87.9 | [86.8, 89.0] | 99.3 | 78.8 | 70.9 | 96.6 | 56.0 | 2.4 | [1.5, 3.7] ✗ | 0 | 0.292 |
| `probabilistic_100_answers` | 76.2 | [75.0, 77.3] | 99.7 | 61.6 | 34.3 | 94.7 | 21.0 | 0.9 | [0.4, 1.8] ✗ | 0 | 0.587 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 | vs 8 | vs 9 |
|---:|---|---:|---|---|---|---|---|---|---|---|---|
| 1 | `probabilistic_from_half` ✗ | 87.9 | – | 🟢 +9.8 | 🟢 +11.7 | 🟢 +15.3 | 🟢 +16.5 | 🟢 +17.6 | 🟢 +19.6 | 🟢 +19.6 | 🟢 +20.0 |
| 2 | `cross_encoder_resolver` ✗ | 78.1 | 🔴 −9.8 | – | 🟢 +1.9 | 🟢 +5.5 | 🟢 +6.7 | 🟢 +7.8 | 🟢 +9.9 | 🟢 +9.9 | 🟢 +10.2 |
| 3 | `probabilistic_100_answers` ✗ | 76.2 | 🔴 −11.7 | 🔴 −1.9 | – | 🟢 +3.6 | 🟢 +4.8 | 🟢 +5.9 | 🟢 +7.9 | 🟢 +7.9 | 🟢 +8.3 |
| 4 | `rapidfuzz_resolver` ✗ | 72.6 | 🔴 −15.3 | 🔴 −5.5 | 🔴 −3.6 | – | 🟢 +1.2 | 🟢 +2.3 | 🟢 +4.3 | 🟢 +4.3 | 🟢 +4.7 |
| 5 | `probabilistic_resolver` ✗ | 71.4 | 🔴 −16.5 | 🔴 −6.7 | 🔴 −4.8 | 🔴 −1.2 | – | 🟡 +1.1 | 🟢 +3.1 | 🟢 +3.1 | 🟢 +3.5 |
| 6 | `embedding_resolver` ✗ | 70.3 | 🔴 −17.6 | 🔴 −7.8 | 🔴 −5.9 | 🔴 −2.3 | 🟡 −1.1 | – | 🟢 +2.0 | 🟢 +2.0 | 🟢 +2.4 |
| 7 | `exact_key_entity_resolver` ✗ | 68.2 | 🔴 −19.6 | 🔴 −9.9 | 🔴 −7.9 | 🔴 −4.3 | 🔴 −3.1 | 🔴 −2.0 | – | ⚪ 0.0 | ⚪ +0.3 |
| 8 | `normalized_string_resolver` ✗ | 68.2 | 🔴 −19.6 | 🔴 −9.9 | 🔴 −7.9 | 🔴 −4.3 | 🔴 −3.1 | 🔴 −2.0 | ⚪ 0.0 | – | ⚪ +0.3 |
| 9 | `records_left_alone` | 67.9 | 🔴 −20.0 | 🔴 −10.2 | 🔴 −8.3 | 🔴 −4.7 | 🔴 −3.5 | 🔴 −2.4 | ⚪ −0.3 | ⚪ −0.3 | – |

<details><summary>The tests behind it: 36 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `probabilistic_from_half` | `cross_encoder_resolver` | 9.8 | [8.6, 11.0] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `probabilistic_100_answers` | 11.7 | [10.6, 12.9] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `rapidfuzz_resolver` | 15.3 | [14.1, 16.5] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `probabilistic_resolver` | 16.5 | [15.3, 17.7] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `embedding_resolver` | 17.6 | [16.3, 18.8] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `exact_key_entity_resolver` | 19.6 | [18.5, 20.8] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `normalized_string_resolver` | 19.6 | [18.5, 20.8] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `records_left_alone` | 20.0 | [18.8, 21.1] | 0.0036 | 🟢 better |
| `cross_encoder_resolver` | `probabilistic_100_answers` | 1.9 | [0.8, 3.1] | 0.0078 | 🟢 better |
| `cross_encoder_resolver` | `rapidfuzz_resolver` | 5.5 | [4.3, 6.7] | 0.0036 | 🟢 better |
| `cross_encoder_resolver` | `probabilistic_resolver` | 6.7 | [5.6, 7.9] | 0.0036 | 🟢 better |
| `cross_encoder_resolver` | `embedding_resolver` | 7.8 | [6.6, 9.1] | 0.0036 | 🟢 better |
| `cross_encoder_resolver` | `exact_key_entity_resolver` | 9.9 | [8.7, 11.0] | 0.0036 | 🟢 better |
| `cross_encoder_resolver` | `normalized_string_resolver` | 9.9 | [8.7, 11.0] | 0.0036 | 🟢 better |
| `cross_encoder_resolver` | `records_left_alone` | 10.2 | [9.1, 11.4] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `rapidfuzz_resolver` | 3.6 | [2.7, 4.6] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `probabilistic_resolver` | 4.8 | [3.9, 5.7] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `embedding_resolver` | 5.9 | [4.7, 7.1] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `exact_key_entity_resolver` | 7.9 | [6.9, 9.0] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `normalized_string_resolver` | 7.9 | [6.9, 9.0] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `records_left_alone` | 8.3 | [7.2, 9.4] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `probabilistic_resolver` | 1.2 | [0.4, 2.0] | 0.0185 | 🟢 better, but inside the margin |
| `rapidfuzz_resolver` | `embedding_resolver` | 2.3 | [1.2, 3.4] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 4.3 | [3.5, 5.2] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 4.3 | [3.5, 5.2] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `records_left_alone` | 4.7 | [3.8, 5.6] | 0.0036 | 🟢 better |
| `probabilistic_resolver` | `embedding_resolver` | 1.1 | [0.1, 2.1] | 0.1200 | 🟡 too close to call |
| `probabilistic_resolver` | `exact_key_entity_resolver` | 3.1 | [2.4, 3.9] | 0.0036 | 🟢 better |
| `probabilistic_resolver` | `normalized_string_resolver` | 3.1 | [2.4, 3.9] | 0.0036 | 🟢 better |
| `probabilistic_resolver` | `records_left_alone` | 3.5 | [2.7, 4.3] | 0.0036 | 🟢 better |
| `embedding_resolver` | `exact_key_entity_resolver` | 2.0 | [1.4, 2.8] | 0.0036 | 🟢 better |
| `embedding_resolver` | `normalized_string_resolver` | 2.0 | [1.4, 2.8] | 0.0036 | 🟢 better |
| `embedding_resolver` | `records_left_alone` | 2.4 | [1.7, 3.1] | 0.0036 | 🟢 better |
| `exact_key_entity_resolver` | `normalized_string_resolver` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `exact_key_entity_resolver` | `records_left_alone` | 0.3 | [0.1, 0.7] | 0.1200 | ⚪ no real difference |
| `normalized_string_resolver` | `records_left_alone` | 0.3 | [0.1, 0.7] | 0.1200 | ⚪ no real difference |

</details>

**Decision (only one).** records_left_alone is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver, probabilistic_from_half, probabilistic_100_answers could not be named, because over_merge_rate is not surely below 0.01.

## amazon_google

1,000 entities from amazon_google v2, test split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `records_left_alone` (control) | 79.3 | [78.0, 80.6] | 100.0 | 65.7 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 0.4] | 0 | 0.0103 |
| `exact_key_entity_resolver` | 79.8 | [78.7, 81.0] | 97.6 | 67.5 | 12.2 | 50.0 | 6.9 | 6.8 | [5.4, 8.5] ✗ | 0 | 0.0232 |
| `normalized_string_resolver` | 79.8 | [78.7, 81.0] | 97.6 | 67.6 | 12.4 | 50.0 | 7.1 | 7.0 | [5.6, 8.8] ✗ | 0 | 0.0284 |
| `rapidfuzz_resolver` | 86.6 | [85.4, 87.8] | 96.9 | 78.3 | 48.8 | 82.1 | 34.7 | 9.4 | [7.7, 11.4] ✗ | 0 | 0.226 |
| `embedding_resolver` | 86.2 | [85.1, 87.4] | 98.0 | 77.0 | 46.2 | 86.0 | 31.6 | 5.6 | [4.3, 7.2] ✗ | 0 | 0.69 |
| `cross_encoder_resolver` | 82.7 | [81.5, 83.9] | 97.3 | 71.9 | 29.6 | 73.2 | 18.5 | 8.0 | [6.5, 9.8] ✗ | 0 | 6.42 |
| `probabilistic_resolver` | 81.8 | [80.6, 83.0] | 99.4 | 69.5 | 22.0 | 87.6 | 12.6 | 1.8 | [1.1, 2.8] ✗ | 0 | 0.279 |
| `probabilistic_from_half` | 88.7 | [87.5, 89.8] | 96.3 | 82.1 | 58.5 | 83.1 | 45.2 | 11.0 | [9.2, 13.1] ✗ | 0 | 0.261 |
| `probabilistic_100_answers` | 84.7 | [83.5, 85.9] | 99.4 | 73.8 | 38.0 | 93.1 | 23.9 | 1.8 | [1.1, 2.8] ✗ | 0 | 0.552 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 | vs 8 | vs 9 |
|---:|---|---:|---|---|---|---|---|---|---|---|---|
| 1 | `probabilistic_from_half` ✗ | 88.7 | – | 🟢 +2.0 | 🟢 +2.4 | 🟢 +3.9 | 🟢 +5.9 | 🟢 +6.8 | 🟢 +8.8 | 🟢 +8.8 | 🟢 +9.4 |
| 2 | `rapidfuzz_resolver` ✗ | 86.6 | 🔴 −2.0 | – | ⚪ +0.4 | 🟢 +1.9 | 🟢 +3.9 | 🟢 +4.8 | 🟢 +6.8 | 🟢 +6.8 | 🟢 +7.3 |
| 3 | `embedding_resolver` ✗ | 86.2 | 🔴 −2.4 | ⚪ −0.4 | – | 🟢 +1.5 | 🟢 +3.5 | 🟢 +4.4 | 🟢 +6.4 | 🟢 +6.4 | 🟢 +7.0 |
| 4 | `probabilistic_100_answers` ✗ | 84.7 | 🔴 −3.9 | 🔴 −1.9 | 🔴 −1.5 | – | 🟢 +2.0 | 🟢 +2.9 | 🟢 +4.9 | 🟢 +4.9 | 🟢 +5.5 |
| 5 | `cross_encoder_resolver` ✗ | 82.7 | 🔴 −5.9 | 🔴 −3.9 | 🔴 −3.5 | 🔴 −2.0 | – | ⚪ +0.9 | 🟢 +2.9 | 🟢 +2.9 | 🟢 +3.4 |
| 6 | `probabilistic_resolver` ✗ | 81.8 | 🔴 −6.8 | 🔴 −4.8 | 🔴 −4.4 | 🔴 −2.9 | ⚪ −0.9 | – | 🟢 +2.0 | 🟢 +2.0 | 🟢 +2.5 |
| 7 | `normalized_string_resolver` ✗ | 79.8 | 🔴 −8.8 | 🔴 −6.8 | 🔴 −6.4 | 🔴 −4.9 | 🔴 −2.9 | 🔴 −2.0 | – | ⚪ 0.0 | ⚪ +0.6 |
| 8 | `exact_key_entity_resolver` ✗ | 79.8 | 🔴 −8.8 | 🔴 −6.8 | 🔴 −6.4 | 🔴 −4.9 | 🔴 −2.9 | 🔴 −2.0 | ⚪ 0.0 | – | ⚪ +0.6 |
| 9 | `records_left_alone` | 79.3 | 🔴 −9.4 | 🔴 −7.3 | 🔴 −7.0 | 🔴 −5.5 | 🔴 −3.4 | 🔴 −2.5 | ⚪ −0.6 | ⚪ −0.6 | – |

<details><summary>The tests behind it: 36 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `probabilistic_from_half` | `rapidfuzz_resolver` | 2.0 | [1.2, 2.9] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `embedding_resolver` | 2.4 | [1.3, 3.5] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `probabilistic_100_answers` | 3.9 | [3.0, 4.9] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `cross_encoder_resolver` | 5.9 | [4.9, 7.0] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `probabilistic_resolver` | 6.8 | [5.8, 7.9] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `normalized_string_resolver` | 8.8 | [7.8, 9.9] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `exact_key_entity_resolver` | 8.8 | [7.8, 9.9] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `records_left_alone` | 9.4 | [8.2, 10.5] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `embedding_resolver` | 0.4 | [−0.6, 1.3] | 0.8951 | ⚪ no real difference |
| `rapidfuzz_resolver` | `probabilistic_100_answers` | 1.9 | [1.0, 2.8] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 3.9 | [3.0, 4.8] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `probabilistic_resolver` | 4.8 | [3.8, 5.8] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 6.8 | [5.8, 7.7] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 6.8 | [5.8, 7.7] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `records_left_alone` | 7.3 | [6.3, 8.4] | 0.0036 | 🟢 better |
| `embedding_resolver` | `probabilistic_100_answers` | 1.5 | [0.5, 2.5] | 0.0144 | 🟢 better |
| `embedding_resolver` | `cross_encoder_resolver` | 3.5 | [2.5, 4.5] | 0.0036 | 🟢 better |
| `embedding_resolver` | `probabilistic_resolver` | 4.4 | [3.5, 5.4] | 0.0036 | 🟢 better |
| `embedding_resolver` | `normalized_string_resolver` | 6.4 | [5.4, 7.4] | 0.0036 | 🟢 better |
| `embedding_resolver` | `exact_key_entity_resolver` | 6.4 | [5.4, 7.4] | 0.0036 | 🟢 better |
| `embedding_resolver` | `records_left_alone` | 7.0 | [6.0, 8.0] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `cross_encoder_resolver` | 2.0 | [1.1, 2.9] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `probabilistic_resolver` | 2.9 | [2.3, 3.6] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `normalized_string_resolver` | 4.9 | [4.1, 5.7] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `exact_key_entity_resolver` | 4.9 | [4.1, 5.7] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `records_left_alone` | 5.5 | [4.6, 6.3] | 0.0036 | 🟢 better |
| `cross_encoder_resolver` | `probabilistic_resolver` | 0.9 | [0.1, 1.7] | 0.1910 | ⚪ no real difference |
| `cross_encoder_resolver` | `normalized_string_resolver` | 2.9 | [2.2, 3.6] | 0.0036 | 🟢 better |
| `cross_encoder_resolver` | `exact_key_entity_resolver` | 2.9 | [2.2, 3.6] | 0.0036 | 🟢 better |
| `cross_encoder_resolver` | `records_left_alone` | 3.4 | [2.6, 4.3] | 0.0036 | 🟢 better |
| `probabilistic_resolver` | `normalized_string_resolver` | 2.0 | [1.3, 2.6] | 0.0036 | 🟢 better |
| `probabilistic_resolver` | `exact_key_entity_resolver` | 2.0 | [1.3, 2.6] | 0.0036 | 🟢 better |
| `probabilistic_resolver` | `records_left_alone` | 2.5 | [1.9, 3.2] | 0.0036 | 🟢 better |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 0.0 | [−0.0, 0.1] | 1.0000 | ⚪ no real difference |
| `normalized_string_resolver` | `records_left_alone` | 0.6 | [0.0, 1.1] | 0.1910 | ⚪ no real difference |
| `exact_key_entity_resolver` | `records_left_alone` | 0.6 | [0.0, 1.1] | 0.1910 | ⚪ no real difference |

</details>

**Decision (only one).** records_left_alone is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver, probabilistic_from_half, probabilistic_100_answers could not be named, because over_merge_rate is not surely below 0.01.

## dblp_acm

1,000 entities from dblp_acm v2, test split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `records_left_alone` (control) | 68.8 | [68.4, 69.3] | 100.0 | 52.5 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 0.4] | 0 | 0.0138 |
| `exact_key_entity_resolver` | 96.7 | [96.1, 97.2] | 98.6 | 94.8 | 89.7 | 90.3 | 89.1 | 2.9 | [2.0, 4.1] ✗ | 0 | 0.0586 |
| `normalized_string_resolver` | 97.1 | [96.6, 97.6] | 98.5 | 95.7 | 90.5 | 90.1 | 91.0 | 3.1 | [2.2, 4.4] ✗ | 0 | 0.0599 |
| `rapidfuzz_resolver` | 99.5 | [99.3, 99.7] | 100.0 | 99.0 | 98.9 | 100.0 | 97.9 | 0.0 | [0.0, 0.4] | 0 | 0.453 |
| `embedding_resolver` | 97.6 | [97.1, 98.1] | 100.0 | 95.3 | 94.8 | 100.0 | 90.1 | 0.0 | [0.0, 0.4] | 0 | 1.01 |
| `cross_encoder_resolver` | 99.2 | [98.9, 99.4] | 100.0 | 98.4 | 98.3 | 100.0 | 96.6 | 0.0 | [0.0, 0.4] | 0 | 9.25 |
| `probabilistic_resolver` | 99.8 | [99.7, 99.9] | 100.0 | 99.6 | 99.6 | 100.0 | 99.2 | 0.0 | [0.0, 0.4] | 0 | 0.518 |
| `probabilistic_from_half` | 99.9 | [99.8, 100.0] | 100.0 | 99.8 | 99.8 | 100.0 | 99.6 | 0.0 | [0.0, 0.4] | 0 | 0.501 |
| `probabilistic_100_answers` | 100.0 | [100.0, 100.0] | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 | [0.0, 0.4] | 0 | 1.1 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 | vs 8 | vs 9 |
|---:|---|---:|---|---|---|---|---|---|---|---|---|
| 1 | `probabilistic_100_answers` | 100.0 | – | ⚪ +0.1 | ⚪ +0.2 | 🟢 +0.5 | 🟢 +0.8 | 🟢 +2.4 | 🟢 +2.9 | 🟢 +3.3 | 🟢 +31.2 |
| 2 | `probabilistic_from_half` | 99.9 | ⚪ −0.1 | – | ⚪ +0.1 | 🟢 +0.4 | 🟢 +0.7 | 🟢 +2.3 | 🟢 +2.8 | 🟢 +3.2 | 🟢 +31.0 |
| 3 | `probabilistic_resolver` | 99.8 | ⚪ −0.2 | ⚪ −0.1 | – | ⚪ +0.3 | 🟢 +0.6 | 🟢 +2.2 | 🟢 +2.7 | 🟢 +3.1 | 🟢 +31.0 |
| 4 | `rapidfuzz_resolver` | 99.5 | 🔴 −0.5 | 🔴 −0.4 | ⚪ −0.3 | – | ⚪ +0.3 | 🟢 +1.9 | 🟢 +2.4 | 🟢 +2.8 | 🟢 +30.7 |
| 5 | `cross_encoder_resolver` | 99.2 | 🔴 −0.8 | 🔴 −0.7 | 🔴 −0.6 | ⚪ −0.3 | – | 🟢 +1.6 | 🟢 +2.1 | 🟢 +2.5 | 🟢 +30.3 |
| 6 | `embedding_resolver` | 97.6 | 🔴 −2.4 | 🔴 −2.3 | 🔴 −2.2 | 🔴 −1.9 | 🔴 −1.6 | – | ⚪ +0.5 | 🟢 +0.9 | 🟢 +28.7 |
| 7 | `normalized_string_resolver` ✗ | 97.1 | 🔴 −2.9 | 🔴 −2.8 | 🔴 −2.7 | 🔴 −2.4 | 🔴 −2.1 | ⚪ −0.5 | – | 🟢 +0.4 | 🟢 +28.3 |
| 8 | `exact_key_entity_resolver` ✗ | 96.7 | 🔴 −3.3 | 🔴 −3.2 | 🔴 −3.1 | 🔴 −2.8 | 🔴 −2.5 | 🔴 −0.9 | 🔴 −0.4 | – | 🟢 +27.8 |
| 9 | `records_left_alone` | 68.8 | 🔴 −31.2 | 🔴 −31.0 | 🔴 −31.0 | 🔴 −30.7 | 🔴 −30.3 | 🔴 −28.7 | 🔴 −28.3 | 🔴 −27.8 | – |

<details><summary>The tests behind it: 36 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `probabilistic_100_answers` | `probabilistic_from_half` | 0.1 | [0.0, 0.2] | 0.3879 | ⚪ no real difference |
| `probabilistic_100_answers` | `probabilistic_resolver` | 0.2 | [0.1, 0.3] | 0.0810 | ⚪ no real difference |
| `probabilistic_100_answers` | `rapidfuzz_resolver` | 0.5 | [0.3, 0.7] | 0.0036 | 🟢 better, but inside the margin |
| `probabilistic_100_answers` | `cross_encoder_resolver` | 0.8 | [0.6, 1.1] | 0.0036 | 🟢 better, but inside the margin |
| `probabilistic_100_answers` | `embedding_resolver` | 2.4 | [1.9, 2.9] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `normalized_string_resolver` | 2.9 | [2.4, 3.4] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `exact_key_entity_resolver` | 3.3 | [2.8, 3.9] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `records_left_alone` | 31.2 | [30.7, 31.6] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `probabilistic_resolver` | 0.1 | [−0.0, 0.2] | 0.3879 | ⚪ no real difference |
| `probabilistic_from_half` | `rapidfuzz_resolver` | 0.4 | [0.2, 0.6] | 0.0036 | 🟢 better, but inside the margin |
| `probabilistic_from_half` | `cross_encoder_resolver` | 0.7 | [0.4, 1.0] | 0.0036 | 🟢 better, but inside the margin |
| `probabilistic_from_half` | `embedding_resolver` | 2.3 | [1.8, 2.8] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `normalized_string_resolver` | 2.8 | [2.3, 3.3] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `exact_key_entity_resolver` | 3.2 | [2.7, 3.8] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `records_left_alone` | 31.0 | [30.6, 31.5] | 0.0036 | 🟢 better |
| `probabilistic_resolver` | `rapidfuzz_resolver` | 0.3 | [0.1, 0.6] | 0.0672 | ⚪ no real difference |
| `probabilistic_resolver` | `cross_encoder_resolver` | 0.6 | [0.4, 0.9] | 0.0036 | 🟢 better, but inside the margin |
| `probabilistic_resolver` | `embedding_resolver` | 2.2 | [1.8, 2.8] | 0.0036 | 🟢 better |
| `probabilistic_resolver` | `normalized_string_resolver` | 2.7 | [2.2, 3.2] | 0.0036 | 🟢 better |
| `probabilistic_resolver` | `exact_key_entity_resolver` | 3.1 | [2.6, 3.7] | 0.0036 | 🟢 better |
| `probabilistic_resolver` | `records_left_alone` | 31.0 | [30.5, 31.4] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 0.3 | [0.1, 0.6] | 0.0884 | ⚪ no real difference |
| `rapidfuzz_resolver` | `embedding_resolver` | 1.9 | [1.5, 2.4] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 2.4 | [1.9, 2.8] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 2.8 | [2.3, 3.3] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `records_left_alone` | 30.7 | [30.2, 31.1] | 0.0036 | 🟢 better |
| `cross_encoder_resolver` | `embedding_resolver` | 1.6 | [1.1, 2.1] | 0.0036 | 🟢 better |
| `cross_encoder_resolver` | `normalized_string_resolver` | 2.1 | [1.6, 2.5] | 0.0036 | 🟢 better |
| `cross_encoder_resolver` | `exact_key_entity_resolver` | 2.5 | [2.0, 3.0] | 0.0036 | 🟢 better |
| `cross_encoder_resolver` | `records_left_alone` | 30.3 | [29.8, 30.8] | 0.0036 | 🟢 better |
| `embedding_resolver` | `normalized_string_resolver` | 0.5 | [−0.1, 1.1] | 0.3879 | ⚪ no real difference |
| `embedding_resolver` | `exact_key_entity_resolver` | 0.9 | [0.3, 1.5] | 0.0357 | 🟢 better, but inside the margin |
| `embedding_resolver` | `records_left_alone` | 28.7 | [28.1, 29.3] | 0.0036 | 🟢 better |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 0.4 | [0.2, 0.7] | 0.0036 | 🟢 better, but inside the margin |
| `normalized_string_resolver` | `records_left_alone` | 28.3 | [27.6, 29.0] | 0.0036 | 🟢 better |
| `exact_key_entity_resolver` | `records_left_alone` | 27.8 | [27.1, 28.6] | 0.0036 | 🟢 better |

</details>

**Decision (equivalent).** probabilistic_resolver, probabilistic_from_half, probabilistic_100_answers are equivalent within ±0.02; the simplest, probabilistic_resolver, is named; exact_key_entity_resolver, normalized_string_resolver could not be named, because over_merge_rate is not surely below 0.01.

## dblp_scholar

1,000 entities from dblp_scholar v2, test split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `records_left_alone` (control) | 76.1 | [73.7, 78.5] | 100.0 | 61.5 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 0.4] | 0 | 0.0437 |
| `exact_key_entity_resolver` | 86.7 | [84.6, 88.7] | 98.6 | 77.3 | 42.3 | 90.3 | 27.6 | 3.4 | [2.4, 4.7] ✗ | 0 | 0.0284 |
| `normalized_string_resolver` | 88.0 | [85.9, 89.9] | 98.5 | 79.5 | 47.3 | 91.2 | 31.9 | 3.8 | [2.8, 5.2] ✗ | 0 | 0.0296 |
| `rapidfuzz_resolver` | 95.5 | [94.4, 96.4] | 96.5 | 94.5 | 84.6 | 92.0 | 78.3 | 9.2 | [7.6, 11.2] ✗ | 0 | 0.307 |
| `embedding_resolver` | 93.1 | [91.9, 94.3] | 98.1 | 88.7 | 76.1 | 95.3 | 63.3 | 5.5 | [4.2, 7.1] ✗ | 0 | 0.725 |
| `cross_encoder_resolver` | 91.3 | [89.8, 92.7] | 96.7 | 86.5 | 65.7 | 88.8 | 52.1 | 8.3 | [6.7, 10.2] ✗ | 0 | 14.9 |
| `probabilistic_resolver` | 97.0 | [96.2, 97.7] | 99.0 | 95.1 | 90.2 | 97.2 | 84.1 | 2.4 | [1.6, 3.5] ✗ | 0 | 0.401 |
| `probabilistic_from_half` | 97.8 | [97.2, 98.4] | 98.4 | 97.3 | 94.2 | 96.1 | 92.3 | 3.8 | [2.8, 5.2] ✗ | 0 | 0.401 |
| `probabilistic_100_answers` | 97.6 | [96.9, 98.2] | 99.0 | 96.3 | 92.1 | 97.2 | 87.5 | 2.4 | [1.6, 3.5] ✗ | 0 | 0.794 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 | vs 8 | vs 9 |
|---:|---|---:|---|---|---|---|---|---|---|---|---|
| 1 | `probabilistic_from_half` ✗ | 97.8 | – | ⚪ +0.2 | 🟢 +0.8 | 🟢 +2.3 | 🟢 +4.7 | 🟢 +6.5 | 🟢 +9.8 | 🟢 +11.1 | 🟢 +21.7 |
| 2 | `probabilistic_100_answers` ✗ | 97.6 | ⚪ −0.2 | – | 🟢 +0.6 | 🟢 +2.1 | 🟢 +4.5 | 🟢 +6.3 | 🟢 +9.6 | 🟢 +10.9 | 🟢 +21.5 |
| 3 | `probabilistic_resolver` ✗ | 97.0 | 🔴 −0.8 | 🔴 −0.6 | – | 🟢 +1.5 | 🟢 +3.9 | 🟢 +5.7 | 🟢 +9.0 | 🟢 +10.3 | 🟢 +20.9 |
| 4 | `rapidfuzz_resolver` ✗ | 95.5 | 🔴 −2.3 | 🔴 −2.1 | 🔴 −1.5 | – | 🟢 +2.3 | 🟢 +4.2 | 🟢 +7.5 | 🟢 +8.8 | 🟢 +19.3 |
| 5 | `embedding_resolver` ✗ | 93.1 | 🔴 −4.7 | 🔴 −4.5 | 🔴 −3.9 | 🔴 −2.3 | – | 🟢 +1.8 | 🟢 +5.2 | 🟢 +6.4 | 🟢 +17.0 |
| 6 | `cross_encoder_resolver` ✗ | 91.3 | 🔴 −6.5 | 🔴 −6.3 | 🔴 −5.7 | 🔴 −4.2 | 🔴 −1.8 | – | 🟢 +3.3 | 🟢 +4.6 | 🟢 +15.2 |
| 7 | `normalized_string_resolver` ✗ | 88.0 | 🔴 −9.8 | 🔴 −9.6 | 🔴 −9.0 | 🔴 −7.5 | 🔴 −5.2 | 🔴 −3.3 | – | 🟢 +1.3 | 🟢 +11.8 |
| 8 | `exact_key_entity_resolver` ✗ | 86.7 | 🔴 −11.1 | 🔴 −10.9 | 🔴 −10.3 | 🔴 −8.8 | 🔴 −6.4 | 🔴 −4.6 | 🔴 −1.3 | – | 🟢 +10.6 |
| 9 | `records_left_alone` | 76.1 | 🔴 −21.7 | 🔴 −21.5 | 🔴 −20.9 | 🔴 −19.3 | 🔴 −17.0 | 🔴 −15.2 | 🔴 −11.8 | 🔴 −10.6 | – |

<details><summary>The tests behind it: 36 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `probabilistic_from_half` | `probabilistic_100_answers` | 0.2 | [−0.3, 0.7] | 0.3775 | ⚪ no real difference |
| `probabilistic_from_half` | `probabilistic_resolver` | 0.8 | [0.3, 1.4] | 0.0046 | 🟢 better, but inside the margin |
| `probabilistic_from_half` | `rapidfuzz_resolver` | 2.3 | [1.4, 3.3] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `embedding_resolver` | 4.7 | [3.5, 5.9] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `cross_encoder_resolver` | 6.5 | [5.1, 8.0] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `normalized_string_resolver` | 9.8 | [7.9, 11.9] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `exact_key_entity_resolver` | 11.1 | [9.1, 13.2] | 0.0036 | 🟢 better |
| `probabilistic_from_half` | `records_left_alone` | 21.7 | [19.3, 24.1] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `probabilistic_resolver` | 0.6 | [0.3, 1.0] | 0.0036 | 🟢 better, but inside the margin |
| `probabilistic_100_answers` | `rapidfuzz_resolver` | 2.1 | [1.2, 3.1] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `embedding_resolver` | 4.5 | [3.4, 5.6] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `cross_encoder_resolver` | 6.3 | [5.0, 7.6] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `normalized_string_resolver` | 9.6 | [7.8, 11.5] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `exact_key_entity_resolver` | 10.9 | [9.1, 12.8] | 0.0036 | 🟢 better |
| `probabilistic_100_answers` | `records_left_alone` | 21.5 | [19.2, 23.7] | 0.0036 | 🟢 better |
| `probabilistic_resolver` | `rapidfuzz_resolver` | 1.5 | [0.6, 2.5] | 0.0036 | 🟢 better |
| `probabilistic_resolver` | `embedding_resolver` | 3.9 | [2.7, 5.0] | 0.0036 | 🟢 better |
| `probabilistic_resolver` | `cross_encoder_resolver` | 5.7 | [4.4, 7.0] | 0.0036 | 🟢 better |
| `probabilistic_resolver` | `normalized_string_resolver` | 9.0 | [7.2, 10.8] | 0.0036 | 🟢 better |
| `probabilistic_resolver` | `exact_key_entity_resolver` | 10.3 | [8.5, 12.2] | 0.0036 | 🟢 better |
| `probabilistic_resolver` | `records_left_alone` | 20.9 | [18.7, 23.0] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `embedding_resolver` | 2.3 | [1.2, 3.5] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 4.2 | [3.0, 5.3] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 7.5 | [5.8, 9.1] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 8.8 | [7.0, 10.5] | 0.0036 | 🟢 better |
| `rapidfuzz_resolver` | `records_left_alone` | 19.3 | [17.1, 21.5] | 0.0036 | 🟢 better |
| `embedding_resolver` | `cross_encoder_resolver` | 1.8 | [0.8, 2.9] | 0.0036 | 🟢 better |
| `embedding_resolver` | `normalized_string_resolver` | 5.2 | [3.7, 6.7] | 0.0036 | 🟢 better |
| `embedding_resolver` | `exact_key_entity_resolver` | 6.4 | [4.9, 8.0] | 0.0036 | 🟢 better |
| `embedding_resolver` | `records_left_alone` | 17.0 | [15.1, 18.9] | 0.0036 | 🟢 better |
| `cross_encoder_resolver` | `normalized_string_resolver` | 3.3 | [2.2, 4.5] | 0.0036 | 🟢 better |
| `cross_encoder_resolver` | `exact_key_entity_resolver` | 4.6 | [3.4, 5.8] | 0.0036 | 🟢 better |
| `cross_encoder_resolver` | `records_left_alone` | 15.2 | [13.5, 16.8] | 0.0036 | 🟢 better |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 1.3 | [0.8, 1.8] | 0.0036 | 🟢 better, but inside the margin |
| `normalized_string_resolver` | `records_left_alone` | 11.8 | [10.6, 13.1] | 0.0036 | 🟢 better |
| `exact_key_entity_resolver` | `records_left_alone` | 10.6 | [9.4, 11.7] | 0.0036 | 🟢 better |

</details>

**Decision (only one).** records_left_alone is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver, probabilistic_from_half, probabilistic_100_answers could not be named, because over_merge_rate is not surely below 0.01.

## How it was run

Rule: For each dataset, only resolvers whose over-merge rate (the share of true entities with a record that was joined to another entity's) has an upper 95% bound below 1% can be named. Of those, the one with the highest B³ F1 is named if its paired difference to every other is significant after Holm correction. If every one it does not beat is equivalent to it (the whole 95% interval of the difference inside ±2 points), the simplest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size".

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `records_left_alone` | `records_left_alone` | none | 0.0 |
| `exact_key_entity_resolver` | `exact_key_entity_resolver` | none | 0.003 |
| `normalized_string_resolver` | `normalized_string_resolver` | none | 0.002 |
| `rapidfuzz_resolver` | `rapidfuzz_resolver` | none | 0.002 |
| `embedding_resolver` | `embedding_resolver` | `sentence-transformers/all-MiniLM-L6-v2@c9745ed1d9` | 2.756 |
| `cross_encoder_resolver` | `cross_encoder_resolver` | `cross-encoder/stsb-roberta-base@d576534b67` | 0.003 |
| `probabilistic_resolver` | `probabilistic_resolver` | none | 0.003 |
| `probabilistic_from_half` | `probabilistic_resolver` | none | 0.003 |
| `probabilistic_100_answers` | `probabilistic_resolver` | none | 0.003 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `4fa8f7c6bb39`; 53.646 s in all, peak memory 1324.3 MB. `run.json` has the full record.

## Limits

- A sample of each dataset is resolved, not the whole. With fewer records there are fewer look-alikes, so every over-merge rate here is lower than it would be on all of them.
- The true matches are the labelled candidate pairs of the DeepMatcher copies. Two records of one thing that nobody paired count as different.
- Joined entities are not independent, because one wrong merge involves at least two of them. The intervals treat each entity as independent, so they are somewhat too narrow.
- The thresholds, the rule about numbers and the grouping were chosen on the development split of these same four datasets. On another kind of record a resolver may do worse.
- The 100 answers come from the labels, so they are never wrong. A person makes mistakes, and where the labels miss a pair the answer here is a wrong no.
- alias_table_resolver is left out, because these datasets come with no aliases. The linkers to Wikidata and DBpedia are another question.
- With the 250 entities of the development split no resolver can meet the 1% limit, even one that never joins two entities (its upper bound is 1.5%). The test split is large enough.

<!-- pager -->

---

↑ [🏁 Benchmark runs: e1_matching](../README.md)

<!-- /pager -->
