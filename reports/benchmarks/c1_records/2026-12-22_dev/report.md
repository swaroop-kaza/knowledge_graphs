<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# c1_records v1: dev run of 2026-12-22

Which mapper turns a file of records (CSV, JSON, XML, a log) into a graph that keeps every value of every record and states nothing else?

Metric: Value F1, higher is better, with 95% intervals (10,000 resamples of one record). Margin ±2.0 points; α = 0.05 after Holm, within each group.

## nyc_311

200 records from nyc_311 v1, dev split.

| Technique | Value F1 | 95% interval | Source values kept | Graph values from source | Failures | Ms per record |
|---|---|---|---|---|---|---|
| `direct_table_mapper` (control) | 77.0 | [76.8, 77.3] | 100.0 | 62.6 | 0 | 0.185 |
| `semantic_table_mapper` | 94.4 | [94.3, 94.4] | 100.0 | 89.3 | 0 | 0.172 |
| `csvw_mapper` | 80.7 | [80.5, 81.0] | 100.0 | 67.7 | 0 | 1.58 |
| `rml_mapper` | 80.7 | [80.5, 81.0] | 100.0 | 67.7 | 0 | 1.74 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `direct_table_mapper` − `semantic_table_mapper` | -17.3 | [-17.5, -17.2] | 0.0001 | 0.0006 | yes | no |
| `direct_table_mapper` − `csvw_mapper` | -3.7 | [-3.7, -3.7] | 0.0001 | 0.0006 | yes | no |
| `direct_table_mapper` − `rml_mapper` | -3.7 | [-3.7, -3.7] | 0.0001 | 0.0006 | yes | no |
| `semantic_table_mapper` − `csvw_mapper` | 13.6 | [13.5, 13.8] | 0.0001 | 0.0006 | yes | no |
| `semantic_table_mapper` − `rml_mapper` | 13.6 | [13.5, 13.8] | 0.0001 | 0.0006 | yes | no |
| `csvw_mapper` − `rml_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | 1.0000 | no | yes |

**Decision (best).** semantic_table_mapper is ahead of every other technique after Holm correction.

## sec_apple_facts

31 records from sec_apple_facts v1, dev split.

| Technique | Value F1 | 95% interval | Source values kept | Graph values from source | Failures | Ms per record |
|---|---|---|---|---|---|---|
| `direct_table_mapper` (control) | 84.0 | [83.7, 84.2] | 100.0 | 72.4 | 0 | 0.365 |
| `dotted_path_json_mapper` | 84.0 | [83.7, 84.2] | 100.0 | 72.4 | 0 | 0.35 |
| `jsonpath_mapper` | 61.9 | [61.8, 62.0] | 100.0 | 44.9 | 0 | 0.791 |
| `semantic_table_mapper` | 96.3 | [96.3, 96.4] | 100.0 | 92.9 | 0 | 0.357 |
| `rml_mapper` | 86.8 | [86.5, 86.9] | 100.0 | 76.6 | 0 | 2.48 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `direct_table_mapper` − `dotted_path_json_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | 1.0000 | no | yes |
| `direct_table_mapper` − `jsonpath_mapper` | 22.0 | [21.9, 22.2] | 0.0001 | 0.0010 | yes | no |
| `direct_table_mapper` − `semantic_table_mapper` | -12.4 | [-12.6, -12.2] | 0.0001 | 0.0010 | yes | no |
| `direct_table_mapper` − `rml_mapper` | -2.8 | [-2.8, -2.7] | 0.0001 | 0.0010 | yes | no |
| `dotted_path_json_mapper` − `jsonpath_mapper` | 22.0 | [21.9, 22.2] | 0.0001 | 0.0010 | yes | no |
| `dotted_path_json_mapper` − `semantic_table_mapper` | -12.4 | [-12.6, -12.2] | 0.0001 | 0.0010 | yes | no |
| `dotted_path_json_mapper` − `rml_mapper` | -2.8 | [-2.8, -2.7] | 0.0001 | 0.0010 | yes | no |
| `jsonpath_mapper` − `semantic_table_mapper` | -34.4 | [-34.4, -34.4] | 0.0001 | 0.0010 | yes | no |
| `jsonpath_mapper` − `rml_mapper` | -24.8 | [-24.9, -24.7] | 0.0001 | 0.0010 | yes | no |
| `semantic_table_mapper` − `rml_mapper` | 9.6 | [9.4, 9.7] | 0.0001 | 0.0010 | yes | no |

**Decision (best).** semantic_table_mapper is ahead of every other technique after Holm correction.

## pubmed_articles

10 records from pubmed_articles v1, dev split.

| Technique | Value F1 | 95% interval | Source values kept | Graph values from source | Failures | Ms per record |
|---|---|---|---|---|---|---|
| `direct_table_mapper` (control) | 97.2 | [96.8, 97.5] | 100.0 | 94.5 | 0 | 2.03 |
| `dotted_path_json_mapper` | 97.2 | [96.8, 97.5] | 100.0 | 94.5 | 0 | 2.04 |
| `jsonpath_mapper` | 54.6 | [53.6, 55.7] | 100.0 | 37.6 | 0 | 5.17 |
| `semantic_table_mapper` | 97.1 | [96.6, 97.5] | 97.3 | 96.8 | 0 | 2.92 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `direct_table_mapper` − `dotted_path_json_mapper` | 0.0 | [0.0, 0.0] | 1.0000 | 1.0000 | no | yes |
| `direct_table_mapper` − `jsonpath_mapper` | 42.5 | [41.3, 43.7] | 0.0026 | 0.0156 | yes | no |
| `direct_table_mapper` − `semantic_table_mapper` | 0.1 | [-0.2, 0.4] | 0.5922 | 1.0000 | no | yes |
| `dotted_path_json_mapper` − `jsonpath_mapper` | 42.5 | [41.3, 43.7] | 0.0026 | 0.0156 | yes | no |
| `dotted_path_json_mapper` − `semantic_table_mapper` | 0.1 | [-0.2, 0.4] | 0.5922 | 1.0000 | no | yes |
| `jsonpath_mapper` − `semantic_table_mapper` | -42.5 | [-43.8, -41.0] | 0.0026 | 0.0156 | yes | no |

**Decision (equivalent).** direct_table_mapper, dotted_path_json_mapper, semantic_table_mapper are equivalent within ±0.02; the simplest, direct_table_mapper, is named.

## loghub_hdfs

400 records from loghub_hdfs v2, dev split.

| Technique | Value F1 | 95% interval | Source values kept | Graph values from source | Failures | Ms per record |
|---|---|---|---|---|---|---|
| `direct_table_mapper` (control) | 10.9 | [10.7, 11.1] | 19.7 | 7.6 | 0 | 0.179 |
| `log_event_mapper` | 12.5 | [12.3, 12.7] | 19.6 | 9.2 | 0 | 0.615 |
| `semantic_table_mapper` | 14.0 | [13.7, 14.2] | 19.6 | 10.9 | 0 | 0.194 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `direct_table_mapper` − `log_event_mapper` | -1.6 | [-1.7, -1.5] | 0.0001 | 0.0003 | yes | yes |
| `direct_table_mapper` − `semantic_table_mapper` | -3.0 | [-3.1, -2.9] | 0.0001 | 0.0003 | yes | no |
| `log_event_mapper` − `semantic_table_mapper` | -1.5 | [-1.5, -1.4] | 0.0001 | 0.0003 | yes | yes |

**Decision (best).** semantic_table_mapper is ahead of every other technique after Holm correction.

## How it was run

Rule: For each dataset, the mapper with the highest value F1 is named if its paired difference to every other mapper that reads the dataset is significant after Holm correction. If every mapper it does not beat is equivalent to it (the whole 95% interval of the difference inside ±2 points), the simplest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size".

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `direct_table_mapper` | `direct_table_mapper` | none | 0.003 |
| `dotted_path_json_mapper` | `dotted_path_json_mapper` | none | 0.003 |
| `jsonpath_mapper` | `jsonpath_mapper` | none | 0.003 |
| `log_event_mapper` | `log_event_mapper` | none | 0.002 |
| `semantic_table_mapper` | `semantic_table_mapper` | none | 0.003 |
| `csvw_mapper` | `csvw_mapper` | none | 0.003 |
| `rml_mapper` | `rml_mapper` | none | 0.003 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `f2f5874c0324` with uncommitted changes; 1.553 s in all, peak memory 161.0 MB. `run.json` has the full record.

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
