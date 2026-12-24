<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# Conclusion: q1_graph_answers v2

## several_steps

**Claim.** better than passages: text_graph_pagerank, gold_graph_neighbourhood; worse than passages: model_alone; no real difference to passages (inside ±0.05): text_graph_neighbourhood, text_graph_hybrid; too close to call: passages_and_words.

**Scope.** two_wiki_multihop v1, test split, 600 questions; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `passages`: Answer F1 35.2 [31.7, 38.8]
- `model_alone`: Answer F1 20.3 [17.4, 23.2]
- `passages_and_words`: Answer F1 31.9 [28.3, 35.3]
- `text_graph_neighbourhood`: Answer F1 35.8 [32.1, 39.4]
- `text_graph_pagerank`: Answer F1 40.4 [36.6, 44.0]
- `text_graph_hybrid`: Answer F1 34.1 [30.5, 37.7]
- `gold_graph_neighbourhood`: Answer F1 64.9 [61.2, 68.7]

The paired differences, their intervals and the Holm-adjusted p-values are in `report.md`.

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

**What would overturn it.** A test run of a newer spec version (other data, other text, tuned settings) that reaches a different decision.

<!-- pager -->

---

↑ [🏁 Benchmark runs: q1_graph_answers](../README.md)

<!-- /pager -->
