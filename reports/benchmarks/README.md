<!-- nav -->

[🏠 Home](../../README.md) · **[💡 Findings](../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../catalog/generated/landscape.md) · [📚 Sources](../../catalog/generated/sources.md) · [🗺️ Plan](../../catalog/generated/plan.md) · [📖 Guide](../../docs/README.md)

<!-- /nav -->

# 🏁 Benchmark runs

Written by `make bench`. Each benchmark lists its runs; a conclusion comes only from a test run.

| Benchmark | Runs | Latest test decision |
|---|---|---|
| [c1_records](c1_records/README.md) | 4 | v2: **nyc_311**: direct_table_mapper (equivalent)<br>**sec_apple_facts**: direct_table_mapper (equivalent)<br>**pubmed_articles**: semantic_table_mapper (best)<br>**loghub_hdfs**: direct_table_mapper (equivalent) |
| [c2_entities](c2_entities/README.md) | 2 | v1: gliner_entity_extractor is ahead of every other technique after Holm correction |
| [e1_matching](e1_matching/README.md) | 8 | v4: **abt_buy**: records_left_alone (only one)<br>**amazon_google**: records_left_alone (only one)<br>**dblp_acm**: probabilistic_resolver (equivalent)<br>**dblp_scholar**: records_left_alone (only one)<br>⚠️ The seven entries of version 3 scored exactly the same here. The two new ones say what the pairs left open are worth. probabilistic_100_answers got its answers from the labels, so it shows the best that 100 answers can do, and it is no resolver that works by itself. probabilistic_from_half has the highest or second-highest score everywhere, and pays with wrong joins: 110 of 1,000 products on Amazon-Google instead of 18. On three datasets the rule still names leaving the records alone, because nothing else stays surely below the limit of 1%. |
| [m1_entity_type](m1_entity_type/README.md) | 6 | v3: **type_listed**: nothing named (no difference detected)<br>**type_not_listed**: qwen3_1.7b_mlx (best) |
| [q1_graph_answers](q1_graph_answers/README.md) | 4 | v2: better than passages: text_graph_pagerank, gold_graph_neighbourhood; worse than passages: model_alone; no real difference to passages (inside ±0.05): text_graph_neighbourhood, text_graph_hybrid; too close to call: passages_and_words<br>⚠️ gold_graph_neighbourhood holds the dataset's own facts, so it shows what a graph can do at best and is nothing anyone can use. Of the graphs built from the texts only text_graph_pagerank helps, and only a little: by 5.1 points, with a 95% interval from 1.1 to 9.0 and a p-value of 0.046 against a limit of 0.05. |
| [s1_stores](s1_stores/README.md) | 4 | v2: **load_10k**: networkx (best)<br>**load_again_10k**: networkx (best)<br>**look_up_10k**: networkx (best)<br>**two_steps_10k**: networkx (best)<br>**shortest_path_10k**: networkx (best)<br>**most_linked_10k**: networkx (best)<br>**load_100k**: networkx (best)<br>**load_again_100k**: networkx (best)<br>**look_up_100k**: networkx (best)<br>**two_steps_100k**: networkx (best)<br>**shortest_path_100k**: networkx (best)<br>**most_linked_100k**: ladybug_bulk (best) |

<!-- pager -->

---

↑ [📑 Reports](../README.md)

<!-- /pager -->
