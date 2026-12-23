<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# Conclusion: m1_entity_type v3

## type_listed

**Claim.** llama3.1_8b leads, but its difference to llama3.2_3b, qwen3_4b_mlx is neither significant nor inside ±0.03: no difference detected at this sample size.

**Scope.** wikiann_en v2, test split, 400 questions; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `qwen3_1.7b`: Accuracy 61.3 [56.4, 65.9]
- `qwen3_1.7b_mlx`: Accuracy 50.7 [45.9, 55.6]
- `qwen3_1.7b_transformers`: Accuracy 56.8 [51.9, 61.5]
- `llama3.2_3b`: Accuracy 73.0 [68.4, 77.1]
- `llama3.2_3b_mlx`: Accuracy 69.5 [64.8, 73.8]
- `qwen3_4b_mlx`: Accuracy 72.8 [68.2, 76.9]
- `qwen3_8b`: Accuracy 68.0 [63.3, 72.4]
- `llama3.1_8b`: Accuracy 74.2 [69.7, 78.3]

## type_not_listed

**Claim.** qwen3_1.7b_mlx is ahead of every other technique after Holm correction.

**Scope.** wikiann_en v2, test split, 400 questions; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `qwen3_1.7b`: Accuracy 80.8 [76.6, 84.3]
- `qwen3_1.7b_mlx`: Accuracy 94.0 [91.2, 95.9]
- `qwen3_1.7b_transformers`: Accuracy 85.0 [81.2, 88.2]
- `llama3.2_3b`: Accuracy 43.5 [38.7, 48.4]
- `llama3.2_3b_mlx`: Accuracy 49.5 [44.6, 54.4]
- `qwen3_4b_mlx`: Accuracy 68.5 [63.8, 72.9]
- `qwen3_8b`: Accuracy 81.5 [77.4, 85.0]
- `llama3.1_8b`: Accuracy 51.0 [46.1, 55.9]

The paired differences, their intervals and the Holm-adjusted p-values are in `report.md`.

## Limits

- One prompt task of five. entity_label, next_entity, relation_statement and relation_type need gold answers that are not on disk (Text2KGBench, WebNLG).
- Three types only, and one mention per sentence, from WikiANN's English Wikipedia sentences. A model may have seen them in training.
- WikiANN's types were derived automatically from Wikipedia links, so some right answers are counted as wrong, for every model alike.
- "None fits" is made by taking the right type out of the list. A real text also has things of kinds the list never had, which may be harder or easier.
- deepseek-r1:8b is left out. It reasons before each answer and took about 5 seconds per question in a trial, 25 to 100 times as long as the others.
- Temperature 0, although the makers of Qwen3 and Llama recommend sampling, so that a run can be repeated.
- One run on one machine, one question at a time, with nothing else running. The precision of the weights differs between providers (4-bit in Ollama and MLX, full in Transformers).

**What would overturn it.** A test run of a newer spec version (other data, other text, tuned settings) that reaches a different decision.

<!-- pager -->

---

↑ [🏁 Benchmark runs: m1_entity_type](../README.md)

<!-- /pager -->
