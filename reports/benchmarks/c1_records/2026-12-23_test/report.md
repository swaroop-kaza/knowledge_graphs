<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# c1_records v1: test run of 2026-12-23

Which mapper turns a file of records (CSV, JSON, XML, a log) into a graph that keeps every value of every record and states nothing else?

Metric: Value F1, higher is better, with 95% intervals (10,000 resamples of one record). Margin ±2.0 points; α = 0.05 after Holm, within each group.

## nyc_311

800 records from nyc_311 v1, test split.

| Technique | Value F1 | 95% interval | Source values kept | Graph values from source | Failures | Ms per record |
|---|---|---|---|---|---|---|
| `direct_table_mapper` (control) | 77.2 | [77.1, 77.3] | 100.0 | 62.9 | 0 | 0.163 |
| `semantic_table_mapper` | 94.4 | [94.4, 94.5] | 100.0 | 89.4 | 0 | 0.156 |
| `csvw_mapper` | 80.9 | [80.8, 81.0] | 100.0 | 67.9 | 0 | 1.81 |
| `rml_mapper` | 80.9 | [80.8, 81.0] | 100.0 | 67.9 | 0 | 1.92 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Value F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | Value F1 | vs 1 | vs 2 | vs 3 | vs 4 |
|---:|---|---:|---|---|---|---|
| 1 | `semantic_table_mapper` | 94.4 | – | 🟢 +13.5 | 🟢 +13.5 | 🟢 +17.2 |
| 2 | `csvw_mapper` | 80.9 | 🔴 −13.5 | – | ⚪ 0.0 | 🟢 +3.7 |
| 3 | `rml_mapper` | 80.9 | 🔴 −13.5 | ⚪ 0.0 | – | 🟢 +3.7 |
| 4 | `direct_table_mapper` | 77.2 | 🔴 −17.2 | 🔴 −3.7 | 🔴 −3.7 | – |

<details><summary>The tests behind it: 6 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `semantic_table_mapper` | `csvw_mapper` | 13.5 | [13.5, 13.6] | 0.0006 | 🟢 better |
| `semantic_table_mapper` | `rml_mapper` | 13.5 | [13.5, 13.6] | 0.0006 | 🟢 better |
| `semantic_table_mapper` | `direct_table_mapper` | 17.2 | [17.1, 17.3] | 0.0006 | 🟢 better |
| `csvw_mapper` | `rml_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `csvw_mapper` | `direct_table_mapper` | 3.7 | [3.7, 3.7] | 0.0006 | 🟢 better |
| `rml_mapper` | `direct_table_mapper` | 3.7 | [3.7, 3.7] | 0.0006 | 🟢 better |

</details>

**Decision (best).** semantic_table_mapper is ahead of every other technique after Holm correction.

## sec_apple_facts

100 records from sec_apple_facts v1, test split.

| Technique | Value F1 | 95% interval | Source values kept | Graph values from source | Failures | Ms per record |
|---|---|---|---|---|---|---|
| `direct_table_mapper` (control) | 84.0 | [83.8, 84.1] | 100.0 | 72.3 | 0 | 0.21 |
| `dotted_path_json_mapper` | 84.0 | [83.8, 84.1] | 100.0 | 72.3 | 0 | 0.21 |
| `jsonpath_mapper` | 61.9 | [61.9, 62.0] | 100.0 | 44.9 | 0 | 0.518 |
| `semantic_table_mapper` | 96.3 | [96.3, 96.4] | 100.0 | 92.9 | 0 | 0.223 |
| `rml_mapper` | 86.7 | [86.6, 86.9] | 100.0 | 76.6 | 0 | 2.33 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Value F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | Value F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `semantic_table_mapper` | 96.3 | – | 🟢 +9.6 | 🟢 +12.4 | 🟢 +12.4 | 🟢 +34.4 |
| 2 | `rml_mapper` | 86.7 | 🔴 −9.6 | – | 🟢 +2.8 | 🟢 +2.8 | 🟢 +24.8 |
| 3 | `direct_table_mapper` | 84.0 | 🔴 −12.4 | 🔴 −2.8 | – | ⚪ 0.0 | 🟢 +22.0 |
| 4 | `dotted_path_json_mapper` | 84.0 | 🔴 −12.4 | 🔴 −2.8 | ⚪ 0.0 | – | 🟢 +22.0 |
| 5 | `jsonpath_mapper` | 61.9 | 🔴 −34.4 | 🔴 −24.8 | 🔴 −22.0 | 🔴 −22.0 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `semantic_table_mapper` | `rml_mapper` | 9.6 | [9.5, 9.7] | 0.0010 | 🟢 better |
| `semantic_table_mapper` | `direct_table_mapper` | 12.4 | [12.3, 12.5] | 0.0010 | 🟢 better |
| `semantic_table_mapper` | `dotted_path_json_mapper` | 12.4 | [12.3, 12.5] | 0.0010 | 🟢 better |
| `semantic_table_mapper` | `jsonpath_mapper` | 34.4 | [34.4, 34.4] | 0.0010 | 🟢 better |
| `rml_mapper` | `direct_table_mapper` | 2.8 | [2.8, 2.8] | 0.0010 | 🟢 better |
| `rml_mapper` | `dotted_path_json_mapper` | 2.8 | [2.8, 2.8] | 0.0010 | 🟢 better |
| `rml_mapper` | `jsonpath_mapper` | 24.8 | [24.7, 24.9] | 0.0010 | 🟢 better |
| `direct_table_mapper` | `dotted_path_json_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `direct_table_mapper` | `jsonpath_mapper` | 22.0 | [21.9, 22.1] | 0.0010 | 🟢 better |
| `dotted_path_json_mapper` | `jsonpath_mapper` | 22.0 | [21.9, 22.1] | 0.0010 | 🟢 better |

</details>

**Decision (best).** semantic_table_mapper is ahead of every other technique after Holm correction.

## pubmed_articles

40 records from pubmed_articles v1, test split.

| Technique | Value F1 | 95% interval | Source values kept | Graph values from source | Failures | Ms per record |
|---|---|---|---|---|---|---|
| `direct_table_mapper` (control) | 97.1 | [97.0, 97.3] | 100.0 | 94.4 | 0 | 1.73 |
| `dotted_path_json_mapper` | 97.1 | [97.0, 97.3] | 100.0 | 94.4 | 0 | 1.74 |
| `jsonpath_mapper` | 53.0 | [52.4, 53.6] | 100.0 | 36.0 | 0 | 4.99 |
| `semantic_table_mapper` | 97.2 | [96.9, 97.4] | 97.4 | 96.9 | 0 | 2.46 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Value F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | Value F1 | vs 1 | vs 2 | vs 3 | vs 4 |
|---:|---|---:|---|---|---|---|
| 1 | `semantic_table_mapper` | 97.2 | – | ⚪ +0.1 | ⚪ +0.1 | 🟢 +44.2 |
| 2 | `direct_table_mapper` | 97.1 | ⚪ −0.1 | – | ⚪ 0.0 | 🟢 +44.1 |
| 3 | `dotted_path_json_mapper` | 97.1 | ⚪ −0.1 | ⚪ 0.0 | – | 🟢 +44.1 |
| 4 | `jsonpath_mapper` | 53.0 | 🔴 −44.2 | 🔴 −44.1 | 🔴 −44.1 | – |

<details><summary>The tests behind it: 6 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `semantic_table_mapper` | `direct_table_mapper` | 0.1 | [−0.1, 0.3] | 1.0000 | ⚪ no real difference |
| `semantic_table_mapper` | `dotted_path_json_mapper` | 0.1 | [−0.1, 0.3] | 1.0000 | ⚪ no real difference |
| `semantic_table_mapper` | `jsonpath_mapper` | 44.2 | [43.4, 44.9] | 0.0006 | 🟢 better |
| `direct_table_mapper` | `dotted_path_json_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `direct_table_mapper` | `jsonpath_mapper` | 44.1 | [43.4, 44.8] | 0.0006 | 🟢 better |
| `dotted_path_json_mapper` | `jsonpath_mapper` | 44.1 | [43.4, 44.8] | 0.0006 | 🟢 better |

</details>

**Decision (equivalent).** direct_table_mapper, dotted_path_json_mapper, semantic_table_mapper are equivalent within ±0.02; the simplest, direct_table_mapper, is named.

## loghub_hdfs

1,600 records from loghub_hdfs v2, test split.

| Technique | Value F1 | 95% interval | Source values kept | Graph values from source | Failures | Ms per record |
|---|---|---|---|---|---|---|
| `direct_table_mapper` (control) | 10.6 | [10.5, 10.8] | 19.1 | 7.4 | 0 | 0.196 |
| `log_event_mapper` | 12.3 | [12.2, 12.4] | 19.1 | 9.1 | 0 | 0.992 |
| `semantic_table_mapper` | 13.7 | [13.5, 13.8] | 19.1 | 10.6 | 0 | 0.205 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Value F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | Value F1 | vs 1 | vs 2 | vs 3 |
|---:|---|---:|---|---|---|
| 1 | `semantic_table_mapper` | 13.7 | – | 🟢 +1.4 | 🟢 +3.0 |
| 2 | `log_event_mapper` | 12.3 | 🔴 −1.4 | – | 🟢 +1.7 |
| 3 | `direct_table_mapper` | 10.6 | 🔴 −3.0 | 🔴 −1.7 | – |

<details><summary>The tests behind it: 3 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `semantic_table_mapper` | `log_event_mapper` | 1.4 | [1.4, 1.4] | 0.0003 | 🟢 better, but inside the margin |
| `semantic_table_mapper` | `direct_table_mapper` | 3.0 | [3.0, 3.1] | 0.0003 | 🟢 better |
| `log_event_mapper` | `direct_table_mapper` | 1.7 | [1.6, 1.7] | 0.0003 | 🟢 better, but inside the margin |

</details>

**Decision (best).** semantic_table_mapper is ahead of every other technique after Holm correction.

## How it was run

Rule: For each dataset, the mapper with the highest value F1 is named if its paired difference to every other mapper that reads the dataset is significant after Holm correction. If every mapper it does not beat is equivalent to it (the whole 95% interval of the difference inside ±2 points), the simplest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size".

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `direct_table_mapper` | `direct_table_mapper` | none | 0.002 |
| `dotted_path_json_mapper` | `dotted_path_json_mapper` | none | 0.002 |
| `jsonpath_mapper` | `jsonpath_mapper` | none | 0.002 |
| `log_event_mapper` | `log_event_mapper` | none | 0.002 |
| `semantic_table_mapper` | `semantic_table_mapper` | none | 0.002 |
| `csvw_mapper` | `csvw_mapper` | none | 0.002 |
| `rml_mapper` | `rml_mapper` | none | 0.002 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `f4f747f92c83`; 6.434 s in all, peak memory 272.4 MB. `run.json` has the full record.

## Limits

- One dataset per format, so a result is about that file and not about every CSV, JSON, XML or log.
- What is compared are values, not the shape of the graph. A mapper that makes useful nodes and links out of columns gains nothing here, and one that puts a value under the wrong field name loses nothing.
- A value counts as the same when only its notation changed (10040 and "10040", a time with and without its zone). Field names that a graph adds, types and links are not values.
- The graph is read as a question sees it, through knowledge_view, so a bookkeeping value that this view lets through counts against every mapper that writes one.
- Relational databases are left out. The W3C mapping tests, the gold standard for R2RML and direct mappings, are not on disk.
- The mappings for CSVW and RML were written for these files by hand; the other mappers got none, which is how they are meant to be used.
- PubMed has 40 test articles, so only large differences can show there.

<!-- pager -->

---

↑ [🏁 Benchmark runs: c1_records](../README.md)

<!-- /pager -->
