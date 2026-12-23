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

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `records_left_alone` − `exact_key_entity_resolver` | -0.4 | [-0.9, 0.0] | 0.5037 | 1.0000 | no | yes |
| `records_left_alone` − `normalized_string_resolver` | -0.4 | [-0.9, 0.0] | 0.5037 | 1.0000 | no | yes |
| `records_left_alone` − `rapidfuzz_resolver` | -6.2 | [-8.0, -4.4] | 0.0001 | 0.0021 | yes | no |
| `records_left_alone` − `embedding_resolver` | -1.9 | [-3.1, -0.7] | 0.0021 | 0.0210 | yes | no |
| `records_left_alone` − `cross_encoder_resolver` | -10.8 | [-12.8, -8.8] | 0.0001 | 0.0021 | yes | no |
| `records_left_alone` − `probabilistic_resolver` | -0.9 | [-1.8, -0.2] | 0.0612 | 0.4284 | no | yes |
| `exact_key_entity_resolver` − `normalized_string_resolver` | 0.0 | [0.0, 0.0] | 1.0000 | 1.0000 | no | yes |
| `exact_key_entity_resolver` − `rapidfuzz_resolver` | -5.8 | [-7.6, -4.1] | 0.0001 | 0.0021 | yes | no |
| `exact_key_entity_resolver` − `embedding_resolver` | -1.5 | [-2.7, -0.3] | 0.0152 | 0.1368 | no | no |
| `exact_key_entity_resolver` − `cross_encoder_resolver` | -10.4 | [-12.5, -8.4] | 0.0001 | 0.0021 | yes | no |
| `exact_key_entity_resolver` − `probabilistic_resolver` | -0.5 | [-1.2, 0.0] | 0.2472 | 1.0000 | no | yes |
| `normalized_string_resolver` − `rapidfuzz_resolver` | -5.8 | [-7.6, -4.1] | 0.0001 | 0.0021 | yes | no |
| `normalized_string_resolver` − `embedding_resolver` | -1.5 | [-2.7, -0.3] | 0.0152 | 0.1368 | no | no |
| `normalized_string_resolver` − `cross_encoder_resolver` | -10.4 | [-12.5, -8.4] | 0.0001 | 0.0021 | yes | no |
| `normalized_string_resolver` − `probabilistic_resolver` | -0.5 | [-1.2, 0.0] | 0.2472 | 1.0000 | no | yes |
| `rapidfuzz_resolver` − `embedding_resolver` | 4.3 | [2.3, 6.3] | 0.0001 | 0.0021 | yes | no |
| `rapidfuzz_resolver` − `cross_encoder_resolver` | -4.6 | [-6.7, -2.5] | 0.0001 | 0.0021 | yes | no |
| `rapidfuzz_resolver` − `probabilistic_resolver` | 5.3 | [3.6, 7.1] | 0.0001 | 0.0021 | yes | no |
| `embedding_resolver` − `cross_encoder_resolver` | -8.9 | [-11.1, -6.7] | 0.0001 | 0.0021 | yes | no |
| `embedding_resolver` − `probabilistic_resolver` | 1.0 | [-0.4, 2.3] | 0.1619 | 0.9713 | no | no |
| `cross_encoder_resolver` − `probabilistic_resolver` | 9.9 | [7.9, 11.9] | 0.0001 | 0.0021 | yes | no |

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

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `records_left_alone` − `exact_key_entity_resolver` | -1.1 | [-2.0, -0.4] | 0.0074 | 0.0296 | yes | yes |
| `records_left_alone` − `normalized_string_resolver` | -1.4 | [-2.4, -0.6] | 0.0015 | 0.0105 | yes | no |
| `records_left_alone` − `rapidfuzz_resolver` | -8.6 | [-10.7, -6.4] | 0.0001 | 0.0021 | yes | no |
| `records_left_alone` − `embedding_resolver` | -8.8 | [-11.1, -6.4] | 0.0001 | 0.0021 | yes | no |
| `records_left_alone` − `cross_encoder_resolver` | -3.4 | [-4.9, -1.9] | 0.0001 | 0.0021 | yes | no |
| `records_left_alone` − `probabilistic_resolver` | -4.7 | [-6.8, -2.9] | 0.0001 | 0.0021 | yes | no |
| `exact_key_entity_resolver` − `normalized_string_resolver` | -0.3 | [-0.8, 0.0] | 0.4945 | 0.9889 | no | yes |
| `exact_key_entity_resolver` − `rapidfuzz_resolver` | -7.4 | [-9.4, -5.4] | 0.0001 | 0.0021 | yes | no |
| `exact_key_entity_resolver` − `embedding_resolver` | -7.6 | [-9.7, -5.5] | 0.0001 | 0.0021 | yes | no |
| `exact_key_entity_resolver` − `cross_encoder_resolver` | -2.3 | [-3.7, -0.9] | 0.0018 | 0.0108 | yes | no |
| `exact_key_entity_resolver` − `probabilistic_resolver` | -3.6 | [-5.5, -1.8] | 0.0001 | 0.0021 | yes | no |
| `normalized_string_resolver` − `rapidfuzz_resolver` | -7.1 | [-9.1, -5.1] | 0.0001 | 0.0021 | yes | no |
| `normalized_string_resolver` − `embedding_resolver` | -7.3 | [-9.5, -5.2] | 0.0001 | 0.0021 | yes | no |
| `normalized_string_resolver` − `cross_encoder_resolver` | -1.9 | [-3.3, -0.6] | 0.0048 | 0.0240 | yes | no |
| `normalized_string_resolver` − `probabilistic_resolver` | -3.3 | [-5.3, -1.5] | 0.0004 | 0.0040 | yes | no |
| `rapidfuzz_resolver` − `embedding_resolver` | -0.2 | [-2.2, 1.8] | 0.8498 | 0.9889 | no | no |
| `rapidfuzz_resolver` − `cross_encoder_resolver` | 5.2 | [3.2, 7.1] | 0.0001 | 0.0021 | yes | no |
| `rapidfuzz_resolver` − `probabilistic_resolver` | 3.8 | [1.6, 6.0] | 0.0006 | 0.0054 | yes | no |
| `embedding_resolver` − `cross_encoder_resolver` | 5.4 | [3.0, 7.7] | 0.0001 | 0.0021 | yes | no |
| `embedding_resolver` − `probabilistic_resolver` | 4.0 | [1.6, 6.3] | 0.0010 | 0.0080 | yes | no |
| `cross_encoder_resolver` − `probabilistic_resolver` | -1.4 | [-3.6, 0.6] | 0.2343 | 0.7028 | no | no |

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

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `records_left_alone` − `exact_key_entity_resolver` | -27.5 | [-28.9, -26.0] | 0.0001 | 0.0021 | yes | no |
| `records_left_alone` − `normalized_string_resolver` | -28.6 | [-29.9, -27.2] | 0.0001 | 0.0021 | yes | no |
| `records_left_alone` − `rapidfuzz_resolver` | -30.0 | [-31.1, -28.7] | 0.0001 | 0.0021 | yes | no |
| `records_left_alone` − `embedding_resolver` | -27.5 | [-28.9, -26.0] | 0.0001 | 0.0021 | yes | no |
| `records_left_alone` − `cross_encoder_resolver` | -29.4 | [-30.7, -28.1] | 0.0001 | 0.0021 | yes | no |
| `records_left_alone` − `probabilistic_resolver` | -30.6 | [-31.5, -29.6] | 0.0001 | 0.0021 | yes | no |
| `exact_key_entity_resolver` − `normalized_string_resolver` | -1.1 | [-1.8, -0.4] | 0.0028 | 0.0168 | yes | yes |
| `exact_key_entity_resolver` − `rapidfuzz_resolver` | -2.5 | [-3.5, -1.5] | 0.0001 | 0.0021 | yes | no |
| `exact_key_entity_resolver` − `embedding_resolver` | -0.0 | [-1.4, 1.4] | 0.9971 | 0.9971 | no | yes |
| `exact_key_entity_resolver` − `cross_encoder_resolver` | -1.9 | [-2.9, -1.0] | 0.0001 | 0.0021 | yes | no |
| `exact_key_entity_resolver` − `probabilistic_resolver` | -3.1 | [-4.3, -2.0] | 0.0001 | 0.0021 | yes | no |
| `normalized_string_resolver` − `rapidfuzz_resolver` | -1.4 | [-2.2, -0.6] | 0.0002 | 0.0021 | yes | no |
| `normalized_string_resolver` − `embedding_resolver` | 1.1 | [-0.1, 2.3] | 0.0766 | 0.2298 | no | no |
| `normalized_string_resolver` − `cross_encoder_resolver` | -0.8 | [-1.5, -0.2] | 0.0083 | 0.0415 | yes | yes |
| `normalized_string_resolver` − `probabilistic_resolver` | -2.0 | [-3.0, -1.1] | 0.0001 | 0.0021 | yes | no |
| `rapidfuzz_resolver` − `embedding_resolver` | 2.5 | [1.4, 3.6] | 0.0002 | 0.0021 | yes | no |
| `rapidfuzz_resolver` − `cross_encoder_resolver` | 0.5 | [-0.0, 1.2] | 0.0786 | 0.2298 | no | yes |
| `rapidfuzz_resolver` − `probabilistic_resolver` | -0.6 | [-1.2, -0.1] | 0.0105 | 0.0420 | yes | yes |
| `embedding_resolver` − `cross_encoder_resolver` | -1.9 | [-3.1, -0.8] | 0.0007 | 0.0056 | yes | no |
| `embedding_resolver` − `probabilistic_resolver` | -3.1 | [-4.2, -2.1] | 0.0001 | 0.0021 | yes | no |
| `cross_encoder_resolver` − `probabilistic_resolver` | -1.2 | [-2.0, -0.4] | 0.0020 | 0.0140 | yes | no |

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

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `records_left_alone` − `exact_key_entity_resolver` | -9.6 | [-11.6, -7.7] | 0.0001 | 0.0021 | yes | no |
| `records_left_alone` − `normalized_string_resolver` | -10.7 | [-12.8, -8.6] | 0.0001 | 0.0021 | yes | no |
| `records_left_alone` − `rapidfuzz_resolver` | -22.1 | [-27.1, -17.0] | 0.0001 | 0.0021 | yes | no |
| `records_left_alone` − `embedding_resolver` | -19.1 | [-23.0, -15.0] | 0.0001 | 0.0021 | yes | no |
| `records_left_alone` − `cross_encoder_resolver` | -17.0 | [-20.3, -13.5] | 0.0001 | 0.0021 | yes | no |
| `records_left_alone` − `probabilistic_resolver` | -22.7 | [-27.7, -17.6] | 0.0001 | 0.0021 | yes | no |
| `exact_key_entity_resolver` − `normalized_string_resolver` | -1.1 | [-2.0, -0.4] | 0.0171 | 0.0684 | no | yes |
| `exact_key_entity_resolver` − `rapidfuzz_resolver` | -12.5 | [-16.8, -8.3] | 0.0001 | 0.0021 | yes | no |
| `exact_key_entity_resolver` − `embedding_resolver` | -9.4 | [-12.6, -6.3] | 0.0001 | 0.0021 | yes | no |
| `exact_key_entity_resolver` − `cross_encoder_resolver` | -7.4 | [-9.9, -4.8] | 0.0001 | 0.0021 | yes | no |
| `exact_key_entity_resolver` − `probabilistic_resolver` | -13.0 | [-17.6, -8.8] | 0.0001 | 0.0021 | yes | no |
| `normalized_string_resolver` − `rapidfuzz_resolver` | -11.4 | [-15.7, -7.3] | 0.0001 | 0.0021 | yes | no |
| `normalized_string_resolver` − `embedding_resolver` | -8.3 | [-11.5, -5.2] | 0.0001 | 0.0021 | yes | no |
| `normalized_string_resolver` − `cross_encoder_resolver` | -6.3 | [-8.8, -3.8] | 0.0001 | 0.0021 | yes | no |
| `normalized_string_resolver` − `probabilistic_resolver` | -11.9 | [-16.5, -7.7] | 0.0001 | 0.0021 | yes | no |
| `rapidfuzz_resolver` − `embedding_resolver` | 3.0 | [0.5, 5.9] | 0.0241 | 0.0723 | no | no |
| `rapidfuzz_resolver` − `cross_encoder_resolver` | 5.1 | [2.2, 8.4] | 0.0001 | 0.0021 | yes | no |
| `rapidfuzz_resolver` − `probabilistic_resolver` | -0.6 | [-2.7, 1.4] | 0.6225 | 0.6225 | no | no |
| `embedding_resolver` − `cross_encoder_resolver` | 2.1 | [-0.3, 4.5] | 0.0953 | 0.1906 | no | no |
| `embedding_resolver` − `probabilistic_resolver` | -3.6 | [-6.4, -1.1] | 0.0051 | 0.0255 | yes | no |
| `cross_encoder_resolver` − `probabilistic_resolver` | -5.7 | [-8.9, -2.6] | 0.0004 | 0.0024 | yes | no |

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
