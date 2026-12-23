<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# c1_records: what changed since 2026-12-23_test

The same techniques on the same records of the test split, before (`2026-12-23_test`, v1, commit `f4f747f92c83`) and after (`2026-12-23_test_2`, v2, commit `23bd13063785`).

Each difference is after − before in Value F1, paired by record, with its 95% interval and its p-value after Holm's correction within the group (10,000 resamples).

🟢 better than before · 🔴 worse · ⚪ exactly the same · 🟡 too close to call

## nyc_311

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `direct_table_mapper` | 77.2 | 94.4 | 🟢 +17.2 | [+17.1, +17.3] | 0.0004 |
| `semantic_table_mapper` | 94.4 | 94.4 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `csvw_mapper` | 80.9 | 94.4 | 🟢 +13.5 | [+13.5, +13.6] | 0.0004 |
| `rml_mapper` | 80.9 | 94.4 | 🟢 +13.5 | [+13.5, +13.6] | 0.0004 |

## sec_apple_facts

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `direct_table_mapper` | 84.0 | 96.3 | 🟢 +12.4 | [+12.3, +12.5] | 0.0005 |
| `dotted_path_json_mapper` | 84.0 | 96.3 | 🟢 +12.4 | [+12.3, +12.5] | 0.0005 |
| `jsonpath_mapper` | 61.9 | 96.3 | 🟢 +34.4 | [+34.4, +34.4] | 0.0005 |
| `semantic_table_mapper` | 96.3 | 96.3 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `rml_mapper` | 86.7 | 96.3 | 🟢 +9.6 | [+9.5, +9.7] | 0.0005 |

## pubmed_articles

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `direct_table_mapper` | 97.1 | 99.4 | 🟢 +2.3 | [+2.2, +2.4] | 0.0004 |
| `dotted_path_json_mapper` | 97.1 | 99.4 | 🟢 +2.3 | [+2.2, +2.4] | 0.0004 |
| `jsonpath_mapper` | 53.0 | 99.4 | 🟢 +46.4 | [+45.8, +47.0] | 0.0004 |
| `semantic_table_mapper` | 97.2 | 100.0 | 🟢 +2.8 | [+2.5, +3.0] | 0.0004 |

## loghub_hdfs

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `direct_table_mapper` | 10.6 | 62.8 | 🟢 +52.2 | [+52.0, +52.3] | 0.0003 |
| `log_event_mapper` | 12.3 | 57.2 | 🟢 +44.9 | [+44.7, +45.0] | 0.0003 |
| `semantic_table_mapper` | 13.7 | 62.8 | 🟢 +49.1 | [+49.0, +49.3] | 0.0003 |

<!-- pager -->

---

↑ [🏁 Benchmark runs: c1_records](../README.md)

<!-- /pager -->
