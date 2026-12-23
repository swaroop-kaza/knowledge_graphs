<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# c1_records: what changed since 2026-12-22_dev

The same techniques on the same records of the dev split, before (`2026-12-22_dev`, v1, commit `f2f5874c0324`) and after (`2026-12-23_dev`, v2, commit `f4f747f92c83` with uncommitted changes).

Each difference is after − before in Value F1, paired by record, with its 95% interval and its p-value after Holm's correction within the group (10,000 resamples).

🟢 better than before · 🔴 worse · ⚪ exactly the same · 🟡 too close to call

## nyc_311

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `direct_table_mapper` | 77.0 | 94.4 | 🟢 +17.3 | [+17.2, +17.5] | 0.0004 |
| `semantic_table_mapper` | 94.4 | 94.4 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `csvw_mapper` | 80.7 | 94.4 | 🟢 +13.6 | [+13.5, +13.8] | 0.0004 |
| `rml_mapper` | 80.7 | 94.4 | 🟢 +13.6 | [+13.5, +13.8] | 0.0004 |

## sec_apple_facts

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `direct_table_mapper` | 84.0 | 96.3 | 🟢 +12.4 | [+12.2, +12.6] | 0.0005 |
| `dotted_path_json_mapper` | 84.0 | 96.3 | 🟢 +12.4 | [+12.2, +12.6] | 0.0005 |
| `jsonpath_mapper` | 61.9 | 96.3 | 🟢 +34.4 | [+34.4, +34.4] | 0.0005 |
| `semantic_table_mapper` | 96.3 | 96.3 | ⚪ 0.0 | [0.0, 0.0] | 1.0000 |
| `rml_mapper` | 86.8 | 96.3 | 🟢 +9.6 | [+9.4, +9.7] | 0.0005 |

## pubmed_articles

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `direct_table_mapper` | 97.2 | 99.4 | 🟢 +2.2 | [+1.9, +2.5] | 0.0104 |
| `dotted_path_json_mapper` | 97.2 | 99.4 | 🟢 +2.2 | [+1.9, +2.5] | 0.0104 |
| `jsonpath_mapper` | 54.6 | 99.4 | 🟢 +44.8 | [+43.6, +45.8] | 0.0104 |
| `semantic_table_mapper` | 97.1 | 100.0 | 🟢 +2.9 | [+2.5, +3.4] | 0.0104 |

## loghub_hdfs

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `direct_table_mapper` | 10.9 | 62.7 | 🟢 +51.8 | [+51.6, +52.0] | 0.0003 |
| `log_event_mapper` | 12.5 | 56.9 | 🟢 +44.4 | [+44.2, +44.6] | 0.0003 |
| `semantic_table_mapper` | 14.0 | 62.7 | 🟢 +48.8 | [+48.5, +49.0] | 0.0003 |

<!-- pager -->

---

↑ [🏁 Benchmark runs: c1_records](../README.md)

<!-- /pager -->
