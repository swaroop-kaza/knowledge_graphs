<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# q1_graph_answers v1: test run of 2026-12-24

> ❌ **Not valid, decides nothing.** The graphics chip ran out of memory while the first technique was answering, and returned wrong search vectors without an error. Repeated with nothing else on the chip, the closest passages differ for 193 of the 600 questions, and hold 61% of the evidence instead of the 39% measured here. The control finds its passages by these vectors alone, so the lead of the others is probably too large. Version 2 repeats the test with 600 other questions. The numbers and the decision below are kept as they were written, and must not be used.

Does a language model answer questions that need more than one text better when it reads what was found through a knowledge graph than when it reads the passages closest in meaning, if both may fill the same number of tokens?

Metric: Answer F1, higher is better, with 95% intervals (10,000 resamples of one question). Margin ±5.0 points; α = 0.05 after Holm, within each group.

## several_steps

600 questions from two_wiki_multihop v1, test split.

| Technique | Answer F1 | 95% interval | Exact match | Evidence found | Answered | Prompt tokens | Median time, ms | Failures | S per question |
|---|---|---|---|---|---|---|---|---|---|
| `passages` (control) | 20.4 | [17.4, 23.5] | 16.3 | 38.7 | 38.8 | 464 | 2,370 | 0 | 2.9 |
| `model_alone` | 22.2 | [19.3, 25.1] | 14.3 | 0.0 | 55.5 | 0 | 213 | 0 | 0.25 |
| `passages_and_words` | 29.6 | [26.2, 33.2] | 25.3 | 52.3 | 54.8 | 471 | 1,500 | 0 | 1.56 |
| `text_graph_neighbourhood` | 35.6 | [32.0, 39.3] | 31.3 | 59.0 | 61.5 | 475 | 1,497 | 0 | 1.47 |
| `text_graph_pagerank` | 39.7 | [36.0, 43.4] | 35.5 | 63.9 | 67.3 | 497 | 1,534 | 0 | 1.51 |
| `text_graph_hybrid` | 37.3 | [33.6, 41.0] | 32.3 | 62.2 | 63.3 | 496 | 1,593 | 0 | 1.61 |
| `gold_graph_neighbourhood` | 66.5 | [62.7, 70.1] | 64.3 | 82.3 | 80.3 | 342 | 1,131 | 0 | 1.09 |

**Head to head,** best first. Read along a row: how that technique does against number 7, in points of Answer F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±5.0 points) · 🟡 too close to call

| # | Technique | Answer F1 | vs 7 |
|---:|---|---:|---|
| 1 | `gold_graph_neighbourhood` | 66.5 | 🟢 +46.1 |
| 2 | `text_graph_pagerank` | 39.7 | 🟢 +19.3 |
| 3 | `text_graph_hybrid` | 37.3 | 🟢 +16.9 |
| 4 | `text_graph_neighbourhood` | 35.6 | 🟢 +15.2 |
| 5 | `passages_and_words` | 29.6 | 🟢 +9.2 |
| 6 | `model_alone` | 22.2 | 🟡 +1.8 |
| 7 | `passages` | 20.4 | – |

<details><summary>The tests behind it: 6 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `gold_graph_neighbourhood` | `passages` | 46.1 | [41.7, 50.3] | 0.0006 | 🟢 better |
| `text_graph_pagerank` | `passages` | 19.3 | [15.2, 23.4] | 0.0006 | 🟢 better |
| `text_graph_hybrid` | `passages` | 16.9 | [12.9, 21.0] | 0.0006 | 🟢 better |
| `text_graph_neighbourhood` | `passages` | 15.2 | [11.3, 19.3] | 0.0006 | 🟢 better |
| `passages_and_words` | `passages` | 9.2 | [6.0, 12.5] | 0.0006 | 🟢 better |
| `model_alone` | `passages` | 1.8 | [−2.2, 5.8] | 0.3843 | 🟡 too close to call |

</details>

**Decision (better than control).** better than passages: passages_and_words, text_graph_neighbourhood, text_graph_pagerank, text_graph_hybrid, gold_graph_neighbourhood; too close to call: model_alone.

## How it was run

Rule: Each technique is compared with the closest passages, question by question. It "helps" if its answer F1 is higher and the difference is significant after Holm correction over the six comparisons, and "hurts" if it is lower and significant. If neither, there is "no real difference" when the whole 95% interval of the difference is inside ±5 points, and otherwise it is too close to call. Of those that help, the one with the highest F1 is named, which does not say that it beats the others that help. The share of the evidence found, the tokens read and the time are reported beside it and decide nothing.

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `passages` | `passage_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b` | 90.98 |
| `model_alone` | `model_alone` | `ollama/llama3.1:8b@46e0c10c03` | 1.042 |
| `passages_and_words` | `hybrid_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b` | 0.186 |
| `text_graph_neighbourhood` | `neighbourhood_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b`, `knowledgator/gliner-relex-large-v1.0@4aedc9226a` | 608.753 |
| `text_graph_pagerank` | `pagerank_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b`, `knowledgator/gliner-relex-large-v1.0@4aedc9226a` | 0.322 |
| `text_graph_hybrid` | `hybrid_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b`, `knowledgator/gliner-relex-large-v1.0@4aedc9226a` | 0.311 |
| `gold_graph_neighbourhood` | `neighbourhood_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b` | 21.6 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `33796b060dd1`; 6970.716 s in all, peak memory 4033.5 MB. `run.json` has the full record.

## Limits

- Every question of this set needs more than one text. Whether a graph helps with questions that one text answers, as the literature doubts, is not tested here.
- Each kind of question counts the same, although the set has three times as many of one kind as of another. With 150 of a kind, a result for one kind alone is a description and not a conclusion.
- Questions answered with yes or no (10% of the set) are left out, because the library's answerer only gives answers that are written in the texts.
- The extractor was given 13 relation names, taken from the 15 most common ones of the dataset. Someone who does not know which relations matter would get a poorer graph.
- gold_graph_neighbourhood is no technique anyone can use. It holds the very facts that the questions were made from, and shows what a graph can do at best.
- The texts searched are those that come with the 600 questions, about 3,900 paragraphs. In a larger collection every search finds less.
- One model of 8 billion parameters answers. A larger one may get more out of plain passages, or out of a graph.
- An answer is compared word by word with one spelling of the right answer, so some right answers count as partly wrong ("American" for "United States"), for every technique alike.
- The model may have read Wikipedia in training. model_alone shows how much it knows without reading.
- community_retriever is left out, because it is made for questions about a whole collection.
- The time to build the graph is in the run record, as the loading time of text_graph_neighbourhood, and not in the time per question.

<!-- pager -->

---

↑ [🏁 Benchmark runs: q1_graph_answers](../README.md)

<!-- /pager -->
