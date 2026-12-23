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

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `qwen3_1.7b` − `qwen3_1.7b_default_prompt` | 9.3 | [5.8, 12.7] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b` − `qwen3_1.7b_mlx` | 1.0 | [-1.5, 3.5] | 0.5581 | 1.0000 | no | no |
| `qwen3_1.7b` − `qwen3_1.7b_transformers` | 4.0 | [1.8, 6.5] | 0.0013 | 0.0325 | yes | no |
| `qwen3_1.7b` − `llama3.2_3b` | -1.2 | [-4.2, 1.5] | 0.5027 | 1.0000 | no | no |
| `qwen3_1.7b` − `llama3.2_3b_mlx` | 1.0 | [-2.0, 4.0] | 0.6274 | 1.0000 | no | no |
| `qwen3_1.7b` − `qwen3_4b_mlx` | -2.5 | [-5.5, 0.5] | 0.1635 | 1.0000 | no | no |
| `qwen3_1.7b` − `qwen3_8b` | 0.0 | [-3.0, 3.0] | 1.0000 | 1.0000 | no | no |
| `qwen3_1.7b` − `llama3.1_8b` | -1.2 | [-4.2, 1.8] | 0.5226 | 1.0000 | no | no |
| `qwen3_1.7b_default_prompt` − `qwen3_1.7b_mlx` | -8.3 | [-11.7, -5.0] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_default_prompt` − `qwen3_1.7b_transformers` | -5.2 | [-8.5, -2.2] | 0.0009 | 0.0234 | yes | no |
| `qwen3_1.7b_default_prompt` − `llama3.2_3b` | -10.5 | [-13.8, -7.3] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_default_prompt` − `llama3.2_3b_mlx` | -8.3 | [-11.5, -5.2] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_default_prompt` − `qwen3_4b_mlx` | -11.8 | [-15.3, -8.3] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_default_prompt` − `qwen3_8b` | -9.3 | [-12.5, -6.0] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_default_prompt` − `llama3.1_8b` | -10.5 | [-14.0, -7.3] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_mlx` − `qwen3_1.7b_transformers` | 3.0 | [0.5, 5.5] | 0.0288 | 0.6335 | no | no |
| `qwen3_1.7b_mlx` − `llama3.2_3b` | -2.2 | [-5.0, 0.5] | 0.1596 | 1.0000 | no | no |
| `qwen3_1.7b_mlx` − `llama3.2_3b_mlx` | 0.0 | [-3.0, 3.0] | 1.0000 | 1.0000 | no | no |
| `qwen3_1.7b_mlx` − `qwen3_4b_mlx` | -3.5 | [-6.8, -0.3] | 0.0491 | 0.9819 | no | no |
| `qwen3_1.7b_mlx` − `qwen3_8b` | -1.0 | [-4.0, 2.0] | 0.6263 | 1.0000 | no | no |
| `qwen3_1.7b_mlx` − `llama3.1_8b` | -2.2 | [-5.3, 0.8] | 0.2148 | 1.0000 | no | no |
| `qwen3_1.7b_transformers` − `llama3.2_3b` | -5.2 | [-8.3, -2.3] | 0.0008 | 0.0216 | yes | no |
| `qwen3_1.7b_transformers` − `llama3.2_3b_mlx` | -3.0 | [-5.8, -0.3] | 0.0434 | 0.9113 | no | no |
| `qwen3_1.7b_transformers` − `qwen3_4b_mlx` | -6.5 | [-9.8, -3.5] | 0.0003 | 0.0087 | yes | no |
| `qwen3_1.7b_transformers` − `qwen3_8b` | -4.0 | [-6.8, -1.2] | 0.0091 | 0.2184 | no | no |
| `qwen3_1.7b_transformers` − `llama3.1_8b` | -5.2 | [-8.0, -2.5] | 0.0005 | 0.0140 | yes | no |
| `llama3.2_3b` − `llama3.2_3b_mlx` | 2.2 | [0.3, 4.3] | 0.0547 | 1.0000 | no | no |
| `llama3.2_3b` − `qwen3_4b_mlx` | -1.3 | [-4.2, 1.8] | 0.5232 | 1.0000 | no | no |
| `llama3.2_3b` − `qwen3_8b` | 1.2 | [-1.3, 3.8] | 0.4407 | 1.0000 | no | no |
| `llama3.2_3b` − `llama3.1_8b` | 0.0 | [-3.0, 2.8] | 1.0000 | 1.0000 | no | yes |
| `llama3.2_3b_mlx` − `qwen3_4b_mlx` | -3.5 | [-6.2, -0.7] | 0.0258 | 0.5933 | no | no |
| `llama3.2_3b_mlx` − `qwen3_8b` | -1.0 | [-3.5, 1.5] | 0.5532 | 1.0000 | no | no |
| `llama3.2_3b_mlx` − `llama3.1_8b` | -2.2 | [-5.0, 0.5] | 0.1423 | 1.0000 | no | no |
| `qwen3_4b_mlx` − `qwen3_8b` | 2.5 | [-0.2, 5.2] | 0.1024 | 1.0000 | no | no |
| `qwen3_4b_mlx` − `llama3.1_8b` | 1.3 | [-1.5, 4.0] | 0.4821 | 1.0000 | no | no |
| `qwen3_8b` − `llama3.1_8b` | -1.2 | [-3.7, 1.2] | 0.4305 | 1.0000 | no | no |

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

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `qwen3_1.7b` − `qwen3_1.7b_default_prompt` | -74.2 | [-78.5, -69.8] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b` − `qwen3_1.7b_mlx` | -23.8 | [-28.0, -19.5] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b` − `qwen3_1.7b_transformers` | -23.8 | [-28.0, -19.5] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b` − `llama3.2_3b` | -29.8 | [-34.8, -24.8] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b` − `llama3.2_3b_mlx` | -38.0 | [-43.0, -33.0] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b` − `qwen3_4b_mlx` | -44.0 | [-49.2, -38.8] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b` − `qwen3_8b` | -67.0 | [-71.5, -62.3] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b` − `llama3.1_8b` | -26.5 | [-31.2, -22.0] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_default_prompt` − `qwen3_1.7b_mlx` | 50.5 | [45.5, 55.5] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_default_prompt` − `qwen3_1.7b_transformers` | 50.5 | [45.5, 55.5] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_default_prompt` − `llama3.2_3b` | 44.5 | [39.5, 49.8] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_default_prompt` − `llama3.2_3b_mlx` | 36.2 | [31.3, 41.2] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_default_prompt` − `qwen3_4b_mlx` | 30.2 | [25.0, 35.5] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_default_prompt` − `qwen3_8b` | 7.3 | [2.7, 11.8] | 0.0023 | 0.0184 | yes | no |
| `qwen3_1.7b_default_prompt` − `llama3.1_8b` | 47.8 | [42.8, 53.0] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_mlx` − `qwen3_1.7b_transformers` | 0.0 | [-4.0, 4.2] | 1.0000 | 1.0000 | no | no |
| `qwen3_1.7b_mlx` − `llama3.2_3b` | -6.0 | [-11.5, -0.5] | 0.0463 | 0.3241 | no | no |
| `qwen3_1.7b_mlx` − `llama3.2_3b_mlx` | -14.3 | [-20.0, -8.5] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_mlx` − `qwen3_4b_mlx` | -20.2 | [-26.2, -14.3] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_mlx` − `qwen3_8b` | -43.2 | [-48.8, -37.8] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_mlx` − `llama3.1_8b` | -2.8 | [-8.3, 2.5] | 0.3656 | 1.0000 | no | no |
| `qwen3_1.7b_transformers` − `llama3.2_3b` | -6.0 | [-11.8, -0.3] | 0.0491 | 0.3241 | no | no |
| `qwen3_1.7b_transformers` − `llama3.2_3b_mlx` | -14.3 | [-19.8, -8.8] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_transformers` − `qwen3_4b_mlx` | -20.2 | [-25.8, -14.7] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_transformers` − `qwen3_8b` | -43.2 | [-48.8, -37.8] | 0.0001 | 0.0036 | yes | no |
| `qwen3_1.7b_transformers` − `llama3.1_8b` | -2.8 | [-8.0, 2.3] | 0.3316 | 1.0000 | no | no |
| `llama3.2_3b` − `llama3.2_3b_mlx` | -8.3 | [-12.2, -4.5] | 0.0003 | 0.0036 | yes | no |
| `llama3.2_3b` − `qwen3_4b_mlx` | -14.3 | [-20.2, -8.5] | 0.0001 | 0.0036 | yes | no |
| `llama3.2_3b` − `qwen3_8b` | -37.2 | [-42.5, -32.2] | 0.0001 | 0.0036 | yes | no |
| `llama3.2_3b` − `llama3.1_8b` | 3.2 | [-2.2, 8.5] | 0.2772 | 1.0000 | no | no |
| `llama3.2_3b_mlx` − `qwen3_4b_mlx` | -6.0 | [-11.8, -0.3] | 0.0502 | 0.3241 | no | no |
| `llama3.2_3b_mlx` − `qwen3_8b` | -29.0 | [-34.0, -24.0] | 0.0001 | 0.0036 | yes | no |
| `llama3.2_3b_mlx` − `llama3.1_8b` | 11.5 | [6.5, 16.7] | 0.0002 | 0.0036 | yes | no |
| `qwen3_4b_mlx` − `qwen3_8b` | -23.0 | [-28.0, -18.0] | 0.0001 | 0.0036 | yes | no |
| `qwen3_4b_mlx` − `llama3.1_8b` | 17.5 | [11.8, 23.3] | 0.0001 | 0.0036 | yes | no |
| `qwen3_8b` − `llama3.1_8b` | 40.5 | [35.0, 46.0] | 0.0001 | 0.0036 | yes | no |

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
