<!-- nav -->

[🏠 Home](../../../README.md) · **[💡 Findings](../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../catalog/generated/landscape.md) · [📚 Sources](../../../catalog/generated/sources.md) · [🗺️ Plan](../../../catalog/generated/plan.md) · [📖 Guide](../../../docs/README.md)

<!-- /nav -->

# 🏁 Benchmark runs: s1_stores

Written by `make bench BENCH=s1_stores`, one row per run, by date. The spec is [benchmarks/s1_stores/spec.yaml](../../../benchmarks/s1_stores/spec.yaml), and [benchmarks.md](../../../docs/benchmarks.md) explains how a run becomes a conclusion.

| Run | Spec | Split | Items | Decision | Files |
|---|---|---|---|---|---|
| 2026-12-22_dev | v1 | dev | 252 | **load_10k**: nothing named (no difference detected)<br>**load_again_10k**: nothing named (no difference detected)<br>**look_up_10k**: networkx (best)<br>**two_steps_10k**: networkx (best)<br>**shortest_path_10k**: networkx (best)<br>**most_linked_10k**: ladybug_bulk (best)<br>**load_100k**: nothing named (no difference detected)<br>**load_again_100k**: nothing named (no difference detected)<br>**look_up_100k**: networkx (best)<br>**two_steps_100k**: networkx (best)<br>**shortest_path_100k**: networkx (best)<br>**most_linked_100k**: ladybug_bulk (best) | [report](2026-12-22_dev/report.md) |
| 2026-12-23_dev | v2 | dev | 252 | **load_10k**: nothing named (no difference detected)<br>**load_again_10k**: nothing named (no difference detected)<br>**look_up_10k**: networkx (best)<br>**two_steps_10k**: networkx (best)<br>**shortest_path_10k**: networkx (best)<br>**most_linked_10k**: networkx (best)<br>**load_100k**: nothing named (no difference detected)<br>**load_again_100k**: nothing named (no difference detected)<br>**look_up_100k**: networkx (best)<br>**two_steps_100k**: networkx (best)<br>**shortest_path_100k**: networkx (best)<br>**most_linked_100k**: ladybug_view (equivalent) | [report](2026-12-23_dev/report.md) · [changes](2026-12-23_dev/changes.md) |
| 2026-12-23_test | v1 | test | 840 | **load_10k**: networkx (best)<br>**load_again_10k**: networkx (best)<br>**look_up_10k**: networkx (best)<br>**two_steps_10k**: networkx (best)<br>**shortest_path_10k**: networkx (best)<br>**most_linked_10k**: ladybug_bulk (best)<br>**load_100k**: networkx (best)<br>**load_again_100k**: networkx (best)<br>**look_up_100k**: networkx (best)<br>**two_steps_100k**: networkx (best)<br>**shortest_path_100k**: networkx (best)<br>**most_linked_100k**: ladybug_bulk (best) | [report](2026-12-23_test/report.md) · [conclusion](2026-12-23_test/conclusion.md) |
| 2026-12-23_test_2 | v2 | test | 840 | **load_10k**: networkx (best)<br>**load_again_10k**: networkx (best)<br>**look_up_10k**: networkx (best)<br>**two_steps_10k**: networkx (best)<br>**shortest_path_10k**: networkx (best)<br>**most_linked_10k**: networkx (best)<br>**load_100k**: networkx (best)<br>**load_again_100k**: networkx (best)<br>**look_up_100k**: networkx (best)<br>**two_steps_100k**: networkx (best)<br>**shortest_path_100k**: networkx (best)<br>**most_linked_100k**: ladybug_bulk (best) | [report](2026-12-23_test_2/report.md) · [conclusion](2026-12-23_test_2/conclusion.md) · [changes](2026-12-23_test_2/changes.md) |

<!-- pager -->

---

↑ [🏁 Benchmark runs](../README.md)

<!-- /pager -->
