<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# q1_graph_answers v2: dev run of 2026-12-24

Does a language model answer questions that need more than one text better when it reads what was found through a knowledge graph than when it reads the passages closest in meaning, if both may fill the same number of tokens?

Metric: Answer F1, higher is better, with 95% intervals (10,000 resamples of one question). Margin ±5.0 points; α = 0.05 after Holm, within each group.

## several_steps

40 questions from two_wiki_multihop v1, dev split.

| Technique | Answer F1 | 95% interval | Exact match | Evidence found | Answered | Prompt tokens | Median time, ms | Failures | S per question |
|---|---|---|---|---|---|---|---|---|---|
| `passages` (control) | 35.4 | [21.7, 50.0] | 30.0 | 70.0 | 57.5 | 472 | 1,334 | 0 | 1.35 |
| `model_alone` | 15.6 | [7.7, 24.4] | 5.0 | 0.0 | 55.0 | 0 | 211 | 0 | 0.262 |
| `passages_and_words` | 28.5 | [16.0, 42.2] | 22.5 | 62.5 | 55.0 | 470 | 990 | 0 | 0.936 |
| `text_graph_neighbourhood` | 37.9 | [23.8, 52.1] | 32.5 | 76.9 | 70.0 | 472 | 1,129 | 0 | 1.08 |
| `text_graph_pagerank` | 42.6 | [28.6, 57.1] | 35.0 | 76.2 | 62.5 | 496 | 1,126 | 0 | 1.05 |
| `text_graph_hybrid` | 34.7 | [21.4, 48.8] | 27.5 | 74.4 | 67.5 | 492 | 1,034 | 0 | 0.958 |
| `gold_graph_neighbourhood` | 74.8 | [60.8, 87.3] | 72.5 | 86.2 | 87.5 | 358 | 683 | 0 | 0.777 |

**Head to head,** best first. Read along a row: how that technique does against number 4, in points of Answer F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±5.0 points) · 🟡 too close to call

| # | Technique | Answer F1 | vs 4 |
|---:|---|---:|---|
| 1 | `gold_graph_neighbourhood` | 74.8 | 🟢 +39.4 |
| 2 | `text_graph_pagerank` | 42.6 | 🟡 +7.2 |
| 3 | `text_graph_neighbourhood` | 37.9 | 🟡 +2.5 |
| 4 | `passages` | 35.4 | – |
| 5 | `text_graph_hybrid` | 34.7 | 🟡 −0.7 |
| 6 | `passages_and_words` | 28.5 | 🟡 −6.9 |
| 7 | `model_alone` | 15.6 | 🟡 −19.9 |

<details><summary>The tests behind it: 6 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `gold_graph_neighbourhood` | `passages` | 39.4 | [24.8, 54.7] | 0.0006 | 🟢 better |
| `text_graph_pagerank` | `passages` | 7.2 | [−10.7, 24.6] | 1.0000 | 🟡 too close to call |
| `text_graph_neighbourhood` | `passages` | 2.5 | [−13.7, 18.8] | 1.0000 | 🟡 too close to call |
| `passages` | `text_graph_hybrid` | 0.7 | [−13.7, 15.0] | 1.0000 | 🟡 too close to call |
| `passages` | `passages_and_words` | 6.9 | [−4.0, 18.7] | 1.0000 | 🟡 too close to call |
| `passages` | `model_alone` | 19.9 | [4.8, 35.4] | 0.0800 | 🟡 too close to call |

</details>

**Decision (better than control).** better than passages: gold_graph_neighbourhood; too close to call: model_alone, passages_and_words, text_graph_neighbourhood, text_graph_pagerank, text_graph_hybrid.

## How it was run

Rule: Each technique is compared with the closest passages, question by question. It "helps" if its answer F1 is higher and the difference is significant after Holm correction over the six comparisons, and "hurts" if it is lower and significant. If neither, there is "no real difference" when the whole 95% interval of the difference is inside ±5 points, and otherwise it is too close to call. Of those that help, the one with the highest F1 is named, which does not say that it beats the others that help. The share of the evidence found, the tokens read and the time are reported beside it and decide nothing.

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `passages` | `passage_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b` | 13.446 |
| `model_alone` | `model_alone` | `ollama/llama3.1:8b@46e0c10c03` | 0.069 |
| `passages_and_words` | `hybrid_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b` | 0.141 |
| `text_graph_neighbourhood` | `neighbourhood_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b`, `knowledgator/gliner-relex-large-v1.0@4aedc9226a` | 60.005 |
| `text_graph_pagerank` | `pagerank_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b`, `knowledgator/gliner-relex-large-v1.0@4aedc9226a` | 0.072 |
| `text_graph_hybrid` | `hybrid_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b`, `knowledgator/gliner-relex-large-v1.0@4aedc9226a` | 0.067 |
| `gold_graph_neighbourhood` | `neighbourhood_retriever` | `ollama/llama3.1:8b@46e0c10c03`, `BAAI/bge-m3@5617a9f61b` | 0.408 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `33796b060dd1` with uncommitted changes; 341.282 s in all, peak memory 5053.7 MB. `run.json` has the full record.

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
