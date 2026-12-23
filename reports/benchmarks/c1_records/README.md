<!-- nav -->

[🏠 Home](../../../README.md) · **[💡 Findings](../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../catalog/generated/landscape.md) · [📚 Sources](../../../catalog/generated/sources.md) · [🗺️ Plan](../../../catalog/generated/plan.md) · [📖 Guide](../../../docs/README.md)

<!-- /nav -->

# 🏁 Benchmark runs: c1_records

Written by `make bench BENCH=c1_records`, one row per run, by date. The spec is [benchmarks/c1_records/spec.yaml](../../../benchmarks/c1_records/spec.yaml), and [benchmarks.md](../../../docs/benchmarks.md) explains how a run becomes a conclusion.

| Run | Spec | Split | Items | Decision | Files |
|---|---|---|---|---|---|
| 2026-12-22_dev | v1 | dev | 641 | **nyc_311**: semantic_table_mapper (best)<br>**sec_apple_facts**: semantic_table_mapper (best)<br>**pubmed_articles**: direct_table_mapper (equivalent)<br>**loghub_hdfs**: semantic_table_mapper (best) | [report](2026-12-22_dev/report.md) |
| 2026-12-23_dev | v2 | dev | 641 | **nyc_311**: direct_table_mapper (equivalent)<br>**sec_apple_facts**: direct_table_mapper (equivalent)<br>**pubmed_articles**: semantic_table_mapper (best)<br>**loghub_hdfs**: direct_table_mapper (equivalent) | [report](2026-12-23_dev/report.md) · [changes](2026-12-23_dev/changes.md) |
| 2026-12-23_test | v1 | test | 2540 | **nyc_311**: semantic_table_mapper (best)<br>**sec_apple_facts**: semantic_table_mapper (best)<br>**pubmed_articles**: direct_table_mapper (equivalent)<br>**loghub_hdfs**: semantic_table_mapper (best)<br>⚠️ On the log every mapper lost 81% of the values, because the log loader misread the HDFS layout, so the best one there is only the best of poor results. The loader is fixed for version 2. | [report](2026-12-23_test/report.md) · [conclusion](2026-12-23_test/conclusion.md) |
| 2026-12-23_test_2 | v2 | test | 2540 | **nyc_311**: direct_table_mapper (equivalent)<br>**sec_apple_facts**: direct_table_mapper (equivalent)<br>**pubmed_articles**: semantic_table_mapper (best)<br>**loghub_hdfs**: direct_table_mapper (equivalent) | [report](2026-12-23_test_2/report.md) · [conclusion](2026-12-23_test_2/conclusion.md) · [changes](2026-12-23_test_2/changes.md) |

<!-- pager -->

---

↑ [🏁 Benchmark runs](../README.md)

<!-- /pager -->
