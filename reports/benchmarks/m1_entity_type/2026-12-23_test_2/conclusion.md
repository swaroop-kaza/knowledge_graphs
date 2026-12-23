<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# Conclusion: m1_entity_type v2

## type_listed

**Claim.** llama3.2_3b leads, but its difference to llama3.2_3b_mlx, qwen3_4b_mlx, llama3.1_8b is neither significant nor inside ±0.03: no difference detected at this sample size.

**Scope.** wikiann_en v2, test split, 400 questions; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `qwen3_1.7b`: Accuracy 68.2 [63.5, 72.6]
- `qwen3_1.7b_mlx`: Accuracy 50.2 [45.4, 55.1]
- `qwen3_1.7b_transformers`: Accuracy 61.3 [56.4, 65.9]
- `llama3.2_3b`: Accuracy 78.8 [74.5, 82.5]
- `llama3.2_3b_mlx`: Accuracy 76.5 [72.1, 80.4]
- `qwen3_4b_mlx`: Accuracy 77.5 [73.2, 81.3]
- `qwen3_8b`: Accuracy 72.5 [67.9, 76.6]
- `llama3.1_8b`: Accuracy 78.8 [74.5, 82.5]

## type_not_listed

**Claim.** qwen3_1.7b_mlx is ahead of every other technique after Holm correction.

**Scope.** wikiann_en v2, test split, 400 questions; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `qwen3_1.7b`: Accuracy 81.2 [77.1, 84.8]
- `qwen3_1.7b_mlx`: Accuracy 93.2 [90.4, 95.3]
- `qwen3_1.7b_transformers`: Accuracy 86.0 [82.3, 89.1]
- `llama3.2_3b`: Accuracy 36.8 [32.2, 41.6]
- `llama3.2_3b_mlx`: Accuracy 45.0 [40.2, 49.9]
- `qwen3_4b_mlx`: Accuracy 29.0 [24.8, 33.6]
- `qwen3_8b`: Accuracy 83.5 [79.5, 86.8]
- `llama3.1_8b`: Accuracy 33.5 [29.1, 38.3]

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
