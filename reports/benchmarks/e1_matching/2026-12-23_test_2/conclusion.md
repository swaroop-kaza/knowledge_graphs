<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# Conclusion: e1_matching v2

## abt_buy

**Claim.** records_left_alone, probabilistic_resolver are equivalent within ±0.02; the simplest, records_left_alone, is named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver could not be named, because over_merge_rate is not surely below 0.01.

**Scope.** abt_buy v1, test split, 800 entities; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `records_left_alone`: B³ F1 67.9 [67.5, 68.3]
- `exact_key_entity_resolver`: B³ F1 68.2 [67.7, 68.8]
- `normalized_string_resolver`: B³ F1 68.2 [67.7, 68.8]
- `rapidfuzz_resolver`: B³ F1 71.6 [70.6, 72.6]
- `embedding_resolver`: B³ F1 68.3 [67.5, 69.2]
- `cross_encoder_resolver`: B³ F1 77.6 [76.5, 78.8]
- `probabilistic_resolver`: B³ F1 67.9 [67.5, 68.3]

## amazon_google

**Claim.** records_left_alone is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver could not be named, because over_merge_rate is not surely below 0.01.

**Scope.** amazon_google v1, test split, 1,000 entities; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `records_left_alone`: B³ F1 79.3 [78.0, 80.6]
- `exact_key_entity_resolver`: B³ F1 79.8 [78.7, 81.0]
- `normalized_string_resolver`: B³ F1 79.8 [78.7, 81.0]
- `rapidfuzz_resolver`: B³ F1 85.0 [83.9, 86.1]
- `embedding_resolver`: B³ F1 83.6 [82.5, 84.8]
- `cross_encoder_resolver`: B³ F1 81.3 [80.2, 82.5]
- `probabilistic_resolver`: B³ F1 82.4 [81.3, 83.6]

## dblp_acm

**Claim.** probabilistic_resolver is ahead of every other technique within the limit after Holm correction; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver could not be named, because over_merge_rate is not surely below 0.01.

**Scope.** dblp_acm v1, test split, 1,000 entities; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `records_left_alone`: B³ F1 68.8 [68.4, 69.3]
- `exact_key_entity_resolver`: B³ F1 96.7 [96.1, 97.2]
- `normalized_string_resolver`: B³ F1 97.1 [96.6, 97.6]
- `rapidfuzz_resolver`: B³ F1 98.5 [98.1, 98.9]
- `embedding_resolver`: B³ F1 96.6 [96.1, 97.2]
- `cross_encoder_resolver`: B³ F1 98.2 [97.8, 98.6]
- `probabilistic_resolver`: B³ F1 98.9 [98.5, 99.2]

## dblp_scholar

**Claim.** records_left_alone is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver could not be named, because over_merge_rate is not surely below 0.01.

**Scope.** dblp_scholar v1, test split, 1,000 entities; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `records_left_alone`: B³ F1 76.1 [73.7, 78.5]
- `exact_key_entity_resolver`: B³ F1 86.7 [84.6, 88.7]
- `normalized_string_resolver`: B³ F1 88.0 [85.9, 89.9]
- `rapidfuzz_resolver`: B³ F1 95.5 [94.5, 96.4]
- `embedding_resolver`: B³ F1 93.4 [92.2, 94.5]
- `cross_encoder_resolver`: B³ F1 91.5 [90.0, 92.9]
- `probabilistic_resolver`: B³ F1 90.7 [89.1, 92.4]

The paired differences, their intervals and the Holm-adjusted p-values are in `report.md`.

## Limits

- A sample of each dataset is resolved, not the whole. With fewer records there are fewer look-alikes, so every over-merge rate here is lower than it would be on all of them.
- The true matches are the labelled candidate pairs of the DeepMatcher copies. Two records of one thing that nobody paired count as different.
- Joined entities are not independent, because one wrong merge involves at least two of them. The intervals treat each entity as independent, so they are somewhat too narrow.
- The thresholds, the rule about numbers and the grouping were chosen on the development split of these same four datasets. On another kind of record a resolver may do worse.
- alias_table_resolver is left out, because these datasets come with no aliases. The linkers to Wikidata and DBpedia are another question.
- With the 250 entities of the development split no resolver can meet the 1% limit, even one that never joins two entities (its upper bound is 1.5%). The test split is large enough.

**What would overturn it.** A test run of a newer spec version (other data, other text, tuned settings) that reaches a different decision.

<!-- pager -->

---

↑ [🏁 Benchmark runs: e1_matching](../README.md)

<!-- /pager -->
