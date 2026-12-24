<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# q1_graph_answers v2: test run of 2026-12-24

Does a language model answer questions that need more than one text better when it reads what was found through a knowledge graph than when it reads the passages closest in meaning, if both may fill the same number of tokens?

Metric: Answer F1, higher is better, with 95% intervals (10,000 resamples of one question). Margin ±5.0 points; α = 0.05 after Holm, within each group.

## several_steps

600 questions from two_wiki_multihop v1, test split.

| Technique | Answer F1 | 95% interval | Exact match | Evidence found | Answered | Prompt tokens | Median time, ms | Failures | S per question |
|---|---|---|---|---|---|---|---|---|---|
| `passages` (control) | 35.2 | [31.7, 38.8] | 30.2 | 60.9 | 60.0 | 466 | 1,356 | 0 | 1.43 |
| `model_alone` | 20.3 | [17.4, 23.2] | 13.0 | 0.0 | 56.0 | 0 | 213 | 0 | 0.257 |
| `passages_and_words` | 31.9 | [28.3, 35.3] | 26.8 | 59.5 | 57.5 | 471 | 1,492 | 0 | 1.51 |
| `text_graph_neighbourhood` | 35.8 | [32.1, 39.4] | 31.7 | 61.6 | 59.2 | 484 | 1,514 | 0 | 1.48 |
| `text_graph_pagerank` | 40.4 | [36.6, 44.0] | 35.3 | 66.0 | 65.0 | 497 | 1,605 | 0 | 1.58 |
| `text_graph_hybrid` | 34.1 | [30.5, 37.7] | 29.0 | 64.5 | 61.3 | 497 | 1,644 | 0 | 1.66 |
| `gold_graph_neighbourhood` | 64.9 | [61.2, 68.7] | 62.0 | 83.5 | 81.7 | 347 | 1,194 | 0 | 1.13 |

**Head to head,** best first. Read along a row: how that technique does against number 4, in points of Answer F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±5.0 points) · 🟡 too close to call

| # | Technique | Answer F1 | vs 4 |
|---:|---|---:|---|
| 1 | `gold_graph_neighbourhood` | 64.9 | 🟢 +29.7 |
| 2 | `text_graph_pagerank` | 40.4 | 🟢 +5.1 |
| 3 | `text_graph_neighbourhood` | 35.8 | ⚪ +0.6 |
| 4 | `passages` | 35.2 | – |
| 5 | `text_graph_hybrid` | 34.1 | ⚪ −1.1 |
| 6 | `passages_and_words` | 31.9 | 🟡 −3.3 |
| 7 | `model_alone` | 20.3 | 🔴 −14.9 |

<details><summary>The tests behind it: 6 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `gold_graph_neighbourhood` | `passages` | 29.7 | [25.5, 33.9] | 0.0006 | 🟢 better |
| `text_graph_pagerank` | `passages` | 5.1 | [1.1, 9.0] | 0.0460 | 🟢 better |
| `text_graph_neighbourhood` | `passages` | 0.6 | [−3.2, 4.3] | 1.0000 | ⚪ no real difference |
| `passages` | `text_graph_hybrid` | 1.1 | [−2.4, 4.6] | 1.0000 | ⚪ no real difference |
| `passages` | `passages_and_words` | 3.3 | [0.4, 6.4] | 0.0948 | 🟡 too close to call |
| `passages` | `model_alone` | 14.9 | [11.0, 19.0] | 0.0006 | 🟢 better |

</details>

**Decision (better than control).** better than passages: text_graph_pagerank, gold_graph_neighbourhood; worse than passages: model_alone; no real difference to passages (inside ±0.05): text_graph_neighbourhood, text_graph_hybrid; too close to call: passages_and_words.

## How it was run

Rule: Each technique is compared with the closest passages, question by question. It "helps" if its answer F1 is higher and the difference is significant after Holm correction over the six comparisons, and "hurts" if it is lower and significant. If neither, there is "no real difference" when the whole 95% interval of the difference is inside ±5 points, and otherwise it is too close to call. Of those that help, the one with the highest F1 is named, which does not say that it beats the others that help. The share of the evidence found, the tokens read and the time are reported beside it and decide nothing.

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `passages` | `passage_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b` | 77.223 |
| `model_alone` | `model_alone` | `ollama/llama3.1:8b@46e0c10c03` | 0.281 |
| `passages_and_words` | `hybrid_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b` | 0.154 |
| `text_graph_neighbourhood` | `neighbourhood_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b`, `knowledgator/gliner-relex-large-v1.0@4aedc9226a` | 577.537 |
| `text_graph_pagerank` | `pagerank_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b`, `knowledgator/gliner-relex-large-v1.0@4aedc9226a` | 0.303 |
| `text_graph_hybrid` | `hybrid_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b`, `knowledgator/gliner-relex-large-v1.0@4aedc9226a` | 0.304 |
| `gold_graph_neighbourhood` | `neighbourhood_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b` | 3.688 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `f0b1fa464281`; 6095.268 s in all, peak memory 4797.0 MB. `run.json` has the full record.

## Limits

- Every question of this set needs more than one text. Whether a graph helps with questions that one text answers, as the literature doubts, is not tested here.
- Each kind of question counts the same, although the set has three times as many of one kind as of another. With 150 of a kind, a result for one kind alone is a description and not a conclusion.
- Questions answered with yes or no (10% of the set) are left out, because the library's answerer only gives answers that are written in the texts.
- The extractor was given 13 relation names, taken from the 15 most common ones of the dataset. Someone who does not know which relations matter would get a poorer graph.
- gold_graph_neighbourhood is no technique anyone can use. It holds the very facts that the questions were made from, and shows what a graph can do at best.
- The texts searched are those that come with the 600 questions, about 4,000 paragraphs. In a larger collection every search finds less.
- One model of 8 billion parameters answers. A larger one may get more out of plain passages, or out of a graph.
- An answer is compared word by word with one spelling of the right answer, so some right answers count as partly wrong ("American" for "United States"), for every technique alike.
- The model may have read Wikipedia in training. model_alone shows how much it knows without reading.
- community_retriever is left out, because it is made for questions about a whole collection.
- The time to build the graph is in the run record, as the loading time of text_graph_neighbourhood, and not in the time per question. The questions are encoded together before the first one is asked, which is not in it either.

<!-- pager -->

---

↑ [🏁 Benchmark runs: q1_graph_answers](../README.md)

<!-- /pager -->
