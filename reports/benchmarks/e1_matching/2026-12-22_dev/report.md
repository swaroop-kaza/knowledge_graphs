<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# e1_matching v1: dev run of 2026-12-22

Which resolver finds the records of two sources that are the same product or paper, without joining different ones, as the resolvers exist today with their default settings?

Metric: B³ F1, higher is better, with 95% intervals (10,000 resamples of one entity). Margin ±2.0 points; α = 0.05 after Holm, within each group.

Only a technique whose whole interval of over merge rate is below 1.0 points can be named; ✗ marks the others.

## abt_buy

250 entities from abt_buy v1, dev split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `exact_key_entity_resolver` (control) | 68.1 | [67.2, 69.1] | 100.0 | 51.6 | 1.6 | 100.0 | 0.8 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.0071 |
| `normalized_string_resolver` | 68.1 | [67.2, 69.1] | 100.0 | 51.6 | 1.6 | 100.0 | 0.8 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.009 |
| `rapidfuzz_resolver` | 73.3 | [71.4, 75.2] | 93.8 | 60.1 | 26.9 | 49.5 | 18.5 | 14.8 | [10.9, 19.7] ✗ | 0 | 1.03 |
| `embedding_resolver` | 67.3 | [65.8, 68.8] | 82.8 | 56.7 | 12.2 | 13.0 | 11.5 | 36.4 | [30.7, 42.5] ✗ | 0 | 8.73 |
| `cross_encoder_resolver` | 67.8 | [66.9, 68.6] | 100.0 | 51.2 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 1.5] ✗ | 0 | 28 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `rapidfuzz_resolver` ✗ | 73.3 | – | 🟢 +5.2 | 🟢 +5.2 | 🟢 +5.5 | 🟢 +5.9 |
| 2 | `exact_key_entity_resolver` ✗ | 68.1 | 🔴 −5.2 | – | ⚪ 0.0 | ⚪ +0.4 | 🟡 +0.8 |
| 3 | `normalized_string_resolver` ✗ | 68.1 | 🔴 −5.2 | ⚪ 0.0 | – | ⚪ +0.4 | 🟡 +0.8 |
| 4 | `cross_encoder_resolver` ✗ | 67.8 | 🔴 −5.5 | ⚪ −0.4 | ⚪ −0.4 | – | ⚪ +0.4 |
| 5 | `embedding_resolver` ✗ | 67.3 | 🔴 −5.9 | 🟡 −0.8 | 🟡 −0.8 | ⚪ −0.4 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 5.2 | [3.3, 7.0] | 0.0010 | 🟢 better |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 5.2 | [3.3, 7.0] | 0.0010 | 🟢 better |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 5.5 | [3.6, 7.4] | 0.0010 | 🟢 better |
| `rapidfuzz_resolver` | `embedding_resolver` | 5.9 | [3.8, 8.2] | 0.0010 | 🟢 better |
| `exact_key_entity_resolver` | `normalized_string_resolver` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `exact_key_entity_resolver` | `cross_encoder_resolver` | 0.4 | [0.0, 0.9] | 1.0000 | ⚪ no real difference |
| `exact_key_entity_resolver` | `embedding_resolver` | 0.8 | [−0.7, 2.4] | 1.0000 | 🟡 too close to call |
| `normalized_string_resolver` | `cross_encoder_resolver` | 0.4 | [0.0, 0.9] | 1.0000 | ⚪ no real difference |
| `normalized_string_resolver` | `embedding_resolver` | 0.8 | [−0.7, 2.4] | 1.0000 | 🟡 too close to call |
| `cross_encoder_resolver` | `embedding_resolver` | 0.4 | [−1.1, 1.9] | 1.0000 | ⚪ no real difference |

</details>

**Decision (none within limit).** no technique may be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver could not be named, because over_merge_rate is not surely below 0.01.

## amazon_google

250 entities from amazon_google v1, dev split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `exact_key_entity_resolver` (control) | 80.6 | [78.2, 83.2] | 100.0 | 67.5 | 11.8 | 100.0 | 6.3 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.0055 |
| `normalized_string_resolver` | 80.9 | [78.5, 83.5] | 100.0 | 68.0 | 14.0 | 100.0 | 7.5 | 0.0 | [0.0, 1.5] ✗ | 0 | 0.0067 |
| `rapidfuzz_resolver` | 88.1 | [85.8, 90.3] | 96.9 | 80.7 | 56.2 | 77.8 | 44.0 | 5.2 | [3.1, 8.7] ✗ | 0 | 0.592 |
| `embedding_resolver` | 87.3 | [84.9, 89.6] | 93.8 | 81.6 | 52.4 | 59.1 | 47.2 | 11.2 | [7.9, 15.7] ✗ | 0 | 5.26 |
| `cross_encoder_resolver` | 79.5 | [76.8, 82.2] | 100.0 | 66.0 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 1.5] ✗ | 0 | 9.03 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `rapidfuzz_resolver` ✗ | 88.1 | – | 🟡 +0.8 | 🟢 +7.2 | 🟢 +7.5 | 🟢 +8.6 |
| 2 | `embedding_resolver` ✗ | 87.3 | 🟡 −0.8 | – | 🟢 +6.3 | 🟢 +6.7 | 🟢 +7.8 |
| 3 | `normalized_string_resolver` ✗ | 80.9 | 🔴 −7.2 | 🔴 −6.3 | – | ⚪ +0.3 | 🟢 +1.4 |
| 4 | `exact_key_entity_resolver` ✗ | 80.6 | 🔴 −7.5 | 🔴 −6.7 | ⚪ −0.3 | – | 🟢 +1.1 |
| 5 | `cross_encoder_resolver` ✗ | 79.5 | 🔴 −8.6 | 🔴 −7.8 | 🔴 −1.4 | 🔴 −1.1 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `rapidfuzz_resolver` | `embedding_resolver` | 0.8 | [−1.2, 2.8] | 0.8603 | 🟡 too close to call |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 7.2 | [5.1, 9.2] | 0.0010 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 7.5 | [5.4, 9.5] | 0.0010 | 🟢 better |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 8.6 | [6.3, 10.8] | 0.0010 | 🟢 better |
| `embedding_resolver` | `normalized_string_resolver` | 6.3 | [4.1, 8.6] | 0.0010 | 🟢 better |
| `embedding_resolver` | `exact_key_entity_resolver` | 6.7 | [4.4, 8.9] | 0.0010 | 🟢 better |
| `embedding_resolver` | `cross_encoder_resolver` | 7.8 | [5.3, 10.3] | 0.0010 | 🟢 better |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 0.3 | [−0.0, 0.8] | 0.8603 | ⚪ no real difference |
| `normalized_string_resolver` | `cross_encoder_resolver` | 1.4 | [0.6, 2.4] | 0.0060 | 🟢 better |
| `exact_key_entity_resolver` | `cross_encoder_resolver` | 1.1 | [0.4, 2.0] | 0.0222 | 🟢 better, but inside the margin |

</details>

**Decision (none within limit).** no technique may be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver could not be named, because over_merge_rate is not surely below 0.01.

## dblp_acm

250 entities from dblp_acm v1, dev split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `exact_key_entity_resolver` (control) | 96.7 | [95.5, 97.7] | 98.9 | 94.5 | 92.1 | 96.1 | 88.3 | 2.8 | [1.4, 5.7] ✗ | 0 | 0.0066 |
| `normalized_string_resolver` | 97.8 | [96.8, 98.6] | 98.9 | 96.6 | 94.5 | 96.3 | 92.8 | 2.8 | [1.4, 5.7] ✗ | 0 | 0.0082 |
| `rapidfuzz_resolver` | 99.2 | [98.6, 99.6] | 98.7 | 99.6 | 97.6 | 96.1 | 99.1 | 3.6 | [1.9, 6.7] ✗ | 0 | 0.921 |
| `embedding_resolver` | 96.7 | [95.5, 97.7] | 98.3 | 95.1 | 90.9 | 92.2 | 89.7 | 3.6 | [1.9, 6.7] ✗ | 0 | 7.95 |
| `cross_encoder_resolver` | 69.5 | [68.6, 70.6] | 100.0 | 53.3 | 1.8 | 100.0 | 0.9 | 0.0 | [0.0, 1.5] ✗ | 0 | 16.6 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `rapidfuzz_resolver` ✗ | 99.2 | – | 🟢 +1.4 | 🟢 +2.5 | 🟢 +2.5 | 🟢 +29.6 |
| 2 | `normalized_string_resolver` ✗ | 97.8 | 🔴 −1.4 | – | 🟡 +1.1 | 🟢 +1.1 | 🟢 +28.2 |
| 3 | `embedding_resolver` ✗ | 96.7 | 🔴 −2.5 | 🟡 −1.1 | – | ⚪ 0.0 | 🟢 +27.2 |
| 4 | `exact_key_entity_resolver` ✗ | 96.7 | 🔴 −2.5 | 🔴 −1.1 | ⚪ 0.0 | – | 🟢 +27.2 |
| 5 | `cross_encoder_resolver` ✗ | 69.5 | 🔴 −29.6 | 🔴 −28.2 | 🔴 −27.2 | 🔴 −27.2 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `rapidfuzz_resolver` | `normalized_string_resolver` | 1.4 | [0.6, 2.2] | 0.0010 | 🟢 better |
| `rapidfuzz_resolver` | `embedding_resolver` | 2.5 | [1.4, 3.6] | 0.0010 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 2.5 | [1.5, 3.5] | 0.0010 | 🟢 better |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 29.6 | [28.3, 30.8] | 0.0010 | 🟢 better |
| `normalized_string_resolver` | `embedding_resolver` | 1.1 | [−0.1, 2.3] | 0.1532 | 🟡 too close to call |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 1.1 | [0.4, 1.8] | 0.0084 | 🟢 better, but inside the margin |
| `normalized_string_resolver` | `cross_encoder_resolver` | 28.2 | [26.8, 29.6] | 0.0010 | 🟢 better |
| `embedding_resolver` | `exact_key_entity_resolver` | 0.0 | [−1.4, 1.4] | 0.9971 | ⚪ no real difference |
| `embedding_resolver` | `cross_encoder_resolver` | 27.2 | [25.6, 28.6] | 0.0010 | 🟢 better |
| `exact_key_entity_resolver` | `cross_encoder_resolver` | 27.2 | [25.6, 28.6] | 0.0010 | 🟢 better |

</details>

**Decision (none within limit).** no technique may be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver could not be named, because over_merge_rate is not surely below 0.01.

## dblp_scholar

250 entities from dblp_scholar v1, dev split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `exact_key_entity_resolver` (control) | 84.2 | [79.5, 88.5] | 99.5 | 72.9 | 35.3 | 97.9 | 21.5 | 1.6 | [0.6, 4.0] ✗ | 0 | 0.0062 |
| `normalized_string_resolver` | 85.3 | [80.6, 89.6] | 99.5 | 74.6 | 38.5 | 98.1 | 24.0 | 1.6 | [0.6, 4.0] ✗ | 0 | 0.0076 |
| `rapidfuzz_resolver` | 96.9 | [95.6, 98.2] | 97.9 | 96.0 | 92.7 | 97.0 | 88.7 | 5.6 | [3.4, 9.2] ✗ | 0 | 0.725 |
| `embedding_resolver` | 94.7 | [92.1, 96.9] | 99.5 | 90.3 | 83.3 | 99.4 | 71.7 | 1.6 | [0.6, 4.0] ✗ | 0 | 6.57 |
| `cross_encoder_resolver` | 74.9 | [69.7, 80.3] | 100.0 | 59.9 | 2.2 | 100.0 | 1.1 | 0.0 | [0.0, 1.5] ✗ | 0 | 15.6 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `rapidfuzz_resolver` ✗ | 96.9 | – | 🟡 +2.3 | 🟢 +11.7 | 🟢 +12.8 | 🟢 +22.0 |
| 2 | `embedding_resolver` ✗ | 94.7 | 🟡 −2.3 | – | 🟢 +9.4 | 🟢 +10.5 | 🟢 +19.7 |
| 3 | `normalized_string_resolver` ✗ | 85.3 | 🔴 −11.7 | 🔴 −9.4 | – | 🟢 +1.1 | 🟢 +10.3 |
| 4 | `exact_key_entity_resolver` ✗ | 84.2 | 🔴 −12.8 | 🔴 −10.5 | 🔴 −1.1 | – | 🟢 +9.2 |
| 5 | `cross_encoder_resolver` ✗ | 74.9 | 🔴 −22.0 | 🔴 −19.7 | 🔴 −10.3 | 🔴 −9.2 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `rapidfuzz_resolver` | `embedding_resolver` | 2.3 | [−0.1, 5.0] | 0.0793 | 🟡 too close to call |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 11.7 | [7.5, 16.1] | 0.0010 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 12.8 | [8.5, 17.2] | 0.0010 | 🟢 better |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 22.0 | [16.8, 27.1] | 0.0010 | 🟢 better |
| `embedding_resolver` | `normalized_string_resolver` | 9.4 | [5.7, 13.2] | 0.0010 | 🟢 better |
| `embedding_resolver` | `exact_key_entity_resolver` | 10.5 | [6.8, 14.3] | 0.0010 | 🟢 better |
| `embedding_resolver` | `cross_encoder_resolver` | 19.7 | [15.1, 24.2] | 0.0010 | 🟢 better |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 1.1 | [0.4, 2.0] | 0.0342 | 🟢 better, but inside the margin |
| `normalized_string_resolver` | `cross_encoder_resolver` | 10.3 | [8.2, 12.4] | 0.0010 | 🟢 better |
| `exact_key_entity_resolver` | `cross_encoder_resolver` | 9.2 | [7.2, 11.2] | 0.0010 | 🟢 better |

</details>

**Decision (none within limit).** no technique may be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver could not be named, because over_merge_rate is not surely below 0.01.

## How it was run

Rule: For each dataset, only resolvers whose over-merge rate (the share of true entities with a record that was joined to another entity's) has an upper 95% bound below 1% can be named. Of those, the one with the highest B³ F1 is named if its paired difference to every other is significant after Holm correction. If every one it does not beat is equivalent to it (the whole 95% interval of the difference inside ±2 points), the simplest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size".

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `exact_key_entity_resolver` | `exact_key_entity_resolver` | none | 0.003 |
| `normalized_string_resolver` | `normalized_string_resolver` | none | 0.003 |
| `rapidfuzz_resolver` | `rapidfuzz_resolver` | none | 0.013 |
| `embedding_resolver` | `embedding_resolver` | `sentence-transformers/all-MiniLM-L6-v2@c9745ed1d9` | 3.17 |
| `cross_encoder_resolver` | `cross_encoder_resolver` | `cross-encoder/stsb-roberta-base@d576534b67` | 0.221 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `f2f5874c0324` with uncommitted changes; 104.707 s in all, peak memory 1509.8 MB. `run.json` has the full record.

## Limits

- A sample of each dataset is resolved, not the whole. With fewer records there are fewer look-alikes, so every over-merge rate here is lower than it would be on all of them.
- The true matches are the labelled candidate pairs of the DeepMatcher copies. Two records of one thing that nobody paired count as different.
- Joined entities are not independent, because one wrong merge involves at least two of them. The intervals treat each entity as independent, so they are somewhat too narrow.
- Default settings; nothing was tuned, so a tuned resolver may rank differently.
- alias_table_resolver is left out, because these datasets come with no aliases. The linkers to Wikidata and DBpedia are another question.
- With the 250 entities of the development split no resolver can meet the 1% limit, even one that never joins two entities (its upper bound is 1.5%). The test split is large enough.

<!-- pager -->

---

↑ [🏁 Benchmark runs: e1_matching](../README.md)

<!-- /pager -->
