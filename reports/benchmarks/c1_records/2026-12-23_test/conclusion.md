<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# Conclusion: c1_records v1

## nyc_311

**Claim.** semantic_table_mapper is ahead of every other technique after Holm correction.

**Scope.** nyc_311 v1, test split, 800 records; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `direct_table_mapper`: Value F1 77.2 [77.1, 77.3]
- `semantic_table_mapper`: Value F1 94.4 [94.4, 94.5]
- `csvw_mapper`: Value F1 80.9 [80.8, 81.0]
- `rml_mapper`: Value F1 80.9 [80.8, 81.0]

## sec_apple_facts

**Claim.** semantic_table_mapper is ahead of every other technique after Holm correction.

**Scope.** sec_apple_facts v1, test split, 100 records; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `direct_table_mapper`: Value F1 84.0 [83.8, 84.1]
- `dotted_path_json_mapper`: Value F1 84.0 [83.8, 84.1]
- `jsonpath_mapper`: Value F1 61.9 [61.9, 62.0]
- `semantic_table_mapper`: Value F1 96.3 [96.3, 96.4]
- `rml_mapper`: Value F1 86.7 [86.6, 86.9]

## pubmed_articles

**Claim.** direct_table_mapper, dotted_path_json_mapper, semantic_table_mapper are equivalent within ±0.02; the simplest, direct_table_mapper, is named.

**Scope.** pubmed_articles v1, test split, 40 records; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `direct_table_mapper`: Value F1 97.1 [97.0, 97.3]
- `dotted_path_json_mapper`: Value F1 97.1 [97.0, 97.3]
- `jsonpath_mapper`: Value F1 53.0 [52.4, 53.6]
- `semantic_table_mapper`: Value F1 97.2 [96.9, 97.4]

## loghub_hdfs

**Claim.** semantic_table_mapper is ahead of every other technique after Holm correction.

**Scope.** loghub_hdfs v2, test split, 1,600 records; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `direct_table_mapper`: Value F1 10.6 [10.5, 10.8]
- `log_event_mapper`: Value F1 12.3 [12.2, 12.4]
- `semantic_table_mapper`: Value F1 13.7 [13.5, 13.8]

The paired differences, their intervals and the Holm-adjusted p-values are in `report.md`.

## Limits

- One dataset per format, so a result is about that file and not about every CSV, JSON, XML or log.
- What is compared are values, not the shape of the graph. A mapper that makes useful nodes and links out of columns gains nothing here, and one that puts a value under the wrong field name loses nothing.
- A value counts as the same when only its notation changed (10040 and "10040", a time with and without its zone). Field names that a graph adds, types and links are not values.
- The graph is read as a question sees it, through knowledge_view, so a bookkeeping value that this view lets through counts against every mapper that writes one.
- Relational databases are left out. The W3C mapping tests, the gold standard for R2RML and direct mappings, are not on disk.
- The mappings for CSVW and RML were written for these files by hand; the other mappers got none, which is how they are meant to be used.
- PubMed has 40 test articles, so only large differences can show there.

**What would overturn it.** A test run of a newer spec version (other data, other text, tuned settings) that reaches a different decision.

<!-- pager -->

---

↑ [🏁 Benchmark runs: c1_records](../README.md)

<!-- /pager -->
