<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# s1_stores: what changed since 2026-12-23_test

The same techniques on the same requests of the test split, before (`2026-12-23_test`, v1, commit `f4f747f92c83`) and after (`2026-12-23_test_2`, v2, commit `23bd13063785`).

Each difference is after − before in Typical time, ms, paired by request, with its 95% interval and its p-value after Holm's correction within the group (10,000 resamples).

🟢 better than before · 🔴 worse · ⚪ exactly the same · 🟡 too close to call

## load_10k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 23.6 | 23.2 | 🟡 ÷1.02 | [÷1.03, ×1.00] | 0.1724 |
| `rdflib` | 447 | 439 | 🟡 ÷1.02 | [÷1.03, ÷1.01] | 0.1120 |
| `ladybug_view` | 117 | 116 | 🟡 ÷1.01 | [÷1.04, ×1.01] | 0.5267 |
| `ladybug` | 23,976 | 244 | 🟢 ÷98 | [÷105, ÷92] | 0.0156 |
| `ladybug_bulk` | 142 | 137 | 🟡 ÷1.03 | [÷1.07, ×1.00] | 0.5267 |
| `neo4j` | 577 | 549 | 🟡 ÷1.05 | [÷1.12, ×1.00] | 0.5267 |

## load_again_10k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 17.7 | 18.7 | 🟡 ×1.06 | [÷2.3, ×2.5] | 0.5418 |
| `rdflib` | 425 | 388 | 🟢 ÷1.09 | [÷1.11, ÷1.07] | 0.0156 |
| `ladybug_view` | 115 | 125 | 🔴 ×1.08 | [×1.06, ×1.10] | 0.0156 |
| `ladybug` | 20,660 | 284 | 🟢 ÷73 | [÷76, ÷69] | 0.0156 |
| `ladybug_bulk` | 30,000 | 202 | 🟢 ÷149 | [÷153, ÷143] | 0.0156 |
| `neo4j` | 467 | 378 | 🟢 ÷1.24 | [÷1.36, ÷1.13] | 0.0156 |

## look_up_10k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 0.001 | 0.001 | ⚪ ×1.00 | [×1.00, ×1.00] | 1.0000 |
| `rdflib` | 0.582 | 0.548 | 🟢 ÷1.06 | [÷1.08, ÷1.05] | 0.0006 |
| `ladybug_view` | 0.31 | 0.325 | 🔴 ×1.05 | [×1.01, ×1.08] | 0.0268 |
| `ladybug` | 0.381 | 0.369 | 🟡 ÷1.03 | [÷1.07, ×1.00] | 0.2043 |
| `ladybug_bulk` | 0.378 | 0.385 | 🟡 ×1.02 | [×1.00, ×1.04] | 0.2548 |
| `neo4j` | 5.2 | 3.3 | 🟢 ÷1.57 | [÷1.79, ÷1.40] | 0.0006 |

## two_steps_10k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 0.0014 | 0.00139 | 🟡 ÷1.01 | [÷1.03, ×1.00] | 0.3718 |
| `rdflib` | 0.878 | 0.788 | 🟢 ÷1.11 | [÷1.13, ÷1.10] | 0.0006 |
| `ladybug_view` | 1.55 | 1.59 | 🔴 ×1.03 | [×1.01, ×1.04] | 0.0068 |
| `ladybug` | 1.89 | 1.6 | 🟢 ÷1.19 | [÷1.25, ÷1.12] | 0.0006 |
| `ladybug_bulk` | 1.7 | 1.67 | 🟡 ÷1.01 | [÷1.04, ×1.01] | 0.3718 |
| `neo4j` | 5.18 | 4.67 | 🟡 ÷1.11 | [÷1.23, ÷1.02] | 0.0771 |

## shortest_path_10k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 0.0089 | 0.00884 | 🟡 ÷1.01 | [÷1.01, ×1.00] | 0.0722 |
| `ladybug_view` | 1.33 | 1.4 | 🔴 ×1.05 | [×1.03, ×1.07] | 0.0005 |
| `ladybug` | 1.48 | 1.45 | 🟡 ÷1.03 | [÷1.05, ×1.00] | 0.0612 |
| `ladybug_bulk` | 1.45 | 1.44 | 🟡 ÷1.01 | [÷1.02, ×1.01] | 0.4355 |
| `neo4j` | 4.82 | 4.28 | 🟢 ÷1.13 | [÷1.20, ÷1.06] | 0.0012 |

## most_linked_10k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 1.49 | 1.47 | 🟢 ÷1.01 | [÷1.02, ÷1.01] | 0.0006 |
| `rdflib` | 140 | 136 | 🟢 ÷1.03 | [÷1.04, ÷1.02] | 0.0006 |
| `ladybug_view` | 1.88 | 2.01 | 🔴 ×1.07 | [×1.05, ×1.08] | 0.0006 |
| `ladybug` | 2.2 | 2 | 🟢 ÷1.10 | [÷1.13, ÷1.07] | 0.0006 |
| `ladybug_bulk` | 1.41 | 2.03 | 🔴 ×1.44 | [×1.42, ×1.46] | 0.0006 |
| `neo4j` | 5.87 | 7.82 | 🔴 ×1.33 | [×1.30, ×1.37] | 0.0006 |

## load_100k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 452 | 445 | 🟢 ÷1.02 | [÷1.02, ÷1.01] | 0.0130 |
| `rdflib` | 3,952 | 3,987 | 🟡 ×1.01 | [÷1.01, ×1.03] | 0.4080 |
| `ladybug_view` | 1,273 | 1,297 | 🔴 ×1.02 | [×1.01, ×1.03] | 0.0336 |
| `ladybug_bulk` | 781 | 745 | 🟢 ÷1.05 | [÷1.08, ÷1.02] | 0.0336 |
| `neo4j` | 4,506 | 4,574 | 🟡 ×1.02 | [÷1.01, ×1.03] | 0.3306 |

Not in the earlier run: `ladybug`.

## load_again_100k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 437 | 358 | 🟡 ÷1.22 | [÷1.81, ×1.15] | 0.6373 |
| `rdflib` | 3,238 | 3,354 | 🟡 ×1.04 | [×1.01, ×1.07] | 0.1950 |
| `ladybug_view` | 1,252 | 1,272 | 🔴 ×1.02 | [×1.01, ×1.02] | 0.0130 |
| `ladybug_bulk` | 30,000 | 1,960 | 🟢 ÷15 | [÷15, ÷15] | 0.0130 |
| `neo4j` | 3,744 | 3,752 | 🟡 ×1.00 | [÷1.02, ×1.02] | 0.8276 |

Not in the earlier run: `ladybug`.

## look_up_100k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 0.00102 | 0.00135 | 🔴 ×1.33 | [×1.23, ×1.43] | 0.0005 |
| `rdflib` | 0.58 | 0.583 | 🟡 ×1.01 | [×1.00, ×1.02] | 0.5889 |
| `ladybug_view` | 0.318 | 0.317 | 🟡 ×1.00 | [÷1.04, ×1.03] | 0.8526 |
| `ladybug_bulk` | 0.379 | 0.364 | 🟢 ÷1.04 | [÷1.07, ÷1.01] | 0.0327 |
| `neo4j` | 1.68 | 1.86 | 🔴 ×1.11 | [×1.08, ×1.13] | 0.0005 |

Not in the earlier run: `ladybug`.

## two_steps_100k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 0.00278 | 0.00255 | 🟢 ÷1.09 | [÷1.12, ÷1.06] | 0.0005 |
| `rdflib` | 0.839 | 0.822 | 🟢 ÷1.02 | [÷1.03, ÷1.01] | 0.0005 |
| `ladybug_view` | 2.1 | 2.2 | 🔴 ×1.05 | [×1.03, ×1.07] | 0.0005 |
| `ladybug_bulk` | 5.84 | 2.24 | 🟢 ÷2.6 | [÷2.7, ÷2.6] | 0.0005 |
| `neo4j` | 2.14 | 2.07 | 🟢 ÷1.04 | [÷1.07, ÷1.01] | 0.0220 |

Not in the earlier run: `ladybug`.

## shortest_path_100k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 0.0171 | 0.0157 | 🟢 ÷1.09 | [÷1.12, ÷1.05] | 0.0004 |
| `ladybug_view` | 1.8 | 1.79 | 🟡 ÷1.01 | [÷1.03, ×1.01] | 0.5824 |
| `ladybug_bulk` | 1.89 | 1.85 | 🟢 ÷1.02 | [÷1.04, ÷1.01] | 0.0342 |
| `neo4j` | 2.23 | 3.38 | 🔴 ×1.52 | [×1.38, ×1.68] | 0.0004 |

Not in the earlier run: `ladybug`.

## most_linked_100k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 27.7 | 26.8 | 🟢 ÷1.03 | [÷1.05, ÷1.01] | 0.0090 |
| `rdflib` | 1,399 | 1,388 | 🟡 ÷1.01 | [÷1.02, ×1.00] | 0.1338 |
| `ladybug_view` | 12.3 | 12.7 | 🔴 ×1.03 | [×1.02, ×1.04] | 0.0005 |
| `ladybug_bulk` | 6.28 | 12.5 | 🔴 ×1.99 | [×1.96, ×2.0] | 0.0005 |
| `neo4j` | 32.6 | 37.6 | 🔴 ×1.15 | [×1.12, ×1.19] | 0.0005 |

Not in the earlier run: `ladybug`.

<!-- pager -->

---

↑ [🏁 Benchmark runs: s1_stores](../README.md)

<!-- /pager -->
