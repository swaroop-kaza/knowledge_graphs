<!-- nav -->

[🏠 Home](../../../README.md) · **[💡 Findings](../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../catalog/generated/landscape.md) · [📚 Sources](../../../catalog/generated/sources.md) · [🗺️ Plan](../../../catalog/generated/plan.md) · [📖 Guide](../../../docs/README.md)

<!-- /nav -->

# 🏁 Benchmark runs: m1_entity_type

Written by `make bench BENCH=m1_entity_type`, one row per run, by date. The spec is [benchmarks/m1_entity_type/spec.yaml](../../../benchmarks/m1_entity_type/spec.yaml), and [benchmarks.md](../../../docs/benchmarks.md) explains how a run becomes a conclusion.

| Run | Spec | Split | Items | Decision | Files |
|---|---|---|---|---|---|
| 2026-12-22_dev | v1 | dev | 200 | **type_listed**: nothing named (no difference detected)<br>**type_not_listed**: nothing named (no difference detected) | [report](2026-12-22_dev/report.md) |
| 2026-12-23_dev | v2 | dev | 200 | **type_listed**: nothing named (no difference detected)<br>**type_not_listed**: qwen3_1.7b_mlx (best) | [report](2026-12-23_dev/report.md) · [changes](2026-12-23_dev/changes.md) |
| 2026-12-23_dev_2 | v3 | dev | 200 | **type_listed**: nothing named (no difference detected)<br>**type_not_listed**: qwen3_1.7b_mlx (best) | [report](2026-12-23_dev_2/report.md) · [changes](2026-12-23_dev_2/changes.md) |
| 2026-12-23_test | v1 | test | 800 | **type_listed**: nothing named (no difference detected)<br>**type_not_listed**: qwen3_1.7b_default_prompt (best) | [report](2026-12-23_test/report.md) · [conclusion](2026-12-23_test/conclusion.md) |
| 2026-12-23_test_2 | v2 | test | 800 | **type_listed**: nothing named (no difference detected)<br>**type_not_listed**: qwen3_1.7b_mlx (best)<br>⚠️ The times are rough. Unlike what the spec's limits say, other work ran on the machine during this run (tests, page builds), so read the seconds only as an order of magnitude. The accuracy is not affected: the three Llama entries, which did not change since version 1, gave exactly the same scores. | [report](2026-12-23_test_2/report.md) · [conclusion](2026-12-23_test_2/conclusion.md) · [changes](2026-12-23_test_2/changes.md) |
| 2026-12-23_test_3 | v3 | test | 800 | **type_listed**: nothing named (no difference detected)<br>**type_not_listed**: qwen3_1.7b_mlx (best) | [report](2026-12-23_test_3/report.md) · [conclusion](2026-12-23_test_3/conclusion.md) |

<!-- pager -->

---

↑ [🏁 Benchmark runs](../README.md)

<!-- /pager -->
