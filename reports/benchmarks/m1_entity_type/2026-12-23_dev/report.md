<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# m1_entity_type v2: dev run of 2026-12-23

Which local model and provider should say what type an entity has, both when the right type is among the choices and when none of the choices is right?

Metric: Accuracy, higher is better, with 95% intervals (10,000 resamples of one question). Margin ±3.0 points; α = 0.05 after Holm, within each group.

## type_listed

100 questions from wikiann_en v2, dev split.

| Technique | Accuracy | 95% interval | Unusable answers | Median time, ms | P95 time, ms | Failures | S per question |
|---|---|---|---|---|---|---|---|
| `qwen3_1.7b` (control) | 61.0 | [51.2, 70.0] | 0.0 | 66.6 | 68.5 | 0 | 0.0662 |
| `qwen3_1.7b_mlx` | 47.0 | [37.5, 56.7] | 0.0 | 145 | 152 | 0 | 0.144 |
| `qwen3_1.7b_transformers` | 57.0 | [47.2, 66.3] | 0.0 | 121 | 137 | 0 | 0.126 |
| `llama3.2_3b` | 74.0 | [64.6, 81.6] | 0.0 | 86.9 | 118 | 0 | 0.0957 |
| `llama3.2_3b_mlx` | 72.0 | [62.5, 79.9] | 0.0 | 197 | 220 | 0 | 0.2 |
| `qwen3_4b_mlx` | 70.0 | [60.4, 78.1] | 1.0 | 257 | 268 | 1 | 0.256 |
| `qwen3_8b` | 67.0 | [57.3, 75.4] | 0.0 | 260 | 262 | 0 | 0.255 |
| `llama3.1_8b` | 72.0 | [62.5, 79.9] | 0.0 | 199 | 273 | 0 | 0.216 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Accuracy.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±3.0 points) · 🟡 too close to call

| # | Technique | Accuracy | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 | vs 8 |
|---:|---|---:|---|---|---|---|---|---|---|---|
| 1 | `llama3.2_3b` | 74.0 | – | 🟡 +2.0 | 🟡 +2.0 | 🟡 +4.0 | 🟡 +7.0 | 🟢 +13.0 | 🟢 +17.0 | 🟢 +27.0 |
| 2 | `llama3.2_3b_mlx` | 72.0 | 🟡 −2.0 | – | 🟡 0.0 | 🟡 +2.0 | 🟡 +5.0 | 🟢 +11.0 | 🟢 +15.0 | 🟢 +25.0 |
| 3 | `llama3.1_8b` | 72.0 | 🟡 −2.0 | 🟡 0.0 | – | 🟡 +2.0 | 🟡 +5.0 | 🟢 +11.0 | 🟢 +15.0 | 🟢 +25.0 |
| 4 | `qwen3_4b_mlx` | 70.0 | 🟡 −4.0 | 🟡 −2.0 | 🟡 −2.0 | – | 🟡 +3.0 | 🟢 +9.0 | 🟢 +13.0 | 🟢 +23.0 |
| 5 | `qwen3_8b` | 67.0 | 🟡 −7.0 | 🟡 −5.0 | 🟡 −5.0 | 🟡 −3.0 | – | 🟡 +6.0 | 🟡 +10.0 | 🟢 +20.0 |
| 6 | `qwen3_1.7b` | 61.0 | 🔴 −13.0 | 🔴 −11.0 | 🔴 −11.0 | 🔴 −9.0 | 🟡 −6.0 | – | 🟡 +4.0 | 🟢 +14.0 |
| 7 | `qwen3_1.7b_transformers` | 57.0 | 🔴 −17.0 | 🔴 −15.0 | 🔴 −15.0 | 🔴 −13.0 | 🟡 −10.0 | 🟡 −4.0 | – | 🟡 +10.0 |
| 8 | `qwen3_1.7b_mlx` | 47.0 | 🔴 −27.0 | 🔴 −25.0 | 🔴 −25.0 | 🔴 −23.0 | 🔴 −20.0 | 🔴 −14.0 | 🟡 −10.0 | – |

<details><summary>The tests behind it: 28 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `llama3.2_3b` | `llama3.2_3b_mlx` | 2.0 | [0.0, 5.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `llama3.1_8b` | 2.0 | [−3.0, 8.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_4b_mlx` | 4.0 | [−1.0, 9.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_8b` | 7.0 | [1.0, 13.0] | 0.7307 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_1.7b` | 13.0 | [6.0, 20.0] | 0.0238 | 🟢 better |
| `llama3.2_3b` | `qwen3_1.7b_transformers` | 17.0 | [10.0, 25.0] | 0.0028 | 🟢 better |
| `llama3.2_3b` | `qwen3_1.7b_mlx` | 27.0 | [18.0, 36.0] | 0.0028 | 🟢 better |
| `llama3.2_3b_mlx` | `llama3.1_8b` | 0.0 | [−5.0, 5.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b_mlx` | `qwen3_4b_mlx` | 2.0 | [−2.0, 7.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b_mlx` | `qwen3_8b` | 5.0 | [−1.0, 11.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b_mlx` | `qwen3_1.7b` | 11.0 | [5.0, 18.0] | 0.0464 | 🟢 better |
| `llama3.2_3b_mlx` | `qwen3_1.7b_transformers` | 15.0 | [8.0, 22.0] | 0.0028 | 🟢 better |
| `llama3.2_3b_mlx` | `qwen3_1.7b_mlx` | 25.0 | [17.0, 34.0] | 0.0028 | 🟢 better |
| `llama3.1_8b` | `qwen3_4b_mlx` | 2.0 | [−2.0, 6.0] | 1.0000 | 🟡 too close to call |
| `llama3.1_8b` | `qwen3_8b` | 5.0 | [1.0, 10.0] | 0.7307 | 🟡 too close to call |
| `llama3.1_8b` | `qwen3_1.7b` | 11.0 | [5.0, 17.0] | 0.0198 | 🟢 better |
| `llama3.1_8b` | `qwen3_1.7b_transformers` | 15.0 | [8.0, 22.0] | 0.0042 | 🟢 better |
| `llama3.1_8b` | `qwen3_1.7b_mlx` | 25.0 | [17.0, 34.0] | 0.0028 | 🟢 better |
| `qwen3_4b_mlx` | `qwen3_8b` | 3.0 | [−1.0, 8.0] | 1.0000 | 🟡 too close to call |
| `qwen3_4b_mlx` | `qwen3_1.7b` | 9.0 | [4.0, 15.0] | 0.0464 | 🟢 better |
| `qwen3_4b_mlx` | `qwen3_1.7b_transformers` | 13.0 | [7.0, 20.0] | 0.0060 | 🟢 better |
| `qwen3_4b_mlx` | `qwen3_1.7b_mlx` | 23.0 | [15.0, 31.0] | 0.0028 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b` | 6.0 | [1.0, 12.0] | 0.7307 | 🟡 too close to call |
| `qwen3_8b` | `qwen3_1.7b_transformers` | 10.0 | [4.0, 17.0] | 0.0868 | 🟡 too close to call |
| `qwen3_8b` | `qwen3_1.7b_mlx` | 20.0 | [12.0, 28.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `qwen3_1.7b_transformers` | 4.0 | [1.0, 8.0] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b` | `qwen3_1.7b_mlx` | 14.0 | [7.0, 22.0] | 0.0152 | 🟢 better |
| `qwen3_1.7b_transformers` | `qwen3_1.7b_mlx` | 10.0 | [4.0, 17.0] | 0.0949 | 🟡 too close to call |

</details>

**Decision (no difference detected).** llama3.2_3b leads, but its difference to llama3.2_3b_mlx, qwen3_4b_mlx, qwen3_8b, llama3.1_8b is neither significant nor inside ±0.03: no difference detected at this sample size.

## type_not_listed

100 questions from wikiann_en v2, dev split.

| Technique | Accuracy | 95% interval | Unusable answers | Median time, ms | P95 time, ms | Failures | S per question |
|---|---|---|---|---|---|---|---|
| `qwen3_1.7b` (control) | 81.0 | [72.2, 87.5] | 0.0 | 55.1 | 67.1 | 0 | 0.0573 |
| `qwen3_1.7b_mlx` | 96.0 | [90.2, 98.4] | 0.0 | 144 | 149 | 0 | 0.142 |
| `qwen3_1.7b_transformers` | 84.0 | [75.6, 89.9] | 2.0 | 120 | 245 | 2 | 0.131 |
| `llama3.2_3b` | 43.0 | [33.7, 52.8] | 1.0 | 85.9 | 143 | 1 | 0.0921 |
| `llama3.2_3b_mlx` | 45.0 | [35.6, 54.8] | 0.0 | 196 | 220 | 0 | 0.203 |
| `qwen3_4b_mlx` | 38.0 | [29.1, 47.8] | 30.0 | 260 | 555 | 30 | 0.364 |
| `qwen3_8b` | 82.0 | [73.3, 88.3] | 0.0 | 191 | 261 | 0 | 0.212 |
| `llama3.1_8b` | 34.0 | [25.5, 43.7] | 15.0 | 199 | 322 | 15 | 0.203 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Accuracy.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±3.0 points) · 🟡 too close to call

| # | Technique | Accuracy | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 | vs 8 |
|---:|---|---:|---|---|---|---|---|---|---|---|
| 1 | `qwen3_1.7b_mlx` | 96.0 | – | 🟢 +12.0 | 🟢 +14.0 | 🟢 +15.0 | 🟢 +51.0 | 🟢 +53.0 | 🟢 +58.0 | 🟢 +62.0 |
| 2 | `qwen3_1.7b_transformers` | 84.0 | 🔴 −12.0 | – | 🟡 +2.0 | 🟡 +3.0 | 🟢 +39.0 | 🟢 +41.0 | 🟢 +46.0 | 🟢 +50.0 |
| 3 | `qwen3_8b` | 82.0 | 🔴 −14.0 | 🟡 −2.0 | – | 🟡 +1.0 | 🟢 +37.0 | 🟢 +39.0 | 🟢 +44.0 | 🟢 +48.0 |
| 4 | `qwen3_1.7b` | 81.0 | 🔴 −15.0 | 🟡 −3.0 | 🟡 −1.0 | – | 🟢 +36.0 | 🟢 +38.0 | 🟢 +43.0 | 🟢 +47.0 |
| 5 | `llama3.2_3b_mlx` | 45.0 | 🔴 −51.0 | 🔴 −39.0 | 🔴 −37.0 | 🔴 −36.0 | – | 🟡 +2.0 | 🟡 +7.0 | 🟡 +11.0 |
| 6 | `llama3.2_3b` | 43.0 | 🔴 −53.0 | 🔴 −41.0 | 🔴 −39.0 | 🔴 −38.0 | 🟡 −2.0 | – | 🟡 +5.0 | 🟡 +9.0 |
| 7 | `qwen3_4b_mlx` | 38.0 | 🔴 −58.0 | 🔴 −46.0 | 🔴 −44.0 | 🔴 −43.0 | 🟡 −7.0 | 🟡 −5.0 | – | 🟡 +4.0 |
| 8 | `llama3.1_8b` | 34.0 | 🔴 −62.0 | 🔴 −50.0 | 🔴 −48.0 | 🔴 −47.0 | 🟡 −11.0 | 🟡 −9.0 | 🟡 −4.0 | – |

<details><summary>The tests behind it: 28 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `qwen3_1.7b_mlx` | `qwen3_1.7b_transformers` | 12.0 | [6.0, 19.0] | 0.0036 | 🟢 better |
| `qwen3_1.7b_mlx` | `qwen3_8b` | 14.0 | [6.0, 22.0] | 0.0200 | 🟢 better |
| `qwen3_1.7b_mlx` | `qwen3_1.7b` | 15.0 | [8.0, 23.0] | 0.0036 | 🟢 better |
| `qwen3_1.7b_mlx` | `llama3.2_3b_mlx` | 51.0 | [41.0, 61.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b_mlx` | `llama3.2_3b` | 53.0 | [43.0, 63.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b_mlx` | `qwen3_4b_mlx` | 58.0 | [48.0, 67.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b_mlx` | `llama3.1_8b` | 62.0 | [52.0, 71.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b_transformers` | `qwen3_8b` | 2.0 | [−6.0, 10.0] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b_transformers` | `qwen3_1.7b` | 3.0 | [−3.0, 9.0] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b_transformers` | `llama3.2_3b_mlx` | 39.0 | [28.0, 50.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b_transformers` | `llama3.2_3b` | 41.0 | [30.0, 52.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b_transformers` | `qwen3_4b_mlx` | 46.0 | [36.0, 56.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b_transformers` | `llama3.1_8b` | 50.0 | [39.0, 61.0] | 0.0028 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b` | 1.0 | [−7.0, 9.0] | 1.0000 | 🟡 too close to call |
| `qwen3_8b` | `llama3.2_3b_mlx` | 37.0 | [28.0, 47.0] | 0.0028 | 🟢 better |
| `qwen3_8b` | `llama3.2_3b` | 39.0 | [29.0, 49.0] | 0.0028 | 🟢 better |
| `qwen3_8b` | `qwen3_4b_mlx` | 44.0 | [34.0, 54.0] | 0.0028 | 🟢 better |
| `qwen3_8b` | `llama3.1_8b` | 48.0 | [38.0, 58.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `llama3.2_3b_mlx` | 36.0 | [26.0, 46.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `llama3.2_3b` | 38.0 | [28.0, 48.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `qwen3_4b_mlx` | 43.0 | [34.0, 53.0] | 0.0028 | 🟢 better |
| `qwen3_1.7b` | `llama3.1_8b` | 47.0 | [36.0, 58.0] | 0.0028 | 🟢 better |
| `llama3.2_3b_mlx` | `llama3.2_3b` | 2.0 | [−6.0, 10.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b_mlx` | `qwen3_4b_mlx` | 7.0 | [−3.0, 17.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b_mlx` | `llama3.1_8b` | 11.0 | [1.0, 21.0] | 0.5786 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_4b_mlx` | 5.0 | [−6.0, 16.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `llama3.1_8b` | 9.0 | [−2.0, 20.0] | 1.0000 | 🟡 too close to call |
| `qwen3_4b_mlx` | `llama3.1_8b` | 4.0 | [−7.0, 15.0] | 1.0000 | 🟡 too close to call |

</details>

**Decision (best).** qwen3_1.7b_mlx is ahead of every other technique after Holm correction.

## How it was run

Rule: For each kind of question, the model with the highest accuracy is named if its paired difference to every other is significant after Holm correction. If every model it does not beat is equivalent to it (the whole 95% interval of the difference inside ±3 points), the smallest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size". The time per question is reported beside it and decides nothing.

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `qwen3_1.7b` | `qwen3_1.7b` | `ollama/qwen3:1.7b-q4_K_M@8f68893c68` | 1.373 |
| `qwen3_1.7b_mlx` | `qwen3_1.7b_mlx` | `mlx/mlx-community/Qwen3-1.7B-4bit@3b1b1768f8` | 2.459 |
| `qwen3_1.7b_transformers` | `qwen3_1.7b_transformers` | `transformers/Qwen/Qwen3-1.7B@70d244cc86` | 3.768 |
| `llama3.2_3b` | `llama3.2_3b` | `ollama/llama3.2:3b@a80c4f17ac` | 2.232 |
| `llama3.2_3b_mlx` | `llama3.2_3b_mlx` | `mlx/mlx-community/Llama-3.2-3B-Instruct-4bit@7f0dc925e0` | 1.886 |
| `qwen3_4b_mlx` | `qwen3_4b_mlx` | `mlx/mlx-community/Qwen3-4B-Instruct-2507-4bit@50d427756c` | 1.534 |
| `qwen3_8b` | `qwen3_8b` | `ollama/qwen3:8b@500a1f067a` | 2.167 |
| `llama3.1_8b` | `llama3.1_8b` | `ollama/llama3.1:8b@46e0c10c03` | 3.686 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `f4f747f92c83` with uncommitted changes; 296.002 s in all, peak memory 3247.8 MB. `run.json` has the full record.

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
