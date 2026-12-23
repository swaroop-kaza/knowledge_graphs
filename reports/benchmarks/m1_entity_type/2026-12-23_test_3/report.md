<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# m1_entity_type v3: test run of 2026-12-23

Which local model and provider should say what type an entity has, both when the right type is among the choices and when none of the choices is right?

Metric: Accuracy, higher is better, with 95% intervals (10,000 resamples of one question). Margin ±3.0 points; α = 0.05 after Holm, within each group.

## type_listed

400 questions from wikiann_en v2, test split.

| Technique | Accuracy | 95% interval | Unusable answers | Median time, ms | P95 time, ms | Failures | S per question |
|---|---|---|---|---|---|---|---|
| `qwen3_1.7b` (control) | 61.3 | [56.4, 65.9] | 0.0 | 63.2 | 84.8 | 0 | 0.0741 |
| `qwen3_1.7b_mlx` | 50.7 | [45.9, 55.6] | 0.0 | 163 | 647 | 0 | 0.208 |
| `qwen3_1.7b_transformers` | 56.8 | [51.9, 61.5] | 0.5 | 119 | 290 | 2 | 0.151 |
| `llama3.2_3b` | 73.0 | [68.4, 77.1] | 0.0 | 92.1 | 361 | 0 | 0.379 |
| `llama3.2_3b_mlx` | 69.5 | [64.8, 73.8] | 0.0 | 224 | 321 | 0 | 0.245 |
| `qwen3_4b_mlx` | 72.8 | [68.2, 76.9] | 0.0 | 257 | 321 | 0 | 0.267 |
| `qwen3_8b` | 68.0 | [63.3, 72.4] | 0.0 | 276 | 331 | 0 | 0.282 |
| `llama3.1_8b` | 74.2 | [69.7, 78.3] | 0.0 | 202 | 280 | 0 | 0.226 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Accuracy.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±3.0 points) · 🟡 too close to call

| # | Technique | Accuracy | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 | vs 8 |
|---:|---|---:|---|---|---|---|---|---|---|---|
| 1 | `llama3.1_8b` | 74.2 | – | 🟡 +1.3 | 🟡 +1.5 | 🟢 +4.8 | 🟢 +6.2 | 🟢 +13.0 | 🟢 +17.5 | 🟢 +23.5 |
| 2 | `llama3.2_3b` | 73.0 | 🟡 −1.3 | – | 🟡 +0.2 | 🟡 +3.5 | 🟢 +5.0 | 🟢 +11.7 | 🟢 +16.2 | 🟢 +22.3 |
| 3 | `qwen3_4b_mlx` | 72.8 | 🟡 −1.5 | 🟡 −0.2 | – | 🟡 +3.3 | 🟢 +4.7 | 🟢 +11.5 | 🟢 +16.0 | 🟢 +22.0 |
| 4 | `llama3.2_3b_mlx` | 69.5 | 🔴 −4.8 | 🟡 −3.5 | 🟡 −3.3 | – | 🟡 +1.5 | 🟢 +8.2 | 🟢 +12.7 | 🟢 +18.8 |
| 5 | `qwen3_8b` | 68.0 | 🔴 −6.2 | 🔴 −5.0 | 🔴 −4.7 | 🟡 −1.5 | – | 🟢 +6.8 | 🟢 +11.3 | 🟢 +17.3 |
| 6 | `qwen3_1.7b` | 61.3 | 🔴 −13.0 | 🔴 −11.7 | 🔴 −11.5 | 🔴 −8.2 | 🔴 −6.8 | – | 🟢 +4.5 | 🟢 +10.5 |
| 7 | `qwen3_1.7b_transformers` | 56.8 | 🔴 −17.5 | 🔴 −16.2 | 🔴 −16.0 | 🔴 −12.7 | 🔴 −11.3 | 🔴 −4.5 | – | 🟢 +6.0 |
| 8 | `qwen3_1.7b_mlx` | 50.7 | 🔴 −23.5 | 🔴 −22.3 | 🔴 −22.0 | 🔴 −18.8 | 🔴 −17.3 | 🔴 −10.5 | 🔴 −6.0 | – |

<details><summary>The tests behind it: 28 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `llama3.1_8b` | `llama3.2_3b` | 1.3 | [−1.7, 4.2] | 1.0000 | 🟡 too close to call |
| `llama3.1_8b` | `qwen3_4b_mlx` | 1.5 | [−1.0, 4.0] | 1.0000 | 🟡 too close to call |
| `llama3.1_8b` | `llama3.2_3b_mlx` | 4.8 | [2.2, 7.3] | 0.0045 | 🟢 better |
| `llama3.1_8b` | `qwen3_8b` | 6.2 | [3.5, 9.0] | 0.0028 | 🟢 better |
| `llama3.1_8b` | `qwen3_1.7b` | 13.0 | [9.8, 16.5] | 0.0028 | 🟢 better |
| `llama3.1_8b` | `qwen3_1.7b_transformers` | 17.5 | [13.8, 21.3] | 0.0028 | 🟢 better |
| `llama3.1_8b` | `qwen3_1.7b_mlx` | 23.5 | [19.2, 27.8] | 0.0028 | 🟢 better |
| `llama3.2_3b` | `qwen3_4b_mlx` | 0.2 | [−2.7, 3.2] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `llama3.2_3b_mlx` | 3.5 | [1.0, 6.0] | 0.0750 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_8b` | 5.0 | [2.0, 8.0] | 0.0096 | 🟢 better |
| `llama3.2_3b` | `qwen3_1.7b` | 11.7 | [8.5, 15.2] | 0.0028 | 🟢 better |
| `llama3.2_3b` | `qwen3_1.7b_transformers` | 16.2 | [12.5, 20.0] | 0.0028 | 🟢 better |
| `llama3.2_3b` | `qwen3_1.7b_mlx` | 22.3 | [18.0, 26.5] | 0.0028 | 🟢 better |
| `qwen3_4b_mlx` | `llama3.2_3b_mlx` | 3.3 | [0.8, 5.8] | 0.0780 | 🟡 too close to call |
| `qwen3_4b_mlx` | `qwen3_8b` | 4.7 | [2.0, 7.8] | 0.0161 | 🟢 better |
| `qwen3_4b_mlx` | `qwen3_1.7b` | 11.5 | [8.5, 14.8] | 0.0028 | 🟢 better |
| `qwen3_4b_mlx` | `qwen3_1.7b_transformers` | 16.0 | [12.5, 19.8] | 0.0028 | 🟢 better |
| `qwen3_4b_mlx` | `qwen3_1.7b_mlx` | 22.0 | [17.8, 26.2] | 0.0028 | 🟢 better |
| `llama3.2_3b_mlx` | `qwen3_8b` | 1.5 | [−1.0, 4.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b_mlx` | `qwen3_1.7b` | 8.2 | [5.3, 11.3] | 0.0028 | 🟢 better |
| `llama3.2_3b_mlx` | `qwen3_1.7b_transformers` | 12.7 | [9.5, 16.2] | 0.0028 | 🟢 better |
| `llama3.2_3b_mlx` | `qwen3_1.7b_mlx` | 18.8 | [14.8, 22.8] | 0.0028 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b` | 6.8 | [4.2, 9.5] | 0.0028 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b_transformers` | 11.3 | [8.3, 14.5] | 0.0028 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b_mlx` | 17.3 | [13.5, 21.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `qwen3_1.7b_transformers` | 4.5 | [2.5, 6.8] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `qwen3_1.7b_mlx` | 10.5 | [7.0, 14.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b_transformers` | `qwen3_1.7b_mlx` | 6.0 | [3.0, 9.2] | 0.0028 | 🟢 better |

</details>

**Decision (no difference detected).** llama3.1_8b leads, but its difference to llama3.2_3b, qwen3_4b_mlx is neither significant nor inside ±0.03: no difference detected at this sample size.

## type_not_listed

400 questions from wikiann_en v2, test split.

| Technique | Accuracy | 95% interval | Unusable answers | Median time, ms | P95 time, ms | Failures | S per question |
|---|---|---|---|---|---|---|---|
| `qwen3_1.7b` (control) | 80.8 | [76.6, 84.3] | 0.0 | 53.4 | 71.6 | 0 | 0.0618 |
| `qwen3_1.7b_mlx` | 94.0 | [91.2, 95.9] | 0.0 | 173 | 641 | 0 | 0.25 |
| `qwen3_1.7b_transformers` | 85.0 | [81.2, 88.2] | 0.8 | 118 | 275 | 3 | 0.146 |
| `llama3.2_3b` | 43.5 | [38.7, 48.4] | 0.0 | 86.3 | 287 | 0 | 0.112 |
| `llama3.2_3b_mlx` | 49.5 | [44.6, 54.4] | 0.0 | 210 | 253 | 0 | 0.221 |
| `qwen3_4b_mlx` | 68.5 | [63.8, 72.9] | 0.0 | 359 | 749 | 0 | 0.447 |
| `qwen3_8b` | 81.5 | [77.4, 85.0] | 0.0 | 198 | 272 | 0 | 0.221 |
| `llama3.1_8b` | 51.0 | [46.1, 55.9] | 0.0 | 196 | 323 | 0 | 0.208 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Accuracy.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±3.0 points) · 🟡 too close to call

| # | Technique | Accuracy | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 | vs 8 |
|---:|---|---:|---|---|---|---|---|---|---|---|
| 1 | `qwen3_1.7b_mlx` | 94.0 | – | 🟢 +9.0 | 🟢 +12.5 | 🟢 +13.2 | 🟢 +25.5 | 🟢 +43.0 | 🟢 +44.5 | 🟢 +50.5 |
| 2 | `qwen3_1.7b_transformers` | 85.0 | 🔴 −9.0 | – | 🟡 +3.5 | 🟢 +4.2 | 🟢 +16.5 | 🟢 +34.0 | 🟢 +35.5 | 🟢 +41.5 |
| 3 | `qwen3_8b` | 81.5 | 🔴 −12.5 | 🟡 −3.5 | – | 🟡 +0.7 | 🟢 +13.0 | 🟢 +30.5 | 🟢 +32.0 | 🟢 +38.0 |
| 4 | `qwen3_1.7b` | 80.8 | 🔴 −13.2 | 🔴 −4.2 | 🟡 −0.7 | – | 🟢 +12.2 | 🟢 +29.8 | 🟢 +31.2 | 🟢 +37.2 |
| 5 | `qwen3_4b_mlx` | 68.5 | 🔴 −25.5 | 🔴 −16.5 | 🔴 −13.0 | 🔴 −12.2 | – | 🟢 +17.5 | 🟢 +19.0 | 🟢 +25.0 |
| 6 | `llama3.1_8b` | 51.0 | 🔴 −43.0 | 🔴 −34.0 | 🔴 −30.5 | 🔴 −29.8 | 🔴 −17.5 | – | 🟡 +1.5 | 🟡 +7.5 |
| 7 | `llama3.2_3b_mlx` | 49.5 | 🔴 −44.5 | 🔴 −35.5 | 🔴 −32.0 | 🔴 −31.2 | 🔴 −19.0 | 🟡 −1.5 | – | 🟡 +6.0 |
| 8 | `llama3.2_3b` | 43.5 | 🔴 −50.5 | 🔴 −41.5 | 🔴 −38.0 | 🔴 −37.2 | 🔴 −25.0 | 🟡 −7.5 | 🟡 −6.0 | – |

<details><summary>The tests behind it: 28 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `qwen3_1.7b_mlx` | `qwen3_1.7b_transformers` | 9.0 | [6.2, 12.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b_mlx` | `qwen3_8b` | 12.5 | [9.3, 16.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b_mlx` | `qwen3_1.7b` | 13.2 | [10.0, 16.8] | 0.0028 | 🟢 better |
| `qwen3_1.7b_mlx` | `qwen3_4b_mlx` | 25.5 | [21.3, 29.8] | 0.0028 | 🟢 better |
| `qwen3_1.7b_mlx` | `llama3.1_8b` | 43.0 | [38.2, 47.8] | 0.0028 | 🟢 better |
| `qwen3_1.7b_mlx` | `llama3.2_3b_mlx` | 44.5 | [39.5, 49.5] | 0.0028 | 🟢 better |
| `qwen3_1.7b_mlx` | `llama3.2_3b` | 50.5 | [45.7, 55.5] | 0.0028 | 🟢 better |
| `qwen3_1.7b_transformers` | `qwen3_8b` | 3.5 | [0.0, 7.0] | 0.2160 | 🟡 too close to call |
| `qwen3_1.7b_transformers` | `qwen3_1.7b` | 4.2 | [2.0, 6.8] | 0.0036 | 🟢 better |
| `qwen3_1.7b_transformers` | `qwen3_4b_mlx` | 16.5 | [12.3, 20.8] | 0.0028 | 🟢 better |
| `qwen3_1.7b_transformers` | `llama3.1_8b` | 34.0 | [29.2, 38.8] | 0.0028 | 🟢 better |
| `qwen3_1.7b_transformers` | `llama3.2_3b_mlx` | 35.5 | [30.5, 40.8] | 0.0028 | 🟢 better |
| `qwen3_1.7b_transformers` | `llama3.2_3b` | 41.5 | [36.3, 46.8] | 0.0028 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b` | 0.7 | [−2.7, 4.2] | 1.0000 | 🟡 too close to call |
| `qwen3_8b` | `qwen3_4b_mlx` | 13.0 | [9.0, 17.0] | 0.0028 | 🟢 better |
| `qwen3_8b` | `llama3.1_8b` | 30.5 | [25.8, 35.2] | 0.0028 | 🟢 better |
| `qwen3_8b` | `llama3.2_3b_mlx` | 32.0 | [27.2, 37.0] | 0.0028 | 🟢 better |
| `qwen3_8b` | `llama3.2_3b` | 38.0 | [33.2, 43.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `qwen3_4b_mlx` | 12.2 | [8.0, 16.5] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `llama3.1_8b` | 29.8 | [25.0, 34.5] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `llama3.2_3b_mlx` | 31.2 | [26.0, 36.5] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `llama3.2_3b` | 37.2 | [32.0, 42.7] | 0.0028 | 🟢 better |
| `qwen3_4b_mlx` | `llama3.1_8b` | 17.5 | [13.0, 22.2] | 0.0028 | 🟢 better |
| `qwen3_4b_mlx` | `llama3.2_3b_mlx` | 19.0 | [14.0, 24.2] | 0.0028 | 🟢 better |
| `qwen3_4b_mlx` | `llama3.2_3b` | 25.0 | [19.7, 30.3] | 0.0028 | 🟢 better |
| `llama3.1_8b` | `llama3.2_3b_mlx` | 1.5 | [−3.3, 6.3] | 1.0000 | 🟡 too close to call |
| `llama3.1_8b` | `llama3.2_3b` | 7.5 | [1.8, 13.2] | 0.0584 | 🟡 too close to call |
| `llama3.2_3b_mlx` | `llama3.2_3b` | 6.0 | [1.7, 10.2] | 0.0505 | 🟡 too close to call |

</details>

**Decision (best).** qwen3_1.7b_mlx is ahead of every other technique after Holm correction.

## How it was run

Rule: For each kind of question, the model with the highest accuracy is named if its paired difference to every other is significant after Holm correction. If every model it does not beat is equivalent to it (the whole 95% interval of the difference inside ±3 points), the smallest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size". The time per question is reported beside it and decides nothing.

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `qwen3_1.7b` | `qwen3_1.7b` | `ollama/qwen3:1.7b-q4_K_M@8f68893c68` | 0.292 |
| `qwen3_1.7b_mlx` | `qwen3_1.7b_mlx` | `mlx/mlx-community/Qwen3-1.7B-4bit@3b1b1768f8` | 2.643 |
| `qwen3_1.7b_transformers` | `qwen3_1.7b_transformers` | `transformers/Qwen/Qwen3-1.7B@70d244cc86` | 5.52 |
| `llama3.2_3b` | `llama3.2_3b` | `ollama/llama3.2:3b@a80c4f17ac` | 4.266 |
| `llama3.2_3b_mlx` | `llama3.2_3b_mlx` | `mlx/mlx-community/Llama-3.2-3B-Instruct-4bit@7f0dc925e0` | 4.008 |
| `qwen3_4b_mlx` | `qwen3_4b_mlx` | `mlx/mlx-community/Qwen3-4B-Instruct-2507-4bit@50d427756c` | 2.053 |
| `qwen3_8b` | `qwen3_8b` | `ollama/qwen3:8b@500a1f067a` | 1.309 |
| `llama3.1_8b` | `llama3.1_8b` | `ollama/llama3.1:8b@46e0c10c03` | 4.232 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `a0d87e031807`; 1424.456 s in all, peak memory 2929.1 MB. `run.json` has the full record.

## Limits

- One prompt task of five. entity_label, next_entity, relation_statement and relation_type need gold answers that are not on disk (Text2KGBench, WebNLG).
- Three types only, and one mention per sentence, from WikiANN's English Wikipedia sentences. A model may have seen them in training.
- WikiANN's types were derived automatically from Wikipedia links, so some right answers are counted as wrong, for every model alike.
- "None fits" is made by taking the right type out of the list. A real text also has things of kinds the list never had, which may be harder or easier.
- deepseek-r1:8b is left out. It reasons before each answer and took about 5 seconds per question in a trial, 25 to 100 times as long as the others.
- Temperature 0, although the makers of Qwen3 and Llama recommend sampling, so that a run can be repeated.
- One run on one machine, one question at a time, with nothing else running. The precision of the weights differs between providers (4-bit in Ollama and MLX, full in Transformers).

<!-- pager -->

---

↑ [🏁 Benchmark runs: m1_entity_type](../README.md)

<!-- /pager -->
