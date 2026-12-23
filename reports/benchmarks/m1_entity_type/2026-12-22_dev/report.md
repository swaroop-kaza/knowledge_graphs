<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# m1_entity_type v1: dev run of 2026-12-22

Which local model, provider and prompt should say what type an entity has, both when the right type is among the choices and when none of the choices is right?

Metric: Accuracy, higher is better, with 95% intervals (10,000 resamples of one question). Margin ±3.0 points; α = 0.05 after Holm, within each group.

## type_listed

100 questions from wikiann_en v2, dev split.

| Technique | Accuracy | 95% interval | Unusable answers | Median time, ms | P95 time, ms | Failures | S per question |
|---|---|---|---|---|---|---|---|
| `qwen3_1.7b` (control) | 73.0 | [63.6, 80.7] | 0.0 | 67.4 | 73.2 | 0 | 0.0683 |
| `qwen3_1.7b_default_prompt` | 61.0 | [51.2, 70.0] | 0.0 | 54.3 | 65.5 | 0 | 0.0556 |
| `qwen3_1.7b_mlx` | 71.0 | [61.5, 79.0] | 1.0 | 212 | 223 | 1 | 0.214 |
| `qwen3_1.7b_transformers` | 69.0 | [59.4, 77.2] | 1.0 | 185 | 197 | 1 | 0.189 |
| `llama3.2_3b` | 74.0 | [64.6, 81.6] | 0.0 | 85.4 | 116 | 0 | 0.0946 |
| `llama3.2_3b_mlx` | 72.0 | [62.5, 79.9] | 0.0 | 201 | 226 | 0 | 0.206 |
| `qwen3_4b_mlx` | 70.0 | [60.4, 78.1] | 0.0 | 408 | 416 | 0 | 0.397 |
| `qwen3_8b` | 73.0 | [63.6, 80.7] | 0.0 | 258 | 261 | 0 | 0.26 |
| `llama3.1_8b` | 72.0 | [62.5, 79.9] | 0.0 | 187 | 257 | 0 | 0.209 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Accuracy.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±3.0 points) · 🟡 too close to call

| # | Technique | Accuracy | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 | vs 8 | vs 9 |
|---:|---|---:|---|---|---|---|---|---|---|---|---|
| 1 | `llama3.2_3b` | 74.0 | – | 🟡 +1.0 | 🟡 +1.0 | 🟡 +2.0 | 🟡 +2.0 | 🟡 +3.0 | 🟡 +4.0 | 🟡 +5.0 | 🟢 +13.0 |
| 2 | `qwen3_1.7b` | 73.0 | 🟡 −1.0 | – | 🟡 0.0 | 🟡 +1.0 | 🟡 +1.0 | 🟡 +2.0 | 🟡 +3.0 | 🟡 +4.0 | 🟢 +12.0 |
| 3 | `qwen3_8b` | 73.0 | 🟡 −1.0 | 🟡 0.0 | – | 🟡 +1.0 | 🟡 +1.0 | 🟡 +2.0 | 🟡 +3.0 | 🟡 +4.0 | 🟢 +12.0 |
| 4 | `llama3.2_3b_mlx` | 72.0 | 🟡 −2.0 | 🟡 −1.0 | 🟡 −1.0 | – | 🟡 0.0 | 🟡 +1.0 | 🟡 +2.0 | 🟡 +3.0 | 🟡 +11.0 |
| 5 | `llama3.1_8b` | 72.0 | 🟡 −2.0 | 🟡 −1.0 | 🟡 −1.0 | 🟡 0.0 | – | 🟡 +1.0 | 🟡 +2.0 | 🟡 +3.0 | 🟢 +11.0 |
| 6 | `qwen3_1.7b_mlx` | 71.0 | 🟡 −3.0 | 🟡 −2.0 | 🟡 −2.0 | 🟡 −1.0 | 🟡 −1.0 | – | 🟡 +1.0 | 🟡 +2.0 | 🟡 +10.0 |
| 7 | `qwen3_4b_mlx` | 70.0 | 🟡 −4.0 | 🟡 −3.0 | 🟡 −3.0 | 🟡 −2.0 | 🟡 −2.0 | 🟡 −1.0 | – | 🟡 +1.0 | 🟡 +9.0 |
| 8 | `qwen3_1.7b_transformers` | 69.0 | 🟡 −5.0 | 🟡 −4.0 | 🟡 −4.0 | 🟡 −3.0 | 🟡 −3.0 | 🟡 −2.0 | 🟡 −1.0 | – | 🟡 +8.0 |
| 9 | `qwen3_1.7b_default_prompt` | 61.0 | 🔴 −13.0 | 🔴 −12.0 | 🔴 −12.0 | 🟡 −11.0 | 🔴 −11.0 | 🟡 −10.0 | 🟡 −9.0 | 🟡 −8.0 | – |

<details><summary>The tests behind it: 36 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `llama3.2_3b` | `qwen3_1.7b` | 1.0 | [−3.0, 5.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_8b` | 1.0 | [−4.0, 6.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `llama3.2_3b_mlx` | 2.0 | [0.0, 5.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `llama3.1_8b` | 2.0 | [−3.0, 8.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_1.7b_mlx` | 3.0 | [−1.0, 8.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_4b_mlx` | 4.0 | [1.0, 8.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_1.7b_transformers` | 5.0 | [1.0, 10.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_1.7b_default_prompt` | 13.0 | [6.0, 20.0] | 0.0462 | 🟢 better |
| `qwen3_1.7b` | `qwen3_8b` | 0.0 | [−4.0, 4.0] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b` | `llama3.2_3b_mlx` | 1.0 | [−3.0, 5.0] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b` | `llama3.1_8b` | 1.0 | [−2.0, 5.0] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b` | `qwen3_1.7b_mlx` | 2.0 | [0.0, 5.0] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b` | `qwen3_4b_mlx` | 3.0 | [−1.0, 8.0] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b` | `qwen3_1.7b_transformers` | 4.0 | [1.0, 8.0] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b` | `qwen3_1.7b_default_prompt` | 12.0 | [5.0, 19.0] | 0.0360 | 🟢 better |
| `qwen3_8b` | `llama3.2_3b_mlx` | 1.0 | [−4.0, 6.0] | 1.0000 | 🟡 too close to call |
| `qwen3_8b` | `llama3.1_8b` | 1.0 | [−3.0, 6.0] | 1.0000 | 🟡 too close to call |
| `qwen3_8b` | `qwen3_1.7b_mlx` | 2.0 | [−3.0, 7.0] | 1.0000 | 🟡 too close to call |
| `qwen3_8b` | `qwen3_4b_mlx` | 3.0 | [−2.0, 8.0] | 1.0000 | 🟡 too close to call |
| `qwen3_8b` | `qwen3_1.7b_transformers` | 4.0 | [−1.0, 10.0] | 1.0000 | 🟡 too close to call |
| `qwen3_8b` | `qwen3_1.7b_default_prompt` | 12.0 | [5.0, 19.0] | 0.0442 | 🟢 better |
| `llama3.2_3b_mlx` | `llama3.1_8b` | 0.0 | [−5.0, 5.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b_mlx` | `qwen3_1.7b_mlx` | 1.0 | [−3.0, 5.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b_mlx` | `qwen3_4b_mlx` | 2.0 | [−2.0, 7.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b_mlx` | `qwen3_1.7b_transformers` | 3.0 | [−0.0, 7.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b_mlx` | `qwen3_1.7b_default_prompt` | 11.0 | [5.0, 18.0] | 0.0960 | 🟡 too close to call |
| `llama3.1_8b` | `qwen3_1.7b_mlx` | 1.0 | [−3.0, 5.0] | 1.0000 | 🟡 too close to call |
| `llama3.1_8b` | `qwen3_4b_mlx` | 2.0 | [−3.0, 7.0] | 1.0000 | 🟡 too close to call |
| `llama3.1_8b` | `qwen3_1.7b_transformers` | 3.0 | [−1.0, 8.0] | 1.0000 | 🟡 too close to call |
| `llama3.1_8b` | `qwen3_1.7b_default_prompt` | 11.0 | [5.0, 17.0] | 0.0385 | 🟢 better |
| `qwen3_1.7b_mlx` | `qwen3_4b_mlx` | 1.0 | [−3.0, 5.0] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b_mlx` | `qwen3_1.7b_transformers` | 2.0 | [0.0, 5.0] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b_mlx` | `qwen3_1.7b_default_prompt` | 10.0 | [4.0, 17.0] | 0.1612 | 🟡 too close to call |
| `qwen3_4b_mlx` | `qwen3_1.7b_transformers` | 1.0 | [−3.0, 5.0] | 1.0000 | 🟡 too close to call |
| `qwen3_4b_mlx` | `qwen3_1.7b_default_prompt` | 9.0 | [3.0, 16.0] | 0.2850 | 🟡 too close to call |
| `qwen3_1.7b_transformers` | `qwen3_1.7b_default_prompt` | 8.0 | [2.0, 14.0] | 0.5770 | 🟡 too close to call |

</details>

**Decision (no difference detected).** llama3.2_3b leads, but its difference to qwen3_1.7b, qwen3_1.7b_mlx, qwen3_1.7b_transformers, llama3.2_3b_mlx, qwen3_4b_mlx, qwen3_8b, llama3.1_8b is neither significant nor inside ±0.03: no difference detected at this sample size.

## type_not_listed

100 questions from wikiann_en v2, dev split.

| Technique | Accuracy | 95% interval | Unusable answers | Median time, ms | P95 time, ms | Failures | S per question |
|---|---|---|---|---|---|---|---|
| `qwen3_1.7b` (control) | 5.0 | [2.2, 11.2] | 23.0 | 67.9 | 119 | 23 | 0.0823 |
| `qwen3_1.7b_default_prompt` | 81.0 | [72.2, 87.5] | 0.0 | 53.4 | 63.3 | 0 | 0.0536 |
| `qwen3_1.7b_mlx` | 28.0 | [20.1, 37.5] | 11.0 | 210 | 424 | 11 | 0.236 |
| `qwen3_1.7b_transformers` | 26.0 | [18.4, 35.4] | 19.0 | 185 | 394 | 19 | 0.228 |
| `llama3.2_3b` | 43.0 | [33.7, 52.8] | 1.0 | 84.1 | 140 | 1 | 0.0902 |
| `llama3.2_3b_mlx` | 43.0 | [33.7, 52.8] | 0.0 | 201 | 225 | 0 | 0.21 |
| `qwen3_4b_mlx` | 51.0 | [41.3, 60.6] | 22.0 | 782 | 853 | 22 | 0.613 |
| `qwen3_8b` | 70.0 | [60.4, 78.1] | 4.0 | 259 | 444 | 4 | 0.318 |
| `llama3.1_8b` | 34.0 | [25.5, 43.7] | 15.0 | 184 | 301 | 15 | 0.189 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Accuracy.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±3.0 points) · 🟡 too close to call

| # | Technique | Accuracy | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 | vs 8 | vs 9 |
|---:|---|---:|---|---|---|---|---|---|---|---|---|
| 1 | `qwen3_1.7b_default_prompt` | 81.0 | – | 🟡 +11.0 | 🟢 +30.0 | 🟢 +38.0 | 🟢 +38.0 | 🟢 +47.0 | 🟢 +53.0 | 🟢 +55.0 | 🟢 +76.0 |
| 2 | `qwen3_8b` | 70.0 | 🟡 −11.0 | – | 🟢 +19.0 | 🟢 +27.0 | 🟢 +27.0 | 🟢 +36.0 | 🟢 +42.0 | 🟢 +44.0 | 🟢 +65.0 |
| 3 | `qwen3_4b_mlx` | 51.0 | 🔴 −30.0 | 🔴 −19.0 | – | 🟡 +8.0 | 🟡 +8.0 | 🟡 +17.0 | 🟢 +23.0 | 🟢 +25.0 | 🟢 +46.0 |
| 4 | `llama3.2_3b` | 43.0 | 🔴 −38.0 | 🔴 −27.0 | 🟡 −8.0 | – | 🟡 0.0 | 🟡 +9.0 | 🟡 +15.0 | 🟡 +17.0 | 🟢 +38.0 |
| 5 | `llama3.2_3b_mlx` | 43.0 | 🔴 −38.0 | 🔴 −27.0 | 🟡 −8.0 | 🟡 0.0 | – | 🟡 +9.0 | 🟡 +15.0 | 🟢 +17.0 | 🟢 +38.0 |
| 6 | `llama3.1_8b` | 34.0 | 🔴 −47.0 | 🔴 −36.0 | 🟡 −17.0 | 🟡 −9.0 | 🟡 −9.0 | – | 🟡 +6.0 | 🟡 +8.0 | 🟢 +29.0 |
| 7 | `qwen3_1.7b_mlx` | 28.0 | 🔴 −53.0 | 🔴 −42.0 | 🔴 −23.0 | 🟡 −15.0 | 🟡 −15.0 | 🟡 −6.0 | – | 🟡 +2.0 | 🟢 +23.0 |
| 8 | `qwen3_1.7b_transformers` | 26.0 | 🔴 −55.0 | 🔴 −44.0 | 🔴 −25.0 | 🟡 −17.0 | 🔴 −17.0 | 🟡 −8.0 | 🟡 −2.0 | – | 🟢 +21.0 |
| 9 | `qwen3_1.7b` | 5.0 | 🔴 −76.0 | 🔴 −65.0 | 🔴 −46.0 | 🔴 −38.0 | 🔴 −38.0 | 🔴 −29.0 | 🔴 −23.0 | 🔴 −21.0 | – |

<details><summary>The tests behind it: 36 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `qwen3_1.7b_default_prompt` | `qwen3_8b` | 11.0 | [2.0, 20.0] | 0.3141 | 🟡 too close to call |
| `qwen3_1.7b_default_prompt` | `qwen3_4b_mlx` | 30.0 | [20.0, 40.0] | 0.0036 | 🟢 better |
| `qwen3_1.7b_default_prompt` | `llama3.2_3b` | 38.0 | [28.0, 48.0] | 0.0036 | 🟢 better |
| `qwen3_1.7b_default_prompt` | `llama3.2_3b_mlx` | 38.0 | [28.0, 48.0] | 0.0036 | 🟢 better |
| `qwen3_1.7b_default_prompt` | `llama3.1_8b` | 47.0 | [36.0, 58.0] | 0.0036 | 🟢 better |
| `qwen3_1.7b_default_prompt` | `qwen3_1.7b_mlx` | 53.0 | [43.0, 63.0] | 0.0036 | 🟢 better |
| `qwen3_1.7b_default_prompt` | `qwen3_1.7b_transformers` | 55.0 | [45.0, 65.0] | 0.0036 | 🟢 better |
| `qwen3_1.7b_default_prompt` | `qwen3_1.7b` | 76.0 | [67.0, 84.0] | 0.0036 | 🟢 better |
| `qwen3_8b` | `qwen3_4b_mlx` | 19.0 | [10.0, 29.0] | 0.0060 | 🟢 better |
| `qwen3_8b` | `llama3.2_3b` | 27.0 | [16.0, 38.0] | 0.0036 | 🟢 better |
| `qwen3_8b` | `llama3.2_3b_mlx` | 27.0 | [16.0, 38.0] | 0.0036 | 🟢 better |
| `qwen3_8b` | `llama3.1_8b` | 36.0 | [26.0, 46.0] | 0.0036 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b_mlx` | 42.0 | [31.0, 52.0] | 0.0036 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b_transformers` | 44.0 | [33.0, 54.0] | 0.0036 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b` | 65.0 | [56.0, 74.0] | 0.0036 | 🟢 better |
| `qwen3_4b_mlx` | `llama3.2_3b` | 8.0 | [−3.0, 20.0] | 1.0000 | 🟡 too close to call |
| `qwen3_4b_mlx` | `llama3.2_3b_mlx` | 8.0 | [−3.0, 19.0] | 1.0000 | 🟡 too close to call |
| `qwen3_4b_mlx` | `llama3.1_8b` | 17.0 | [6.0, 28.0] | 0.0732 | 🟡 too close to call |
| `qwen3_4b_mlx` | `qwen3_1.7b_mlx` | 23.0 | [12.0, 34.0] | 0.0036 | 🟢 better |
| `qwen3_4b_mlx` | `qwen3_1.7b_transformers` | 25.0 | [14.0, 36.0] | 0.0036 | 🟢 better |
| `qwen3_4b_mlx` | `qwen3_1.7b` | 46.0 | [36.0, 56.0] | 0.0036 | 🟢 better |
| `llama3.2_3b` | `llama3.2_3b_mlx` | 0.0 | [−8.0, 8.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `llama3.1_8b` | 9.0 | [−2.0, 20.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_1.7b_mlx` | 15.0 | [5.0, 25.0] | 0.1040 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_1.7b_transformers` | 17.0 | [6.0, 28.0] | 0.0546 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_1.7b` | 38.0 | [28.0, 48.0] | 0.0036 | 🟢 better |
| `llama3.2_3b_mlx` | `llama3.1_8b` | 9.0 | [−1.0, 20.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b_mlx` | `qwen3_1.7b_mlx` | 15.0 | [5.0, 25.0] | 0.0847 | 🟡 too close to call |
| `llama3.2_3b_mlx` | `qwen3_1.7b_transformers` | 17.0 | [7.0, 27.0] | 0.0126 | 🟢 better |
| `llama3.2_3b_mlx` | `qwen3_1.7b` | 38.0 | [28.0, 48.0] | 0.0036 | 🟢 better |
| `llama3.1_8b` | `qwen3_1.7b_mlx` | 6.0 | [−4.0, 16.0] | 1.0000 | 🟡 too close to call |
| `llama3.1_8b` | `qwen3_1.7b_transformers` | 8.0 | [−1.0, 17.0] | 1.0000 | 🟡 too close to call |
| `llama3.1_8b` | `qwen3_1.7b` | 29.0 | [19.0, 39.0] | 0.0036 | 🟢 better |
| `qwen3_1.7b_mlx` | `qwen3_1.7b_transformers` | 2.0 | [−6.0, 10.0] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b_mlx` | `qwen3_1.7b` | 23.0 | [15.0, 32.0] | 0.0036 | 🟢 better |
| `qwen3_1.7b_transformers` | `qwen3_1.7b` | 21.0 | [13.0, 29.0] | 0.0036 | 🟢 better |

</details>

**Decision (no difference detected).** qwen3_1.7b_default_prompt leads, but its difference to qwen3_8b is neither significant nor inside ±0.03: no difference detected at this sample size.

## How it was run

Rule: For each kind of question, the model with the highest accuracy is named if its paired difference to every other is significant after Holm correction. If every model it does not beat is equivalent to it (the whole 95% interval of the difference inside ±3 points), the smallest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size". The time per question is reported beside it and decides nothing.

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `qwen3_1.7b` | `qwen3_1.7b` | `ollama/qwen3:1.7b-q4_K_M@8f68893c68` | 0.089 |
| `qwen3_1.7b_default_prompt` | `qwen3_1.7b_default_prompt` | `ollama/qwen3:1.7b-q4_K_M@8f68893c68` | 0.026 |
| `qwen3_1.7b_mlx` | `qwen3_1.7b_mlx` | `mlx/mlx-community/Qwen3-1.7B-4bit@3b1b1768f8` | 1.95 |
| `qwen3_1.7b_transformers` | `qwen3_1.7b_transformers` | `transformers/Qwen/Qwen3-1.7B@70d244cc86` | 2.474 |
| `llama3.2_3b` | `llama3.2_3b` | `ollama/llama3.2:3b@a80c4f17ac` | 2.25 |
| `llama3.2_3b_mlx` | `llama3.2_3b_mlx` | `mlx/mlx-community/Llama-3.2-3B-Instruct-4bit@7f0dc925e0` | 1.898 |
| `qwen3_4b_mlx` | `qwen3_4b_mlx` | `mlx/mlx-community/Qwen3-4B-Instruct-2507-4bit@50d427756c` | 1.782 |
| `qwen3_8b` | `qwen3_8b` | `ollama/qwen3:8b@500a1f067a` | 2.468 |
| `llama3.1_8b` | `llama3.1_8b` | `ollama/llama3.1:8b@46e0c10c03` | 3.933 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `f2f5874c0324` with uncommitted changes; 388.879 s in all, peak memory 3355.6 MB. `run.json` has the full record.

## Limits

- One prompt task of five. entity_label, next_entity, relation_statement and relation_type need gold answers that are not on disk (Text2KGBench, WebNLG).
- Three types only, and one mention per sentence, from WikiANN's English Wikipedia sentences. A model may have seen them in training.
- WikiANN's types were derived automatically from Wikipedia links, so some right answers are counted as wrong, for every model alike.
- "None fits" is made by taking the right type out of the list. A real text also has things of kinds the list never had, which may be harder or easier.
- deepseek-r1:8b is left out. It reasons before each answer and took about 5 seconds per question in a trial, 25 to 100 times as long as the others.
- Temperature 0, although the makers of Qwen3 and Llama recommend sampling, so that a run can be repeated.
- One run on one machine, one question at a time, with nothing else running. The precision of the weights differs between providers (4-bit in Ollama and MLX, full in Transformers).
- Transformers is given the graphics processor. Its provider in this library stays on the processor unless told otherwise, where a trial took more than a second per question.

<!-- pager -->

---

↑ [🏁 Benchmark runs: m1_entity_type](../README.md)

<!-- /pager -->
