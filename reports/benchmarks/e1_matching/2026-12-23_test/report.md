<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# e1_matching v1: test run of 2026-12-23

Which resolver finds the records of two sources that are the same product or paper, without joining different ones, as the resolvers exist today with their default settings?

Metric: B³ F1, higher is better, with 95% intervals (10,000 resamples of one entity). Margin ±2.0 points; α = 0.05 after Holm, within each group.

Only a technique whose whole interval of over merge rate is below 1.0 points can be named; ✗ marks the others.

## abt_buy

800 entities from abt_buy v1, test split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `exact_key_entity_resolver` (control) | 68.2 | [67.7, 68.8] | 99.6 | 51.9 | 2.0 | 42.1 | 1.0 | 1.4 | [0.8, 2.4] ✗ | 0 | 0.0239 |
| `normalized_string_resolver` | 68.2 | [67.7, 68.8] | 99.6 | 51.9 | 2.0 | 42.1 | 1.0 | 1.4 | [0.8, 2.4] ✗ | 0 | 0.0287 |
| `rapidfuzz_resolver` | 67.8 | [66.8, 68.9] | 82.0 | 57.8 | 12.1 | 11.2 | 13.2 | 38.0 | [34.7, 41.4] ✗ | 0 | 9.87 |
| `embedding_resolver` | 61.1 | [60.0, 62.2] | 64.0 | 58.4 | 4.1 | 2.4 | 14.6 | 57.9 | [54.4, 61.3] ✗ | 0 | 84.7 |
| `cross_encoder_resolver` | 67.9 | [67.5, 68.3] | 100.0 | 51.4 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 0.5] | 0 | 41.4 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `exact_key_entity_resolver` ✗ | 68.2 | – | ⚪ 0.0 | ⚪ +0.3 | ⚪ +0.4 | 🟢 +7.1 |
| 2 | `normalized_string_resolver` ✗ | 68.2 | ⚪ 0.0 | – | ⚪ +0.3 | ⚪ +0.4 | 🟢 +7.1 |
| 3 | `cross_encoder_resolver` | 67.9 | ⚪ −0.3 | ⚪ −0.3 | – | ⚪ +0.1 | 🟢 +6.8 |
| 4 | `rapidfuzz_resolver` ✗ | 67.8 | ⚪ −0.4 | ⚪ −0.4 | ⚪ −0.1 | – | 🟢 +6.7 |
| 5 | `embedding_resolver` ✗ | 61.1 | 🔴 −7.1 | 🔴 −7.1 | 🔴 −6.8 | 🔴 −6.7 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `exact_key_entity_resolver` | `normalized_string_resolver` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `exact_key_entity_resolver` | `cross_encoder_resolver` | 0.3 | [0.1, 0.7] | 0.2118 | ⚪ no real difference |
| `exact_key_entity_resolver` | `rapidfuzz_resolver` | 0.4 | [−0.6, 1.4] | 1.0000 | ⚪ no real difference |
| `exact_key_entity_resolver` | `embedding_resolver` | 7.1 | [6.0, 8.3] | 0.0010 | 🟢 better |
| `normalized_string_resolver` | `cross_encoder_resolver` | 0.3 | [0.1, 0.7] | 0.2118 | ⚪ no real difference |
| `normalized_string_resolver` | `rapidfuzz_resolver` | 0.4 | [−0.6, 1.4] | 1.0000 | ⚪ no real difference |
| `normalized_string_resolver` | `embedding_resolver` | 7.1 | [6.0, 8.3] | 0.0010 | 🟢 better |
| `cross_encoder_resolver` | `rapidfuzz_resolver` | 0.1 | [−0.9, 1.1] | 1.0000 | ⚪ no real difference |
| `cross_encoder_resolver` | `embedding_resolver` | 6.8 | [5.7, 7.9] | 0.0010 | 🟢 better |
| `rapidfuzz_resolver` | `embedding_resolver` | 6.7 | [5.6, 7.8] | 0.0010 | 🟢 better |

</details>

**Decision (only one).** cross_encoder_resolver is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver could not be named, because over_merge_rate is not surely below 0.01.

## amazon_google

1,000 entities from amazon_google v1, test split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `exact_key_entity_resolver` (control) | 79.8 | [78.7, 81.0] | 97.6 | 67.5 | 12.2 | 50.0 | 6.9 | 6.8 | [5.4, 8.5] ✗ | 0 | 0.0515 |
| `normalized_string_resolver` | 79.8 | [78.7, 81.0] | 97.6 | 67.6 | 12.4 | 50.0 | 7.1 | 7.0 | [5.6, 8.8] ✗ | 0 | 0.0269 |
| `rapidfuzz_resolver` | 78.4 | [76.9, 79.8] | 74.5 | 82.7 | 2.3 | 1.2 | 50.3 | 36.6 | [33.7, 39.6] ✗ | 0 | 9.55 |
| `embedding_resolver` | 80.4 | [79.2, 81.6] | 78.9 | 82.0 | 27.9 | 19.5 | 49.0 | 35.1 | [32.2, 38.1] ✗ | 0 | 79.6 |
| `cross_encoder_resolver` | 79.3 | [78.0, 80.6] | 100.0 | 65.7 | 0.0 | 0.0 | 0.0 | 0.0 | [0.0, 0.4] | 0 | 18.2 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `embedding_resolver` ✗ | 80.4 | – | ⚪ +0.6 | ⚪ +0.6 | 🟡 +1.1 | 🟢 +2.0 |
| 2 | `normalized_string_resolver` ✗ | 79.8 | ⚪ −0.6 | – | ⚪ 0.0 | ⚪ +0.6 | 🟡 +1.4 |
| 3 | `exact_key_entity_resolver` ✗ | 79.8 | ⚪ −0.6 | ⚪ 0.0 | – | ⚪ +0.6 | 🟡 +1.4 |
| 4 | `cross_encoder_resolver` | 79.3 | 🟡 −1.1 | ⚪ −0.6 | ⚪ −0.6 | – | 🟡 +0.9 |
| 5 | `rapidfuzz_resolver` ✗ | 78.4 | 🔴 −2.0 | 🟡 −1.4 | 🟡 −1.4 | 🟡 −0.9 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `embedding_resolver` | `normalized_string_resolver` | 0.6 | [−0.7, 1.8] | 0.9293 | ⚪ no real difference |
| `embedding_resolver` | `exact_key_entity_resolver` | 0.6 | [−0.7, 1.8] | 0.9293 | ⚪ no real difference |
| `embedding_resolver` | `cross_encoder_resolver` | 1.1 | [−0.2, 2.4] | 0.2968 | 🟡 too close to call |
| `embedding_resolver` | `rapidfuzz_resolver` | 2.0 | [0.7, 3.4] | 0.0270 | 🟢 better |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 0.0 | [−0.0, 0.1] | 1.0000 | ⚪ no real difference |
| `normalized_string_resolver` | `cross_encoder_resolver` | 0.6 | [0.0, 1.1] | 0.2968 | ⚪ no real difference |
| `normalized_string_resolver` | `rapidfuzz_resolver` | 1.4 | [−0.0, 3.0] | 0.1503 | 🟡 too close to call |
| `exact_key_entity_resolver` | `cross_encoder_resolver` | 0.6 | [0.0, 1.1] | 0.2968 | ⚪ no real difference |
| `exact_key_entity_resolver` | `rapidfuzz_resolver` | 1.4 | [−0.0, 3.0] | 0.1503 | 🟡 too close to call |
| `cross_encoder_resolver` | `rapidfuzz_resolver` | 0.9 | [−0.6, 2.4] | 0.6203 | 🟡 too close to call |

</details>

**Decision (only one).** cross_encoder_resolver is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver could not be named, because over_merge_rate is not surely below 0.01.

## dblp_acm

1,000 entities from dblp_acm v1, test split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `exact_key_entity_resolver` (control) | 96.7 | [96.1, 97.2] | 98.6 | 94.8 | 89.7 | 90.3 | 89.1 | 2.9 | [2.0, 4.1] ✗ | 0 | 0.0279 |
| `normalized_string_resolver` | 97.1 | [96.6, 97.6] | 98.5 | 95.7 | 90.5 | 90.1 | 91.0 | 3.1 | [2.2, 4.4] ✗ | 0 | 0.0591 |
| `rapidfuzz_resolver` | 98.4 | [97.9, 98.8] | 97.2 | 99.6 | 90.3 | 83.0 | 99.1 | 5.4 | [4.2, 7.0] ✗ | 0 | 15.7 |
| `embedding_resolver` | 96.1 | [95.5, 96.7] | 96.5 | 95.6 | 86.7 | 82.9 | 90.8 | 7.4 | [5.9, 9.2] ✗ | 0 | 125 |
| `cross_encoder_resolver` | 68.9 | [68.5, 69.3] | 100.0 | 52.5 | 0.2 | 100.0 | 0.1 | 0.0 | [0.0, 0.4] | 0 | 29.3 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `rapidfuzz_resolver` ✗ | 98.4 | – | 🟢 +1.2 | 🟢 +1.7 | 🟢 +2.3 | 🟢 +29.5 |
| 2 | `normalized_string_resolver` ✗ | 97.1 | 🔴 −1.2 | – | 🟢 +0.4 | 🟢 +1.0 | 🟢 +28.2 |
| 3 | `exact_key_entity_resolver` ✗ | 96.7 | 🔴 −1.7 | 🔴 −0.4 | – | ⚪ +0.6 | 🟢 +27.8 |
| 4 | `embedding_resolver` ✗ | 96.1 | 🔴 −2.3 | 🔴 −1.0 | ⚪ −0.6 | – | 🟢 +27.2 |
| 5 | `cross_encoder_resolver` | 68.9 | 🔴 −29.5 | 🔴 −28.2 | 🔴 −27.8 | 🔴 −27.2 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `rapidfuzz_resolver` | `normalized_string_resolver` | 1.2 | [0.8, 1.8] | 0.0010 | 🟢 better, but inside the margin |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 1.7 | [1.2, 2.2] | 0.0010 | 🟢 better |
| `rapidfuzz_resolver` | `embedding_resolver` | 2.3 | [1.7, 2.9] | 0.0010 | 🟢 better |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 29.5 | [28.8, 30.1] | 0.0010 | 🟢 better |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 0.4 | [0.2, 0.7] | 0.0010 | 🟢 better, but inside the margin |
| `normalized_string_resolver` | `embedding_resolver` | 1.0 | [0.4, 1.6] | 0.0030 | 🟢 better, but inside the margin |
| `normalized_string_resolver` | `cross_encoder_resolver` | 28.2 | [27.5, 28.9] | 0.0010 | 🟢 better |
| `exact_key_entity_resolver` | `embedding_resolver` | 0.6 | [−0.1, 1.2] | 0.0713 | ⚪ no real difference |
| `exact_key_entity_resolver` | `cross_encoder_resolver` | 27.8 | [27.0, 28.5] | 0.0010 | 🟢 better |
| `embedding_resolver` | `cross_encoder_resolver` | 27.2 | [26.4, 27.9] | 0.0010 | 🟢 better |

</details>

**Decision (only one).** cross_encoder_resolver is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver could not be named, because over_merge_rate is not surely below 0.01.

## dblp_scholar

1,000 entities from dblp_scholar v1, test split.

| Technique | B³ F1 | 95% interval | B³ precision | B³ recall | Pairwise F1 | Pairwise precision | Pairwise recall | Over merge rate | 95% interval of over merge rate | Failures | S in all |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `exact_key_entity_resolver` (control) | 86.7 | [84.6, 88.7] | 98.6 | 77.3 | 42.3 | 90.3 | 27.6 | 3.4 | [2.4, 4.7] ✗ | 0 | 0.0245 |
| `normalized_string_resolver` | 88.0 | [85.9, 89.9] | 98.5 | 79.5 | 47.3 | 91.2 | 31.9 | 3.8 | [2.8, 5.2] ✗ | 0 | 0.0293 |
| `rapidfuzz_resolver` | 95.7 | [94.9, 96.4] | 94.7 | 96.7 | 85.7 | 83.2 | 88.4 | 12.0 | [10.1, 14.2] ✗ | 0 | 11.1 |
| `embedding_resolver` | 94.6 | [93.6, 95.5] | 97.0 | 92.2 | 83.0 | 91.4 | 76.0 | 7.2 | [5.8, 9.0] ✗ | 0 | 93.2 |
| `cross_encoder_resolver` | 76.2 | [73.7, 78.6] | 100.0 | 61.5 | 0.1 | 100.0 | 0.1 | 0.0 | [0.0, 0.4] | 0 | 17 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of B³ F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | B³ F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `rapidfuzz_resolver` ✗ | 95.7 | – | 🟢 +1.1 | 🟢 +7.7 | 🟢 +9.0 | 🟢 +19.5 |
| 2 | `embedding_resolver` ✗ | 94.6 | 🔴 −1.1 | – | 🟢 +6.6 | 🟢 +7.9 | 🟢 +18.4 |
| 3 | `normalized_string_resolver` ✗ | 88.0 | 🔴 −7.7 | 🔴 −6.6 | – | 🟢 +1.3 | 🟢 +11.8 |
| 4 | `exact_key_entity_resolver` ✗ | 86.7 | 🔴 −9.0 | 🔴 −7.9 | 🔴 −1.3 | – | 🟢 +10.5 |
| 5 | `cross_encoder_resolver` | 76.2 | 🔴 −19.5 | 🔴 −18.4 | 🔴 −11.8 | 🔴 −10.5 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `rapidfuzz_resolver` | `embedding_resolver` | 1.1 | [0.1, 2.2] | 0.0378 | 🟢 better |
| `rapidfuzz_resolver` | `normalized_string_resolver` | 7.7 | [5.8, 9.6] | 0.0010 | 🟢 better |
| `rapidfuzz_resolver` | `exact_key_entity_resolver` | 9.0 | [7.0, 11.0] | 0.0010 | 🟢 better |
| `rapidfuzz_resolver` | `cross_encoder_resolver` | 19.5 | [17.1, 21.9] | 0.0010 | 🟢 better |
| `embedding_resolver` | `normalized_string_resolver` | 6.6 | [4.9, 8.3] | 0.0010 | 🟢 better |
| `embedding_resolver` | `exact_key_entity_resolver` | 7.9 | [6.1, 9.7] | 0.0010 | 🟢 better |
| `embedding_resolver` | `cross_encoder_resolver` | 18.4 | [16.3, 20.6] | 0.0010 | 🟢 better |
| `normalized_string_resolver` | `exact_key_entity_resolver` | 1.3 | [0.8, 1.8] | 0.0010 | 🟢 better, but inside the margin |
| `normalized_string_resolver` | `cross_encoder_resolver` | 11.8 | [10.6, 13.1] | 0.0010 | 🟢 better |
| `exact_key_entity_resolver` | `cross_encoder_resolver` | 10.5 | [9.4, 11.7] | 0.0010 | 🟢 better |

</details>

**Decision (only one).** cross_encoder_resolver is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver could not be named, because over_merge_rate is not surely below 0.01.

## How it was run

Rule: For each dataset, only resolvers whose over-merge rate (the share of true entities with a record that was joined to another entity's) has an upper 95% bound below 1% can be named. Of those, the one with the highest B³ F1 is named if its paired difference to every other is significant after Holm correction. If every one it does not beat is equivalent to it (the whole 95% interval of the difference inside ±2 points), the simplest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size".

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `exact_key_entity_resolver` | `exact_key_entity_resolver` | none | 0.002 |
| `normalized_string_resolver` | `normalized_string_resolver` | none | 0.002 |
| `rapidfuzz_resolver` | `rapidfuzz_resolver` | none | 0.023 |
| `embedding_resolver` | `embedding_resolver` | `sentence-transformers/all-MiniLM-L6-v2@c9745ed1d9` | 4.57 |
| `cross_encoder_resolver` | `cross_encoder_resolver` | `cross-encoder/stsb-roberta-base@d576534b67` | 0.411 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `f4f747f92c83`; 539.842 s in all, peak memory 1478.8 MB. `run.json` has the full record.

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
