<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · **[📖 Guide](../docs/README.md)**

<!-- /nav -->

# 📑 Reports

Benchmark results are written here by `make bench BENCH=<id>`, one folder per run under `benchmarks/<id>/<date>_<split>/`, and committed so they can be read and diffed. Each folder holds the run record (`run.json`), the spec as run, every item's predictions and counts (`items.jsonl`, without the item text), the estimates and comparisons (`results.json`), `report.md` and, for a test run, `conclusion.md`. [benchmarks/](benchmarks/README.md) lists every benchmark and its runs.

[Project overview](../README.md) · [Benchmarks](../docs/benchmarks.md) · [Testing](../docs/testing.md)

The earlier reports (the technique leaderboard, the gold-standard story, the cross-source identity baselines, the token-cost study, the modelling and schema reports and the ten-dataset run) were removed on 2026-12-16 together with the code that produced them, so that every conclusion is drawn again from scratch. [benchmarks.md](../docs/benchmarks.md) is the plan for the new benchmarks and says what each report will contain.

None of these reports publishes a graph: only the publishing workflow's gate does that (see [construction.md](../docs/construction.md#-the-publication-gate)).

<!-- pager -->

---

← [📦 Processed Data Workspace](../data/processed/README.md) · ↑ [📖 Guide](../docs/README.md) · [📥 Research intake report](../catalog/generated/intake_report.md) →

<!-- /pager -->
