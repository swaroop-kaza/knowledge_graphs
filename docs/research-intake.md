<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · **[🗺️ Plan](../catalog/generated/plan.md)** · [📖 Guide](README.md)

<!-- /nav -->

# 📥 Adding new research: the intake loop

New research should turn into implementation work automatically, without anyone re-reading everything. The intake loop gets it there, and repeats with every new appendix.

![The intake loop: add the research, rebuild with make research, read the intake report, extend the taxonomy rarely, implement, commit the catalog; the next intake is compared with that commit](images/intake-loop.svg)

| Step | Command or file | Who |
|---|---|---|
| [1. Add the research](#-1-add-the-research) | `research/*.docx` | you |
| [2. Rebuild](#-2-rebuild) | `make research` | automatic |
| [3. Read the intake report](#-3-read-the-intake-report) | `catalog/generated/intake_report.md` | you |
| [4. Extend the taxonomy, rarely and on purpose](#-4-extend-the-taxonomy-rarely-and-on-purpose) | `catalog/taxonomy.yaml` | a person, never automatic |
| [5. Implement](#️-5-implement) | `@variant(...)` | you |
| [6. Commit the catalog](#-6-commit-the-catalog) | `catalog/generated/`, `atlas/data/` | you |

[Keeping the conclusions honest](#️-keeping-the-conclusions-honest) covers the findings the atlas leads with.

## ➕ 1. Add the research

Put the new appendix in `research/`. Any `.docx` with the same shape as the existing appendices is read without code changes:

| Part | Shape |
|---|---|
| Title | a bold title paragraph, then an intro paragraph |
| Section headings | bold paragraphs with a bookmark and a trailing count, such as `LinkedIn posts (2,141)` or `2026 (5,373 papers)`; nesting is recovered from the counts |
| Entries | list paragraphs whose first run is a hyperlink, with metadata separated by ` · ` |

- **The appendix code** comes from the file name (`Appendix E  ….docx` → `E`).
- **A new section family** gets a proper source type from a row in `CHANNELS` (`src/knowledge_graphs/research/sources.py`).
- **Unmapped sections** are listed in the intake report.

## 🔄 2. Rebuild

```bash
make research
```

What it does, in order:

1. parses every appendix;
2. de-duplicates sources by normalised URL (a source listed in several places keeps every listing);
3. classifies each source onto the taxonomy;
4. recomputes the insights and the backlog;
5. compares the result with the **last committed catalog** (or, if nothing is committed yet, with the previous build).

Because the comparison is with the commit, rebuilding several times while you review does not wipe the report.

The build fails, and writes nothing misleading, when:

- the taxonomy is malformed (unknown keys, duplicate ids, bad regexes, dependency cycles);
- a registered variant names something that is not in the taxonomy;
- a conclusion in `catalog/conclusions.yaml` cites evidence or sources that no longer exist.

## 📋 3. Read the intake report

`catalog/generated/intake_report.md` (its figures are also on the atlas's *Plan* page) lists:

| Section | What to do |
|---|---|
| New sources per capability | Nothing, if the capability is *planned*. Its evidence and priority go up on their own. |
| Implemented capabilities with new evidence | Check whether the new sources describe a technique the variant doesn't cover yet. |
| New techniques mentioned | For a technique that has no variant yet, it's a candidate for the next variant. |
| Frequent terms in new, unclassified sources | Taxonomy candidates; go to step 4. |
| Sections with no channel mapping | Add a `CHANNELS` row (step 1). |
| Next to implement | The ready capabilities, ranked by √evidence × momentum. |

## 🌳 4. Extend the taxonomy, rarely and on purpose

A person reviews the unclassified terms; the taxonomy is never extended automatically. Prefer, in this order:

| Order | Change | When | Example or requirement |
|---|---|---|---|
| 1 | **Widen a matcher** | the concept exists but is phrased differently | `ranking_metrics` gained `rank-based evaluation` after the intake showed *A Unified Framework for Rank-based Evaluation Metrics* wasn't being tagged |
| 2 | **Add a technique** to an existing capability | the usual case: a new method for a known job | |
| 3 | **Add a capability** | only for a new job that existing ports can't express | the full set of fields: `why`, `how`, `port`, `implement`, `test`, `pitfalls`, `depends_on` |
| 4 | **Add a facet value** | a new domain, modality, genre or paradigm | facets never get code |

- **Quoting:** quote any value that contains a comma inside `{…}`, such as `name: 'Ranking metrics (MRR, Hits@k)'`; `make check` rejects the junk key an unquoted comma produces.
- **Then:** run `make check`, then `make research` again. The report counts the sources each change re-tags.

## 🛠️ 5. Implement

Follow [implementation-pattern.md](implementation-pattern.md). New research usually lands in one of three ways:

| The research brings | What you add | What tests it |
|---|---|---|
| a new technique for a capability that already has a port | a variant | the capability's contract suite |
| a new pitfall | a regression test on the existing variant | the test itself |
| a library or model to wrap | an adapter variant | the contract suite and a smoke test |

## 💾 6. Commit the catalog

- **What:** commit `catalog/generated/` and `atlas/data/` together with the taxonomy and code changes.
- **Why:** the committed `sources.jsonl.gz` becomes the baseline for the next intake.
- **Clean diffs:** outputs are deterministic, so unchanged inputs give byte-identical files.

## ⚖️ Keeping the conclusions honest

`catalog/conclusions.yaml` holds the findings the atlas leads with.

- **Evidence:** each claim cites evidence paths into `catalog/generated/insights.json` and catalog source ids.
- **Figures:** always recomputed from the current catalog, so if new research changes the picture (say, a trend reverses), the numbers on the atlas update on their own.
- **Wording:** a claim's wording is reviewed in the same change as the taxonomy.

<!-- pager -->

---

← [🧱 Adding a technique](implementation-pattern.md) · ↑ [🗺️ Plan](../catalog/generated/plan.md) · [🔧 Improvement plan](improvement-plan.md) →

<!-- /pager -->
