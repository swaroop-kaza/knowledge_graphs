<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# Conclusion: e1_matching v1

## abt_buy

**Claim.** cross_encoder_resolver is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver could not be named, because over_merge_rate is not surely below 0.01.

**Scope.** abt_buy v1, test split, 800 entities; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `exact_key_entity_resolver`: B³ F1 68.2 [67.7, 68.8]
- `normalized_string_resolver`: B³ F1 68.2 [67.7, 68.8]
- `rapidfuzz_resolver`: B³ F1 67.8 [66.8, 68.9]
- `embedding_resolver`: B³ F1 61.1 [60.0, 62.2]
- `cross_encoder_resolver`: B³ F1 67.9 [67.5, 68.3]

## amazon_google

**Claim.** cross_encoder_resolver is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver could not be named, because over_merge_rate is not surely below 0.01.

**Scope.** amazon_google v1, test split, 1,000 entities; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `exact_key_entity_resolver`: B³ F1 79.8 [78.7, 81.0]
- `normalized_string_resolver`: B³ F1 79.8 [78.7, 81.0]
- `rapidfuzz_resolver`: B³ F1 78.4 [76.9, 79.8]
- `embedding_resolver`: B³ F1 80.4 [79.2, 81.6]
- `cross_encoder_resolver`: B³ F1 79.3 [78.0, 80.6]

## dblp_acm

**Claim.** cross_encoder_resolver is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver could not be named, because over_merge_rate is not surely below 0.01.

**Scope.** dblp_acm v1, test split, 1,000 entities; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `exact_key_entity_resolver`: B³ F1 96.7 [96.1, 97.2]
- `normalized_string_resolver`: B³ F1 97.1 [96.6, 97.6]
- `rapidfuzz_resolver`: B³ F1 98.4 [97.9, 98.8]
- `embedding_resolver`: B³ F1 96.1 [95.5, 96.7]
- `cross_encoder_resolver`: B³ F1 68.9 [68.5, 69.3]

## dblp_scholar

**Claim.** cross_encoder_resolver is the only technique that can be named; exact_key_entity_resolver, normalized_string_resolver, rapidfuzz_resolver, embedding_resolver could not be named, because over_merge_rate is not surely below 0.01.

**Scope.** dblp_scholar v1, test split, 1,000 entities; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `exact_key_entity_resolver`: B³ F1 86.7 [84.6, 88.7]
- `normalized_string_resolver`: B³ F1 88.0 [85.9, 89.9]
- `rapidfuzz_resolver`: B³ F1 95.7 [94.9, 96.4]
- `embedding_resolver`: B³ F1 94.6 [93.6, 95.5]
- `cross_encoder_resolver`: B³ F1 76.2 [73.7, 78.6]

The paired differences, their intervals and the Holm-adjusted p-values are in `report.md`.

## Limits

- A sample of each dataset is resolved, not the whole. With fewer records there are fewer look-alikes, so every over-merge rate here is lower than it would be on all of them.
- The true matches are the labelled candidate pairs of the DeepMatcher copies. Two records of one thing that nobody paired count as different.
- Joined entities are not independent, because one wrong merge involves at least two of them. The intervals treat each entity as independent, so they are somewhat too narrow.
- Default settings; nothing was tuned, so a tuned resolver may rank differently.
- alias_table_resolver is left out, because these datasets come with no aliases. The linkers to Wikidata and DBpedia are another question.
- With the 250 entities of the development split no resolver can meet the 1% limit, even one that never joins two entities (its upper bound is 1.5%). The test split is large enough.

**What would overturn it.** A test run of a newer spec version (other data, other text, tuned settings) that reaches a different decision.

<!-- pager -->

---

↑ [🏁 Benchmark runs: e1_matching](../README.md)

<!-- /pager -->
