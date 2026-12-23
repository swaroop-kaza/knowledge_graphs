<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# c1_records v2: dev run of 2026-12-23

Which mapper turns a file of records (CSV, JSON, XML, a log) into a graph that keeps every value of every record and states nothing else?

Metric: Value F1, higher is better, with 95% intervals (10,000 resamples of one record). Margin ±2.0 points; α = 0.05 after Holm, within each group.

## nyc_311

200 records from nyc_311 v1, dev split.

| Technique | Value F1 | 95% interval | Source values kept | Graph values from source | Failures | Ms per record |
|---|---|---|---|---|---|---|
| `direct_table_mapper` (control) | 94.4 | [94.3, 94.4] | 100.0 | 89.3 | 0 | 0.176 |
| `semantic_table_mapper` | 94.4 | [94.3, 94.4] | 100.0 | 89.3 | 0 | 0.169 |
| `csvw_mapper` | 94.4 | [94.3, 94.4] | 100.0 | 89.3 | 0 | 1.55 |
| `rml_mapper` | 94.4 | [94.3, 94.4] | 100.0 | 89.3 | 0 | 1.68 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Value F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | Value F1 | vs 1 | vs 2 | vs 3 | vs 4 |
|---:|---|---:|---|---|---|---|
| 1 | `direct_table_mapper` | 94.4 | – | ⚪ 0.0 | ⚪ 0.0 | ⚪ 0.0 |
| 2 | `semantic_table_mapper` | 94.4 | ⚪ 0.0 | – | ⚪ 0.0 | ⚪ 0.0 |
| 3 | `csvw_mapper` | 94.4 | ⚪ 0.0 | ⚪ 0.0 | – | ⚪ 0.0 |
| 4 | `rml_mapper` | 94.4 | ⚪ 0.0 | ⚪ 0.0 | ⚪ 0.0 | – |

<details><summary>The tests behind it: 6 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `direct_table_mapper` | `semantic_table_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `direct_table_mapper` | `csvw_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `direct_table_mapper` | `rml_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `semantic_table_mapper` | `csvw_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `semantic_table_mapper` | `rml_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `csvw_mapper` | `rml_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |

</details>

**Decision (equivalent).** direct_table_mapper, semantic_table_mapper, csvw_mapper, rml_mapper are equivalent within ±0.02; the simplest, direct_table_mapper, is named.

## sec_apple_facts

31 records from sec_apple_facts v1, dev split.

| Technique | Value F1 | 95% interval | Source values kept | Graph values from source | Failures | Ms per record |
|---|---|---|---|---|---|---|
| `direct_table_mapper` (control) | 96.3 | [96.3, 96.4] | 100.0 | 92.9 | 0 | 0.379 |
| `dotted_path_json_mapper` | 96.3 | [96.3, 96.4] | 100.0 | 92.9 | 0 | 0.32 |
| `jsonpath_mapper` | 96.3 | [96.3, 96.4] | 100.0 | 92.9 | 0 | 0.714 |
| `semantic_table_mapper` | 96.3 | [96.3, 96.4] | 100.0 | 92.9 | 0 | 0.356 |
| `rml_mapper` | 96.3 | [96.3, 96.4] | 100.0 | 92.9 | 0 | 2.42 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Value F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | Value F1 | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `direct_table_mapper` | 96.3 | – | ⚪ 0.0 | ⚪ 0.0 | ⚪ 0.0 | ⚪ 0.0 |
| 2 | `dotted_path_json_mapper` | 96.3 | ⚪ 0.0 | – | ⚪ 0.0 | ⚪ 0.0 | ⚪ 0.0 |
| 3 | `jsonpath_mapper` | 96.3 | ⚪ 0.0 | ⚪ 0.0 | – | ⚪ 0.0 | ⚪ 0.0 |
| 4 | `semantic_table_mapper` | 96.3 | ⚪ 0.0 | ⚪ 0.0 | ⚪ 0.0 | – | ⚪ 0.0 |
| 5 | `rml_mapper` | 96.3 | ⚪ 0.0 | ⚪ 0.0 | ⚪ 0.0 | ⚪ 0.0 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `direct_table_mapper` | `dotted_path_json_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `direct_table_mapper` | `jsonpath_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `direct_table_mapper` | `semantic_table_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `direct_table_mapper` | `rml_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `dotted_path_json_mapper` | `jsonpath_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `dotted_path_json_mapper` | `semantic_table_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `dotted_path_json_mapper` | `rml_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `jsonpath_mapper` | `semantic_table_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `jsonpath_mapper` | `rml_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `semantic_table_mapper` | `rml_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |

</details>

**Decision (equivalent).** direct_table_mapper, dotted_path_json_mapper, jsonpath_mapper, semantic_table_mapper, rml_mapper are equivalent within ±0.02; the simplest, direct_table_mapper, is named.

## pubmed_articles

10 records from pubmed_articles v1, dev split.

| Technique | Value F1 | 95% interval | Source values kept | Graph values from source | Failures | Ms per record |
|---|---|---|---|---|---|---|
| `direct_table_mapper` (control) | 99.4 | [99.3, 99.4] | 100.0 | 98.7 | 0 | 2.01 |
| `dotted_path_json_mapper` | 99.4 | [99.3, 99.4] | 100.0 | 98.7 | 0 | 1.94 |
| `jsonpath_mapper` | 99.4 | [99.3, 99.4] | 100.0 | 98.7 | 0 | 4.88 |
| `semantic_table_mapper` | 100.0 | [100.0, 100.0] | 100.0 | 100.0 | 0 | 2.84 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Value F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | Value F1 | vs 1 | vs 2 | vs 3 | vs 4 |
|---:|---|---:|---|---|---|---|
| 1 | `semantic_table_mapper` | 100.0 | – | 🟢 +0.6 | 🟢 +0.6 | 🟢 +0.6 |
| 2 | `direct_table_mapper` | 99.4 | 🔴 −0.6 | – | ⚪ 0.0 | ⚪ 0.0 |
| 3 | `dotted_path_json_mapper` | 99.4 | 🔴 −0.6 | ⚪ 0.0 | – | ⚪ 0.0 |
| 4 | `jsonpath_mapper` | 99.4 | 🔴 −0.6 | ⚪ 0.0 | ⚪ 0.0 | – |

<details><summary>The tests behind it: 6 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `semantic_table_mapper` | `direct_table_mapper` | 0.6 | [0.6, 0.7] | 0.0156 | 🟢 better, but inside the margin |
| `semantic_table_mapper` | `dotted_path_json_mapper` | 0.6 | [0.6, 0.7] | 0.0156 | 🟢 better, but inside the margin |
| `semantic_table_mapper` | `jsonpath_mapper` | 0.6 | [0.6, 0.7] | 0.0156 | 🟢 better, but inside the margin |
| `direct_table_mapper` | `dotted_path_json_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `direct_table_mapper` | `jsonpath_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `dotted_path_json_mapper` | `jsonpath_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |

</details>

**Decision (best).** semantic_table_mapper is ahead of every other technique after Holm correction.

## loghub_hdfs

400 records from loghub_hdfs v2, dev split.

| Technique | Value F1 | 95% interval | Source values kept | Graph values from source | Failures | Ms per record |
|---|---|---|---|---|---|---|
| `direct_table_mapper` (control) | 62.7 | [62.6, 62.8] | 100.0 | 45.7 | 0 | 0.176 |
| `log_event_mapper` | 56.9 | [56.8, 57.1] | 100.0 | 39.8 | 0 | 0.77 |
| `semantic_table_mapper` | 62.7 | [62.6, 62.8] | 100.0 | 45.7 | 0 | 0.2 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in points of Value F1.

🟢 better · 🔴 worse · ⚪ no real difference (inside ±2.0 points) · 🟡 too close to call

| # | Technique | Value F1 | vs 1 | vs 2 | vs 3 |
|---:|---|---:|---|---|---|
| 1 | `direct_table_mapper` | 62.7 | – | ⚪ 0.0 | 🟢 +5.8 |
| 2 | `semantic_table_mapper` | 62.7 | ⚪ 0.0 | – | 🟢 +5.8 |
| 3 | `log_event_mapper` | 56.9 | 🔴 −5.8 | 🔴 −5.8 | – |

<details><summary>The tests behind it: 3 paired comparisons with their intervals and p-values</summary>

| Better | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `direct_table_mapper` | `semantic_table_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | ⚪ no real difference |
| `direct_table_mapper` | `log_event_mapper` | 5.8 | [5.7, 6.0] | 0.0003 | 🟢 better |
| `semantic_table_mapper` | `log_event_mapper` | 5.8 | [5.7, 6.0] | 0.0003 | 🟢 better |

</details>

**Decision (equivalent).** direct_table_mapper, semantic_table_mapper are equivalent within ±0.02; the simplest, direct_table_mapper, is named.

## How it was run

Rule: For each dataset, the mapper with the highest value F1 is named if its paired difference to every other mapper that reads the dataset is significant after Holm correction. If every mapper it does not beat is equivalent to it (the whole 95% interval of the difference inside ±2 points), the simplest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size".

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `direct_table_mapper` | `direct_table_mapper` | none | 0.003 |
| `dotted_path_json_mapper` | `dotted_path_json_mapper` | none | 0.003 |
| `jsonpath_mapper` | `jsonpath_mapper` | none | 0.003 |
| `log_event_mapper` | `log_event_mapper` | none | 0.003 |
| `semantic_table_mapper` | `semantic_table_mapper` | none | 0.002 |
| `csvw_mapper` | `csvw_mapper` | none | 0.003 |
| `rml_mapper` | `rml_mapper` | none | 0.003 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `f4f747f92c83` with uncommitted changes; 1.586 s in all, peak memory 158.1 MB. `run.json` has the full record.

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
