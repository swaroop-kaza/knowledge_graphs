<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# m1_entity_type v1: test run of 2026-12-23

Which local model, provider and prompt should say what type an entity has, both when the right type is among the choices and when none of the choices is right?

Metric: Accuracy, higher is better, with 95% intervals (10,000 resamples of one question). Margin ±3.0 points; α = 0.05 after Holm, within each group.

## type_listed

400 questions from wikiann_en v2, test split.

| Technique | Accuracy | 95% interval | Unusable answers | Median time, ms | P95 time, ms | Failures | S per question |
|---|---|---|---|---|---|---|---|
| `qwen3_1.7b` (control) | 77.5 | [73.2, 81.3] | 0.2 | 67.6 | 71.1 | 1 | 0.0681 |
| `qwen3_1.7b_default_prompt` | 68.2 | [63.5, 72.6] | 0.0 | 66 | 68.2 | 0 | 0.0657 |
| `qwen3_1.7b_mlx` | 76.5 | [72.1, 80.4] | 0.5 | 203 | 212 | 2 | 0.204 |
| `qwen3_1.7b_transformers` | 73.5 | [69.0, 77.6] | 0.0 | 189 | 203 | 0 | 0.19 |
| `llama3.2_3b` | 78.8 | [74.5, 82.5] | 0.0 | 88.6 | 125 | 0 | 0.0985 |
| `llama3.2_3b_mlx` | 76.5 | [72.1, 80.4] | 0.0 | 208 | 231 | 0 | 0.21 |
| `qwen3_4b_mlx` | 80.0 | [75.8, 83.6] | 0.2 | 421 | 477 | 1 | 0.423 |
| `qwen3_8b` | 77.5 | [73.2, 81.3] | 0.5 | 264 | 329 | 2 | 0.269 |
| `llama3.1_8b` | 78.8 | [74.5, 82.5] | 0.0 | 187 | 257 | 0 | 0.211 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Accuracy.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±3.0 points) · 🟡 too close to call

| # | Technique | Accuracy | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 | vs 8 | vs 9 |
|---:|---|---:|---|---|---|---|---|---|---|---|---|
| 1 | `qwen3_4b_mlx` | 80.0 | – | 🟡 +1.3 | 🟡 +1.3 | 🟡 +2.5 | 🟡 +2.5 | 🟡 +3.5 | 🟡 +3.5 | 🟢 +6.5 | 🟢 +11.8 |
| 2 | `llama3.2_3b` | 78.8 | 🟡 −1.3 | – | ⚪ 0.0 | 🟡 +1.2 | 🟡 +1.2 | 🟡 +2.2 | 🟡 +2.2 | 🟢 +5.2 | 🟢 +10.5 |
| 3 | `llama3.1_8b` | 78.8 | 🟡 −1.3 | ⚪ 0.0 | – | 🟡 +1.2 | 🟡 +1.2 | 🟡 +2.2 | 🟡 +2.2 | 🟢 +5.2 | 🟢 +10.5 |
| 4 | `qwen3_1.7b` | 77.5 | 🟡 −2.5 | 🟡 −1.2 | 🟡 −1.2 | – | 🟡 0.0 | 🟡 +1.0 | 🟡 +1.0 | 🟢 +4.0 | 🟢 +9.3 |
| 5 | `qwen3_8b` | 77.5 | 🟡 −2.5 | 🟡 −1.2 | 🟡 −1.2 | 🟡 0.0 | – | 🟡 +1.0 | 🟡 +1.0 | 🟡 +4.0 | 🟢 +9.3 |
| 6 | `qwen3_1.7b_mlx` | 76.5 | 🟡 −3.5 | 🟡 −2.2 | 🟡 −2.2 | 🟡 −1.0 | 🟡 −1.0 | – | 🟡 0.0 | 🟡 +3.0 | 🟢 +8.3 |
| 7 | `llama3.2_3b_mlx` | 76.5 | 🟡 −3.5 | 🟡 −2.2 | 🟡 −2.2 | 🟡 −1.0 | 🟡 −1.0 | 🟡 0.0 | – | 🟡 +3.0 | 🟢 +8.3 |
| 8 | `qwen3_1.7b_transformers` | 73.5 | 🔴 −6.5 | 🔴 −5.2 | 🔴 −5.2 | 🔴 −4.0 | 🟡 −4.0 | 🟡 −3.0 | 🟡 −3.0 | – | 🟢 +5.2 |
| 9 | `qwen3_1.7b_default_prompt` | 68.2 | 🔴 −11.8 | 🔴 −10.5 | 🔴 −10.5 | 🔴 −9.3 | 🔴 −9.3 | 🔴 −8.3 | 🔴 −8.3 | 🔴 −5.2 | – |

<details><summary>The tests behind it: 36 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `qwen3_4b_mlx` | `llama3.2_3b` | 1.3 | [−1.8, 4.2] | 1.0000 | 🟡 too close to call |
| `qwen3_4b_mlx` | `llama3.1_8b` | 1.3 | [−1.5, 4.0] | 1.0000 | 🟡 too close to call |
| `qwen3_4b_mlx` | `qwen3_1.7b` | 2.5 | [−0.5, 5.5] | 1.0000 | 🟡 too close to call |
| `qwen3_4b_mlx` | `qwen3_8b` | 2.5 | [−0.2, 5.2] | 1.0000 | 🟡 too close to call |
| `qwen3_4b_mlx` | `qwen3_1.7b_mlx` | 3.5 | [0.3, 6.8] | 0.9819 | 🟡 too close to call |
| `qwen3_4b_mlx` | `llama3.2_3b_mlx` | 3.5 | [0.7, 6.2] | 0.5933 | 🟡 too close to call |
| `qwen3_4b_mlx` | `qwen3_1.7b_transformers` | 6.5 | [3.5, 9.8] | 0.0087 | 🟢 better |
| `qwen3_4b_mlx` | `qwen3_1.7b_default_prompt` | 11.8 | [8.3, 15.3] | 0.0036 | 🟢 better |
| `llama3.2_3b` | `llama3.1_8b` | 0.0 | [−3.0, 2.8] | 1.0000 | ⚪ no real difference |
| `llama3.2_3b` | `qwen3_1.7b` | 1.2 | [−1.5, 4.2] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_8b` | 1.2 | [−1.3, 3.8] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_1.7b_mlx` | 2.2 | [−0.5, 5.0] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `llama3.2_3b_mlx` | 2.2 | [0.3, 4.3] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_1.7b_transformers` | 5.2 | [2.3, 8.3] | 0.0216 | 🟢 better |
| `llama3.2_3b` | `qwen3_1.7b_default_prompt` | 10.5 | [7.3, 13.8] | 0.0036 | 🟢 better |
| `llama3.1_8b` | `qwen3_1.7b` | 1.2 | [−1.8, 4.2] | 1.0000 | 🟡 too close to call |
| `llama3.1_8b` | `qwen3_8b` | 1.2 | [−1.2, 3.7] | 1.0000 | 🟡 too close to call |
| `llama3.1_8b` | `qwen3_1.7b_mlx` | 2.2 | [−0.8, 5.3] | 1.0000 | 🟡 too close to call |
| `llama3.1_8b` | `llama3.2_3b_mlx` | 2.2 | [−0.5, 5.0] | 1.0000 | 🟡 too close to call |
| `llama3.1_8b` | `qwen3_1.7b_transformers` | 5.2 | [2.5, 8.0] | 0.0140 | 🟢 better |
| `llama3.1_8b` | `qwen3_1.7b_default_prompt` | 10.5 | [7.3, 14.0] | 0.0036 | 🟢 better |
| `qwen3_1.7b` | `qwen3_8b` | 0.0 | [−3.0, 3.0] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b` | `qwen3_1.7b_mlx` | 1.0 | [−1.5, 3.5] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b` | `llama3.2_3b_mlx` | 1.0 | [−2.0, 4.0] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b` | `qwen3_1.7b_transformers` | 4.0 | [1.8, 6.5] | 0.0325 | 🟢 better |
| `qwen3_1.7b` | `qwen3_1.7b_default_prompt` | 9.3 | [5.8, 12.7] | 0.0036 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b_mlx` | 1.0 | [−2.0, 4.0] | 1.0000 | 🟡 too close to call |
| `qwen3_8b` | `llama3.2_3b_mlx` | 1.0 | [−1.5, 3.5] | 1.0000 | 🟡 too close to call |
| `qwen3_8b` | `qwen3_1.7b_transformers` | 4.0 | [1.2, 6.8] | 0.2184 | 🟡 too close to call |
| `qwen3_8b` | `qwen3_1.7b_default_prompt` | 9.3 | [6.0, 12.5] | 0.0036 | 🟢 better |
| `qwen3_1.7b_mlx` | `llama3.2_3b_mlx` | 0.0 | [−3.0, 3.0] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b_mlx` | `qwen3_1.7b_transformers` | 3.0 | [0.5, 5.5] | 0.6335 | 🟡 too close to call |
| `qwen3_1.7b_mlx` | `qwen3_1.7b_default_prompt` | 8.3 | [5.0, 11.7] | 0.0036 | 🟢 better |
| `llama3.2_3b_mlx` | `qwen3_1.7b_transformers` | 3.0 | [0.3, 5.8] | 0.9113 | 🟡 too close to call |
| `llama3.2_3b_mlx` | `qwen3_1.7b_default_prompt` | 8.3 | [5.2, 11.5] | 0.0036 | 🟢 better |
| `qwen3_1.7b_transformers` | `qwen3_1.7b_default_prompt` | 5.2 | [2.2, 8.5] | 0.0234 | 🟢 better |

</details>

**Decision (no difference detected).** qwen3_4b_mlx leads, but its difference to qwen3_1.7b, qwen3_1.7b_mlx, llama3.2_3b, llama3.2_3b_mlx, qwen3_8b, llama3.1_8b is neither significant nor inside ±0.03: no difference detected at this sample size.

## type_not_listed

400 questions from wikiann_en v2, test split.

| Technique | Accuracy | 95% interval | Unusable answers | Median time, ms | P95 time, ms | Failures | S per question |
|---|---|---|---|---|---|---|---|
| `qwen3_1.7b` (control) | 7.0 | [4.9, 9.9] | 18.2 | 68.2 | 120 | 73 | 0.0808 |
| `qwen3_1.7b_default_prompt` | 81.2 | [77.1, 84.8] | 0.0 | 55.4 | 67 | 0 | 0.059 |
| `qwen3_1.7b_mlx` | 30.8 | [26.4, 35.4] | 14.0 | 215 | 457 | 56 | 0.255 |
| `qwen3_1.7b_transformers` | 30.8 | [26.4, 35.4] | 16.5 | 184 | 393 | 66 | 0.219 |
| `llama3.2_3b` | 36.8 | [32.2, 41.6] | 1.2 | 86.5 | 144 | 5 | 0.0932 |
| `llama3.2_3b_mlx` | 45.0 | [40.2, 49.9] | 1.2 | 213 | 250 | 5 | 0.223 |
| `qwen3_4b_mlx` | 51.0 | [46.1, 55.9] | 23.2 | 787 | 873 | 93 | 0.631 |
| `qwen3_8b` | 74.0 | [69.5, 78.1] | 2.5 | 261 | 450 | 10 | 0.32 |
| `llama3.1_8b` | 33.5 | [29.1, 38.3] | 17.8 | 186 | 305 | 71 | 0.204 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Accuracy.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±3.0 points) · 🟡 too close to call

| # | Technique | Accuracy | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 | vs 7 | vs 8 | vs 9 |
|---:|---|---:|---|---|---|---|---|---|---|---|---|
| 1 | `qwen3_1.7b_default_prompt` | 81.2 | – | 🟢 +7.3 | 🟢 +30.2 | 🟢 +36.2 | 🟢 +44.5 | 🟢 +47.8 | 🟢 +50.5 | 🟢 +50.5 | 🟢 +74.2 |
| 2 | `qwen3_8b` | 74.0 | 🔴 −7.3 | – | 🟢 +23.0 | 🟢 +29.0 | 🟢 +37.2 | 🟢 +40.5 | 🟢 +43.2 | 🟢 +43.2 | 🟢 +67.0 |
| 3 | `qwen3_4b_mlx` | 51.0 | 🔴 −30.2 | 🔴 −23.0 | – | 🟡 +6.0 | 🟢 +14.3 | 🟢 +17.5 | 🟢 +20.2 | 🟢 +20.2 | 🟢 +44.0 |
| 4 | `llama3.2_3b_mlx` | 45.0 | 🔴 −36.2 | 🔴 −29.0 | 🟡 −6.0 | – | 🟢 +8.3 | 🟢 +11.5 | 🟢 +14.3 | 🟢 +14.3 | 🟢 +38.0 |
| 5 | `llama3.2_3b` | 36.8 | 🔴 −44.5 | 🔴 −37.2 | 🔴 −14.3 | 🔴 −8.3 | – | 🟡 +3.2 | 🟡 +6.0 | 🟡 +6.0 | 🟢 +29.8 |
| 6 | `llama3.1_8b` | 33.5 | 🔴 −47.8 | 🔴 −40.5 | 🔴 −17.5 | 🔴 −11.5 | 🟡 −3.2 | – | 🟡 +2.8 | 🟡 +2.8 | 🟢 +26.5 |
| 7 | `qwen3_1.7b_mlx` | 30.8 | 🔴 −50.5 | 🔴 −43.2 | 🔴 −20.2 | 🔴 −14.3 | 🟡 −6.0 | 🟡 −2.8 | – | 🟡 0.0 | 🟢 +23.8 |
| 8 | `qwen3_1.7b_transformers` | 30.8 | 🔴 −50.5 | 🔴 −43.2 | 🔴 −20.2 | 🔴 −14.3 | 🟡 −6.0 | 🟡 −2.8 | 🟡 0.0 | – | 🟢 +23.8 |
| 9 | `qwen3_1.7b` | 7.0 | 🔴 −74.2 | 🔴 −67.0 | 🔴 −44.0 | 🔴 −38.0 | 🔴 −29.8 | 🔴 −26.5 | 🔴 −23.8 | 🔴 −23.8 | – |

<details><summary>The tests behind it: 36 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `qwen3_1.7b_default_prompt` | `qwen3_8b` | 7.3 | [2.7, 11.8] | 0.0184 | 🟢 better |
| `qwen3_1.7b_default_prompt` | `qwen3_4b_mlx` | 30.2 | [25.0, 35.5] | 0.0036 | 🟢 better |
| `qwen3_1.7b_default_prompt` | `llama3.2_3b_mlx` | 36.2 | [31.3, 41.2] | 0.0036 | 🟢 better |
| `qwen3_1.7b_default_prompt` | `llama3.2_3b` | 44.5 | [39.5, 49.8] | 0.0036 | 🟢 better |
| `qwen3_1.7b_default_prompt` | `llama3.1_8b` | 47.8 | [42.8, 53.0] | 0.0036 | 🟢 better |
| `qwen3_1.7b_default_prompt` | `qwen3_1.7b_mlx` | 50.5 | [45.5, 55.5] | 0.0036 | 🟢 better |
| `qwen3_1.7b_default_prompt` | `qwen3_1.7b_transformers` | 50.5 | [45.5, 55.5] | 0.0036 | 🟢 better |
| `qwen3_1.7b_default_prompt` | `qwen3_1.7b` | 74.2 | [69.8, 78.5] | 0.0036 | 🟢 better |
| `qwen3_8b` | `qwen3_4b_mlx` | 23.0 | [18.0, 28.0] | 0.0036 | 🟢 better |
| `qwen3_8b` | `llama3.2_3b_mlx` | 29.0 | [24.0, 34.0] | 0.0036 | 🟢 better |
| `qwen3_8b` | `llama3.2_3b` | 37.2 | [32.2, 42.5] | 0.0036 | 🟢 better |
| `qwen3_8b` | `llama3.1_8b` | 40.5 | [35.0, 46.0] | 0.0036 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b_mlx` | 43.2 | [37.8, 48.8] | 0.0036 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b_transformers` | 43.2 | [37.8, 48.8] | 0.0036 | 🟢 better |
| `qwen3_8b` | `qwen3_1.7b` | 67.0 | [62.3, 71.5] | 0.0036 | 🟢 better |
| `qwen3_4b_mlx` | `llama3.2_3b_mlx` | 6.0 | [0.3, 11.8] | 0.3241 | 🟡 too close to call |
| `qwen3_4b_mlx` | `llama3.2_3b` | 14.3 | [8.5, 20.2] | 0.0036 | 🟢 better |
| `qwen3_4b_mlx` | `llama3.1_8b` | 17.5 | [11.8, 23.3] | 0.0036 | 🟢 better |
| `qwen3_4b_mlx` | `qwen3_1.7b_mlx` | 20.2 | [14.3, 26.2] | 0.0036 | 🟢 better |
| `qwen3_4b_mlx` | `qwen3_1.7b_transformers` | 20.2 | [14.7, 25.8] | 0.0036 | 🟢 better |
| `qwen3_4b_mlx` | `qwen3_1.7b` | 44.0 | [38.8, 49.2] | 0.0036 | 🟢 better |
| `llama3.2_3b_mlx` | `llama3.2_3b` | 8.3 | [4.5, 12.2] | 0.0036 | 🟢 better |
| `llama3.2_3b_mlx` | `llama3.1_8b` | 11.5 | [6.5, 16.7] | 0.0036 | 🟢 better |
| `llama3.2_3b_mlx` | `qwen3_1.7b_mlx` | 14.3 | [8.5, 20.0] | 0.0036 | 🟢 better |
| `llama3.2_3b_mlx` | `qwen3_1.7b_transformers` | 14.3 | [8.8, 19.8] | 0.0036 | 🟢 better |
| `llama3.2_3b_mlx` | `qwen3_1.7b` | 38.0 | [33.0, 43.0] | 0.0036 | 🟢 better |
| `llama3.2_3b` | `llama3.1_8b` | 3.2 | [−2.2, 8.5] | 1.0000 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_1.7b_mlx` | 6.0 | [0.5, 11.5] | 0.3241 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_1.7b_transformers` | 6.0 | [0.3, 11.8] | 0.3241 | 🟡 too close to call |
| `llama3.2_3b` | `qwen3_1.7b` | 29.8 | [24.8, 34.8] | 0.0036 | 🟢 better |
| `llama3.1_8b` | `qwen3_1.7b_mlx` | 2.8 | [−2.5, 8.3] | 1.0000 | 🟡 too close to call |
| `llama3.1_8b` | `qwen3_1.7b_transformers` | 2.8 | [−2.3, 8.0] | 1.0000 | 🟡 too close to call |
| `llama3.1_8b` | `qwen3_1.7b` | 26.5 | [22.0, 31.2] | 0.0036 | 🟢 better |
| `qwen3_1.7b_mlx` | `qwen3_1.7b_transformers` | 0.0 | [−4.0, 4.2] | 1.0000 | 🟡 too close to call |
| `qwen3_1.7b_mlx` | `qwen3_1.7b` | 23.8 | [19.5, 28.0] | 0.0036 | 🟢 better |
| `qwen3_1.7b_transformers` | `qwen3_1.7b` | 23.8 | [19.5, 28.0] | 0.0036 | 🟢 better |

</details>

**Decision (best).** qwen3_1.7b_default_prompt is ahead of every other technique after Holm correction.

## How it was run

Rule: For each kind of question, the model with the highest accuracy is named if its paired difference to every other is significant after Holm correction. If every model it does not beat is equivalent to it (the whole 95% interval of the difference inside ±3 points), the smallest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size". The time per question is reported beside it and decides nothing.

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `qwen3_1.7b` | `qwen3_1.7b` | `ollama/qwen3:1.7b-q4_K_M@8f68893c68` | 1.43 |
| `qwen3_1.7b_default_prompt` | `qwen3_1.7b_default_prompt` | `ollama/qwen3:1.7b-q4_K_M@8f68893c68` | 0.06 |
| `qwen3_1.7b_mlx` | `qwen3_1.7b_mlx` | `mlx/mlx-community/Qwen3-1.7B-4bit@3b1b1768f8` | 2.89 |
| `qwen3_1.7b_transformers` | `qwen3_1.7b_transformers` | `transformers/Qwen/Qwen3-1.7B@70d244cc86` | 5.476 |
| `llama3.2_3b` | `llama3.2_3b` | `ollama/llama3.2:3b@a80c4f17ac` | 2.431 |
| `llama3.2_3b_mlx` | `llama3.2_3b_mlx` | `mlx/mlx-community/Llama-3.2-3B-Instruct-4bit@7f0dc925e0` | 3.068 |
| `qwen3_4b_mlx` | `qwen3_4b_mlx` | `mlx/mlx-community/Qwen3-4B-Instruct-2507-4bit@50d427756c` | 2.454 |
| `qwen3_8b` | `qwen3_8b` | `ollama/qwen3:8b@500a1f067a` | 3.5 |
| `llama3.1_8b` | `llama3.1_8b` | `ollama/llama3.1:8b@46e0c10c03` | 4.167 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `f4f747f92c83`; 1556.476 s in all, peak memory 2949.6 MB. `run.json` has the full record.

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
