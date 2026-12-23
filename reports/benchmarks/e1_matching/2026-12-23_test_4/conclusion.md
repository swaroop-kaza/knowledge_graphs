<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# Conclusion: e1_matching v4

## abt_buy

**Claim.** records_left_alone is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver, probabilistic_from_half, probabilistic_100_answers could not be named, because over_merge_rate is not surely below 0.01.

**Scope.** abt_buy v1, test split, 800 entities; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `records_left_alone`: B³ F1 67.9 [67.5, 68.3]
- `exact_key_entity_resolver`: B³ F1 68.2 [67.7, 68.8]
- `normalized_string_resolver`: B³ F1 68.2 [67.7, 68.8]
- `rapidfuzz_resolver`: B³ F1 72.6 [71.6, 73.6]
- `embedding_resolver`: B³ F1 70.3 [69.5, 71.1]
- `cross_encoder_resolver`: B³ F1 78.1 [76.9, 79.3]
- `probabilistic_resolver`: B³ F1 71.4 [70.5, 72.3]
- `probabilistic_from_half`: B³ F1 87.9 [86.8, 89.0]
- `probabilistic_100_answers`: B³ F1 76.2 [75.0, 77.3]

## amazon_google

**Claim.** records_left_alone is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver, probabilistic_from_half, probabilistic_100_answers could not be named, because over_merge_rate is not surely below 0.01.

**Scope.** amazon_google v2, test split, 1,000 entities; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `records_left_alone`: B³ F1 79.3 [78.0, 80.6]
- `exact_key_entity_resolver`: B³ F1 79.8 [78.7, 81.0]
- `normalized_string_resolver`: B³ F1 79.8 [78.7, 81.0]
- `rapidfuzz_resolver`: B³ F1 86.6 [85.4, 87.8]
- `embedding_resolver`: B³ F1 86.2 [85.1, 87.4]
- `cross_encoder_resolver`: B³ F1 82.7 [81.5, 83.9]
- `probabilistic_resolver`: B³ F1 81.8 [80.6, 83.0]
- `probabilistic_from_half`: B³ F1 88.7 [87.5, 89.8]
- `probabilistic_100_answers`: B³ F1 84.7 [83.5, 85.9]

## dblp_acm

**Claim.** probabilistic_resolver, probabilistic_from_half, probabilistic_100_answers are equivalent within ±0.02; the simplest, probabilistic_resolver, is named; exact_key_entity_resolver, normalized_string_resolver could not be named, because over_merge_rate is not surely below 0.01.

**Scope.** dblp_acm v2, test split, 1,000 entities; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `records_left_alone`: B³ F1 68.8 [68.4, 69.3]
- `exact_key_entity_resolver`: B³ F1 96.7 [96.1, 97.2]
- `normalized_string_resolver`: B³ F1 97.1 [96.6, 97.6]
- `rapidfuzz_resolver`: B³ F1 99.5 [99.3, 99.7]
- `embedding_resolver`: B³ F1 97.6 [97.1, 98.1]
- `cross_encoder_resolver`: B³ F1 99.2 [98.9, 99.4]
- `probabilistic_resolver`: B³ F1 99.8 [99.7, 99.9]
- `probabilistic_from_half`: B³ F1 99.9 [99.8, 100.0]
- `probabilistic_100_answers`: B³ F1 100.0 [100.0, 100.0]

## dblp_scholar

**Claim.** records_left_alone is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver, cross_encoder_resolver, probabilistic_resolver, probabilistic_from_half, probabilistic_100_answers could not be named, because over_merge_rate is not surely below 0.01.

**Scope.** dblp_scholar v2, test split, 1,000 entities; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `records_left_alone`: B³ F1 76.1 [73.7, 78.5]
- `exact_key_entity_resolver`: B³ F1 86.7 [84.6, 88.7]
- `normalized_string_resolver`: B³ F1 88.0 [85.9, 89.9]
- `rapidfuzz_resolver`: B³ F1 95.5 [94.4, 96.4]
- `embedding_resolver`: B³ F1 93.1 [91.9, 94.3]
- `cross_encoder_resolver`: B³ F1 91.3 [89.8, 92.7]
- `probabilistic_resolver`: B³ F1 97.0 [96.2, 97.7]
- `probabilistic_from_half`: B³ F1 97.8 [97.2, 98.4]
- `probabilistic_100_answers`: B³ F1 97.6 [96.9, 98.2]

The paired differences, their intervals and the Holm-adjusted p-values are in `report.md`.

## Limits

- A sample of each dataset is resolved, not the whole. With fewer records there are fewer look-alikes, so every over-merge rate here is lower than it would be on all of them.
- The true matches are the labelled candidate pairs of the DeepMatcher copies. Two records of one thing that nobody paired count as different.
- Joined entities are not independent, because one wrong merge involves at least two of them. The intervals treat each entity as independent, so they are somewhat too narrow.
- The thresholds, the rule about numbers and the grouping were chosen on the development split of these same four datasets. On another kind of record a resolver may do worse.
- The 100 answers come from the labels, so they are never wrong. A person makes mistakes, and where the labels miss a pair the answer here is a wrong no.
- alias_table_resolver is left out, because these datasets come with no aliases. The linkers to Wikidata and DBpedia are another question.
- With the 250 entities of the development split no resolver can meet the 1% limit, even one that never joins two entities (its upper bound is 1.5%). The test split is large enough.

**What would overturn it.** A test run of a newer spec version (other data, other text, tuned settings) that reaches a different decision.

<!-- pager -->

---

↑ [🏁 Benchmark runs: e1_matching](../README.md)

<!-- /pager -->
