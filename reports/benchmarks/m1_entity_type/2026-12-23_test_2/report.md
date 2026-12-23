<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# m1_entity_type v2: test run of 2026-12-23

Which local model and provider should say what type an entity has, both when the right type is among the choices and when none of the choices is right?

Metric: Accuracy, higher is better, with 95% intervals (10,000 resamples of one question). Margin ±3.0 points; α = 0.05 after Holm, within each group.

## type_listed

400 questions from wikiann_en v2, test split.

| Technique | Accuracy | 95% interval | Unusable answers | Median time, ms | P95 time, ms | Failures | S per question |
|---|---|---|---|---|---|---|---|
| `qwen3_1.7b` (control) | 68.2 | [63.5, 72.6] | 0.0 | 66.3 | 344 | 0 | 0.114 |
| `qwen3_1.7b_mlx` | 50.2 | [45.4, 55.1] | 0.0 | 172 | 569 | 0 | 0.208 |
| `qwen3_1.7b_transformers` | 61.3 | [56.4, 65.9] | 0.2 | 123 | 246 | 1 | 0.137 |
| `llama3.2_3b` | 78.8 | [74.5, 82.5] | 0.0 | 96.1 | 329 | 0 | 0.131 |
| `llama3.2_3b_mlx` | 76.5 | [72.1, 80.4] | 0.0 | 205 | 231 | 0 | 0.208 |
| `qwen3_4b_mlx` | 77.5 | [73.2, 81.3] | 3.8 | 266 | 306 | 15 | 0.273 |
| `qwen3_8b` | 72.5 | [67.9, 76.6] | 0.0 | 256 | 269 | 0 | 0.256 |
| `llama3.1_8b` | 78.8 | [74.5, 82.5] | 0.0 | 190 | 262 | 0 | 0.213 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Accuracy.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±3.0 points) · 🟡 too close to call

| # | Technique | Accuracy | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 | vs 8 |
|---:|---|---:|---|---|---|---|---|---|---|---|
| 1 | `llama3.2_3b` | 78.8 | – | ⚪ 0.0 | 🟡 +1.2 | 🟡 +2.2 | 🟢 +6.2 | 🟢 +10.5 | 🟢 +17.5 | 🟢 +28.5 |
| 2 | `llama3.1_8b` | 78.8 | ⚪ 0.0 | – | 🟡 +1.2 | 🟡 +2.2 | 🟢 +6.2 | 🟢 +10.5 | 🟢 +17.5 | 🟢 +28.5 |
| 3 | `qwen3_4b_mlx` | 77.5 | 🟡 −1.2 | 🟡 −1.2 | – | 🟡 +1.0 | 🟢 +5.0 | 🟢 +9.3 | 🟢 +16.2 | 🟢 +27.3 |
| 4 | `llama3.2_3b_mlx` | 76.5 | 🟡 −2.2 | 🟡 −2.2 | 🟡 −1.0 | – | 🟢 +4.0 | 🟢 +8.3 | 🟢 +15.2 | 🟢 +26.3 |
| 5 | `qwen3_8b` | 72.5 | 🔴 −6.2 | 🔴 −6.2 | 🔴 −5.0 | 🔴 −4.0 | – | 🟢 +4.2 | 🟢 +11.2 | 🟢 +22.3 |
| 6 | `qwen3_1.7b` | 68.2 | 🔴 −10.5 | 🔴 −10.5 | 🔴 −9.3 | 🔴 −8.3 | 🔴 −4.2 | – | 🟢 +7.0 | 🟢 +18.0 |
| 7 | `qwen3_1.7b_transformers` | 61.3 | 🔴 −17.5 | 🔴 −17.5 | 🔴 −16.2 | 🔴 −15.2 | 🔴 −11.2 | 🔴 −7.0 | – | 🟢 +11.0 |
| 8 | `qwen3_1.7b_mlx` | 50.2 | 🔴 −28.5 | 🔴 −28.5 | 🔴 −27.3 | 🔴 −26.3 | 🔴 −22.3 | 🔴 −18.0 | 🔴 −11.0 | – |

<details><summary>The tests behind it: 28 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `llama3.2_3b` | `llama3.1_8b` | 0.0 | [−3.0, 2.8] | 1.0000 | ⚪ no real difference |
| `llama3.2_3b` | `qwen3_4b_mlx` | 1.2 | [−1.5, 4.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `llama3.2_3b_mlx` | 2.2 | [0.3, 4.3] | 0.3282 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_8b` | 6.2 | [3.7, 9.0] | 0.0028 | 🟢 better |
| `llama3.2_3b` | `qwen3_1.7b` | 10.5 | [7.3, 13.8] | 0.0028 | 🟢 better |
| `llama3.2_3b` | `qwen3_1.7b_transformers` | 17.5 | [13.5, 21.5] | 0.0028 | 🟢 better |
| `llama3.2_3b` | `qwen3_1.7b_mlx` | 28.5 | [24.0, 32.8] | 0.0028 | 🟢 better |
| `llama3.1_8b` | `qwen3_4b_mlx` | 1.2 | [−1.0, 3.5] | 1.0000 | 🟡 too close to call |
| `llama3.1_8b` | `llama3.2_3b_mlx` | 2.2 | [−0.5, 5.0] | 0.7114 | 🟡 too close to call |
| `llama3.1_8b` | `qwen3_8b` | 6.2 | [3.5, 9.2] | 0.0028 | 🟢 better |
| `llama3.1_8b` | `qwen3_1.7b` | 10.5 | [7.3, 14.0] | 0.0028 | 🟢 better |
| `llama3.1_8b` | `qwen3_1.7b_transformers` | 17.5 | [13.5, 21.5] | 0.0028 | 🟢 better |
| `llama3.1_8b` | `qwen3_1.7b_mlx` | 28.5 | [24.2, 33.0] | 0.0028 | 🟢 better |
| `qwen3_4b_mlx` | `llama3.2_3b_mlx` | 1.0 | [−1.5, 3.7] | 1.0000 | 🟡 too close to call |
| `qwen3_4b_mlx` | `qwen3_8b` | 5.0 | [2.7, 7.5] | 0.0028 | 🟢 better |
| `qwen3_4b_mlx` | `qwen3_1.7b` | 9.3 | [6.0, 12.7] | 0.0028 | 🟢 better |
| `qwen3_4b_mlx` | `qwen3_1.7b_transformers` | 16.2 | [12.5, 20.2] | 0.0028 | 🟢 better |
| `qwen3_4b_mlx` | `qwen3_1.7b_mlx` | 27.3 | [23.0, 31.7] | 0.0028 | 🟢 better |
| `llama3.2_3b_mlx` | `qwen3_8b` | 4.0 | [1.8, 6.2] | 0.0032 | 🟢 better |
| `llama3.2_3b_mlx` | `qwen3_1.7b` | 8.3 | [5.2, 11.5] | 0.0028 | 🟢 better |
| `llama3.2_3b_mlx` | `qwen3_1.7b_transformers` | 15.2 | [11.5, 19.0] | 0.0028 | 🟢 better |
| `llama3.2_3b_mlx` | `qwen3_1.7b_mlx` | 26.3 | [22.0, 30.5] | 0.0028 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b` | 4.2 | [1.7, 6.8] | 0.0252 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b_transformers` | 11.2 | [8.0, 14.7] | 0.0028 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b_mlx` | 22.3 | [18.2, 26.3] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `qwen3_1.7b_transformers` | 7.0 | [4.5, 9.7] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `qwen3_1.7b_mlx` | 18.0 | [14.2, 22.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b_transformers` | `qwen3_1.7b_mlx` | 11.0 | [7.8, 14.3] | 0.0028 | 🟢 better |

</details>

**Decision (no difference detected).** llama3.2_3b leads, but its difference to llama3.2_3b_mlx, qwen3_4b_mlx, llama3.1_8b is neither significant nor inside ±0.03: no difference detected at this sample size.

## type_not_listed

400 questions from wikiann_en v2, test split.

| Technique | Accuracy | 95% interval | Unusable answers | Median time, ms | P95 time, ms | Failures | S per question |
|---|---|---|---|---|---|---|---|
| `qwen3_1.7b` (control) | 81.2 | [77.1, 84.8] | 0.0 | 66.1 | 69.6 | 0 | 0.0646 |
| `qwen3_1.7b_mlx` | 93.2 | [90.4, 95.3] | 0.0 | 151 | 283 | 0 | 0.181 |
| `qwen3_1.7b_transformers` | 86.0 | [82.3, 89.1] | 1.0 | 120 | 238 | 4 | 0.141 |
| `llama3.2_3b` | 36.8 | [32.2, 41.6] | 1.2 | 115 | 203 | 5 | 0.145 |
| `llama3.2_3b_mlx` | 45.0 | [40.2, 49.9] | 1.2 | 204 | 232 | 5 | 0.213 |
| `qwen3_4b_mlx` | 29.0 | [24.8, 33.6] | 42.5 | 486 | 599 | 170 | 0.412 |
| `qwen3_8b` | 83.5 | [79.5, 86.8] | 0.2 | 189 | 259 | 1 | 0.215 |
| `llama3.1_8b` | 33.5 | [29.1, 38.3] | 17.8 | 190 | 311 | 71 | 0.208 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Accuracy.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±3.0 points) · 🟡 too close to call

| # | Technique | Accuracy | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 | vs 8 |
|---:|---|---:|---|---|---|---|---|---|---|---|
| 1 | `qwen3_1.7b_mlx` | 93.2 | – | 🟢 +7.3 | 🟢 +9.8 | 🟢 +12.0 | 🟢 +48.2 | 🟢 +56.5 | 🟢 +59.7 | 🟢 +64.2 |
| 2 | `qwen3_1.7b_transformers` | 86.0 | 🔴 −7.3 | – | 🟡 +2.5 | 🟢 +4.7 | 🟢 +41.0 | 🟢 +49.2 | 🟢 +52.5 | 🟢 +57.0 |
| 3 | `qwen3_8b` | 83.5 | 🔴 −9.8 | 🟡 −2.5 | – | 🟡 +2.2 | 🟢 +38.5 | 🟢 +46.8 | 🟢 +50.0 | 🟢 +54.5 |
| 4 | `qwen3_1.7b` | 81.2 | 🔴 −12.0 | 🔴 −4.7 | 🟡 −2.2 | – | 🟢 +36.2 | 🟢 +44.5 | 🟢 +47.8 | 🟢 +52.2 |
| 5 | `llama3.2_3b_mlx` | 45.0 | 🔴 −48.2 | 🔴 −41.0 | 🔴 −38.5 | 🔴 −36.2 | – | 🟢 +8.3 | 🟢 +11.5 | 🟢 +16.0 |
| 6 | `llama3.2_3b` | 36.8 | 🔴 −56.5 | 🔴 −49.2 | 🔴 −46.8 | 🔴 −44.5 | 🔴 −8.3 | – | 🟡 +3.2 | 🟡 +7.8 |
| 7 | `llama3.1_8b` | 33.5 | 🔴 −59.7 | 🔴 −52.5 | 🔴 −50.0 | 🔴 −47.8 | 🔴 −11.5 | 🟡 −3.2 | – | 🟡 +4.5 |
| 8 | `qwen3_4b_mlx` | 29.0 | 🔴 −64.2 | 🔴 −57.0 | 🔴 −54.5 | 🔴 −52.2 | 🔴 −16.0 | 🟡 −7.8 | 🟡 −4.5 | – |

<details><summary>The tests behind it: 28 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `qwen3_1.7b_mlx` | `qwen3_1.7b_transformers` | 7.3 | [4.7, 10.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b_mlx` | `qwen3_8b` | 9.8 | [6.5, 13.2] | 0.0028 | 🟢 better |
| `qwen3_1.7b_mlx` | `qwen3_1.7b` | 12.0 | [8.8, 15.3] | 0.0028 | 🟢 better |
| `qwen3_1.7b_mlx` | `llama3.2_3b_mlx` | 48.2 | [43.3, 53.2] | 0.0028 | 🟢 better |
| `qwen3_1.7b_mlx` | `llama3.2_3b` | 56.5 | [51.7, 61.5] | 0.0028 | 🟢 better |
| `qwen3_1.7b_mlx` | `llama3.1_8b` | 59.7 | [54.8, 64.8] | 0.0028 | 🟢 better |
| `qwen3_1.7b_mlx` | `qwen3_4b_mlx` | 64.2 | [59.5, 69.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b_transformers` | `qwen3_8b` | 2.5 | [−1.0, 6.2] | 0.6659 | 🟡 too close to call |
| `qwen3_1.7b_transformers` | `qwen3_1.7b` | 4.7 | [2.2, 7.5] | 0.0042 | 🟢 better |
| `qwen3_1.7b_transformers` | `llama3.2_3b_mlx` | 41.0 | [36.0, 46.2] | 0.0028 | 🟢 better |
| `qwen3_1.7b_transformers` | `llama3.2_3b` | 49.2 | [44.0, 54.5] | 0.0028 | 🟢 better |
| `qwen3_1.7b_transformers` | `llama3.1_8b` | 52.5 | [47.5, 57.7] | 0.0028 | 🟢 better |
| `qwen3_1.7b_transformers` | `qwen3_4b_mlx` | 57.0 | [52.0, 62.0] | 0.0028 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b` | 2.2 | [−1.2, 5.8] | 0.6659 | 🟡 too close to call |
| `qwen3_8b` | `llama3.2_3b_mlx` | 38.5 | [33.5, 43.5] | 0.0028 | 🟢 better |
| `qwen3_8b` | `llama3.2_3b` | 46.8 | [41.8, 51.8] | 0.0028 | 🟢 better |
| `qwen3_8b` | `llama3.1_8b` | 50.0 | [44.8, 55.0] | 0.0028 | 🟢 better |
| `qwen3_8b` | `qwen3_4b_mlx` | 54.5 | [49.5, 59.2] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `llama3.2_3b_mlx` | 36.2 | [31.3, 41.2] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `llama3.2_3b` | 44.5 | [39.5, 49.8] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `llama3.1_8b` | 47.8 | [42.8, 53.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `qwen3_4b_mlx` | 52.2 | [47.2, 57.2] | 0.0028 | 🟢 better |
| `llama3.2_3b_mlx` | `llama3.2_3b` | 8.3 | [4.5, 12.2] | 0.0028 | 🟢 better |
| `llama3.2_3b_mlx` | `llama3.1_8b` | 11.5 | [6.5, 16.7] | 0.0028 | 🟢 better |
| `llama3.2_3b_mlx` | `qwen3_4b_mlx` | 16.0 | [10.3, 21.5] | 0.0028 | 🟢 better |
| `llama3.2_3b` | `llama3.1_8b` | 3.2 | [−2.2, 8.5] | 0.6659 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_4b_mlx` | 7.8 | [1.8, 13.5] | 0.0670 | 🟡 too close to call |
| `llama3.1_8b` | `qwen3_4b_mlx` | 4.5 | [−0.8, 9.7] | 0.4772 | 🟡 too close to call |

</details>

**Decision (best).** qwen3_1.7b_mlx is ahead of every other technique after Holm correction.

## How it was run

Rule: For each kind of question, the model with the highest accuracy is named if its paired difference to every other is significant after Holm correction. If every model it does not beat is equivalent to it (the whole 95% interval of the difference inside ±3 points), the smallest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size". The time per question is reported beside it and decides nothing.

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `qwen3_1.7b` | `qwen3_1.7b` | `ollama/qwen3:1.7b-q4_K_M@8f68893c68` | 0.875 |
| `qwen3_1.7b_mlx` | `qwen3_1.7b_mlx` | `mlx/mlx-community/Qwen3-1.7B-4bit@3b1b1768f8` | 2.906 |
| `qwen3_1.7b_transformers` | `qwen3_1.7b_transformers` | `transformers/Qwen/Qwen3-1.7B@70d244cc86` | 3.868 |
| `llama3.2_3b` | `llama3.2_3b` | `ollama/llama3.2:3b@a80c4f17ac` | 1.767 |
| `llama3.2_3b_mlx` | `llama3.2_3b_mlx` | `mlx/mlx-community/Llama-3.2-3B-Instruct-4bit@7f0dc925e0` | 1.214 |
| `qwen3_4b_mlx` | `qwen3_4b_mlx` | `mlx/mlx-community/Qwen3-4B-Instruct-2507-4bit@50d427756c` | 1.957 |
| `qwen3_8b` | `qwen3_8b` | `ollama/qwen3:8b@500a1f067a` | 2.334 |
| `llama3.1_8b` | `llama3.1_8b` | `ollama/llama3.1:8b@46e0c10c03` | 3.963 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `23bd13063785`; 1267.63 s in all, peak memory 3058.8 MB. `run.json` has the full record.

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
