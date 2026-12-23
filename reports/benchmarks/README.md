<!-- nav -->

[🏠 Home](../../README.md) · **[💡 Findings](../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../catalog/generated/landscape.md) · [📚 Sources](../../catalog/generated/sources.md) · [🗺️ Plan](../../catalog/generated/plan.md) · [📖 Guide](../../docs/README.md)

<!-- /nav -->

# 🏁 Benchmark runs

Written by `make bench`. Each benchmark lists its runs; a conclusion comes only from a test run.

| Benchmark | Runs | Latest test decision |
|---|---|---|
| [c1_records](c1_records/README.md) | 3 | v1: **nyc_311**: semantic_table_mapper (best)<br>**sec_apple_facts**: semantic_table_mapper (best)<br>**pubmed_articles**: direct_table_mapper (equivalent)<br>**loghub_hdfs**: semantic_table_mapper (best)<br>⚠️ On the log every mapper lost 81% of the values, because the log loader misread the HDFS layout, so the best one there is only the best of poor results. The loader is fixed for version 2. |
| [c2_entities](c2_entities/README.md) | 2 | v1: gliner_entity_extractor is ahead of every other technique after Holm correction |
| [e1_matching](e1_matching/README.md) | 3 | v1: **abt_buy**: cross_encoder_resolver (only one)<br>**amazon_google**: cross_encoder_resolver (only one)<br>**dblp_acm**: cross_encoder_resolver (only one)<br>**dblp_scholar**: cross_encoder_resolver (only one)<br>⚠️ The cross-encoder is named only because it joined almost nothing: it found at most 0.1% of the true pairs, and joining nothing breaks no limit. No resolver was usable with its default settings. In version 2, leaving the records alone is the control, so a resolver has to beat it. |
| [m1_entity_type](m1_entity_type/README.md) | 3 | v1: **type_listed**: nothing named (no difference detected)<br>**type_not_listed**: qwen3_1.7b_default_prompt (best) |
| [s1_stores](s1_stores/README.md) | 3 | v1: **load_10k**: networkx (best)<br>**load_again_10k**: networkx (best)<br>**look_up_10k**: networkx (best)<br>**two_steps_10k**: networkx (best)<br>**shortest_path_10k**: networkx (best)<br>**most_linked_10k**: ladybug_bulk (best)<br>**load_100k**: networkx (best)<br>**load_again_100k**: networkx (best)<br>**look_up_100k**: networkx (best)<br>**two_steps_100k**: networkx (best)<br>**shortest_path_100k**: networkx (best)<br>**most_linked_100k**: ladybug_bulk (best) |

<!-- pager -->

---

↑ [📑 Reports](../README.md)

<!-- /pager -->
