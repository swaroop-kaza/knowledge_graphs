<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# s1_stores: what changed since 2026-12-22_dev

The same techniques on the same requests of the dev split, before (`2026-12-22_dev`, v1, commit `f2f5874c0324`) and after (`2026-12-23_dev`, v2, commit `f4f747f92c83` with uncommitted changes).

Each difference is after − before in Typical time, ms, paired by request, with its 95% interval and its p-value after Holm's correction within the group (10,000 resamples).

🟢 better than before · 🔴 worse · ⚪ exactly the same · 🟡 too close to call

## load_10k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 34.2 | 35.1 | 🟡 ×1.03 | [÷1.01, ×1.07] | 1.0000 |
| `rdflib` | 451 | 484 | 🟡 ×1.07 | [×1.06, ×1.09] | 1.0000 |
| `ladybug_view` | 119 | 125 | 🟡 ×1.05 | [÷1.01, ×1.09] | 1.0000 |
| `ladybug` | 19,781 | 233 | 🟡 ÷85 | [÷88, ÷82] | 1.0000 |
| `ladybug_bulk` | 138 | 135 | 🟡 ÷1.02 | [÷1.06, ×1.00] | 1.0000 |
| `neo4j` | 453 | 727 | 🟡 ×1.60 | [×1.05, ×3.0] | 1.0000 |

## load_again_10k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 12.6 | 12.8 | 🟡 ×1.02 | [×1.02, ×1.03] | 1.0000 |
| `rdflib` | 400 | 426 | 🟡 ×1.07 | [×1.06, ×1.07] | 1.0000 |
| `ladybug_view` | 118 | 123 | 🟡 ×1.04 | [×1.01, ×1.09] | 1.0000 |
| `ladybug` | 17,641 | 271 | 🟡 ÷65 | [÷70, ÷59] | 1.0000 |
| `ladybug_bulk` | 30,000 | 192 | 🟡 ÷156 | [÷158, ÷154] | 1.0000 |
| `neo4j` | 338 | 369 | 🟡 ×1.09 | [÷1.03, ×1.27] | 1.0000 |

## look_up_10k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 0.001 | 0.00108 | 🟡 ×1.08 | [×1.02, ×1.15] | 0.0969 |
| `rdflib` | 0.539 | 0.554 | 🔴 ×1.03 | [×1.02, ×1.03] | 0.0006 |
| `ladybug_view` | 0.341 | 0.336 | 🟡 ÷1.02 | [÷1.06, ×1.03] | 1.0000 |
| `ladybug` | 0.406 | 0.373 | 🟢 ÷1.09 | [÷1.15, ÷1.03] | 0.0228 |
| `ladybug_bulk` | 0.399 | 0.392 | 🟡 ÷1.02 | [÷1.06, ×1.03] | 1.0000 |
| `neo4j` | 2.87 | 3.24 | 🔴 ×1.13 | [×1.09, ×1.18] | 0.0006 |

## two_steps_10k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 0.00133 | 0.00142 | 🔴 ×1.07 | [×1.02, ×1.14] | 0.0498 |
| `rdflib` | 0.781 | 0.795 | 🔴 ×1.02 | [×1.01, ×1.03] | 0.0010 |
| `ladybug_view` | 1.58 | 1.58 | 🟡 ×1.00 | [÷1.03, ×1.03] | 0.9818 |
| `ladybug` | 1.83 | 1.6 | 🟢 ÷1.14 | [÷1.24, ÷1.06] | 0.0140 |
| `ladybug_bulk` | 1.6 | 1.57 | 🟡 ÷1.02 | [÷1.06, ×1.01] | 0.3204 |
| `neo4j` | 3.71 | 5.16 | 🔴 ×1.39 | [×1.31, ×1.47] | 0.0006 |

## shortest_path_10k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 0.00918 | 0.00969 | 🟡 ×1.06 | [×1.01, ×1.10] | 0.0552 |
| `ladybug_view` | 1.34 | 1.33 | 🟡 ÷1.01 | [÷1.03, ×1.01] | 1.0000 |
| `ladybug` | 1.48 | 1.43 | 🟡 ÷1.03 | [÷1.06, ×1.00] | 0.1383 |
| `ladybug_bulk` | 1.4 | 1.41 | 🟡 ×1.00 | [÷1.03, ×1.04] | 1.0000 |
| `neo4j` | 3.94 | 4.89 | 🔴 ×1.24 | [×1.18, ×1.30] | 0.0005 |

## most_linked_10k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 1.45 | 1.47 | 🔴 ×1.01 | [×1.01, ×1.02] | 0.0006 |
| `rdflib` | 130 | 132 | 🔴 ×1.01 | [×1.01, ×1.02] | 0.0006 |
| `ladybug_view` | 1.95 | 1.93 | 🟡 ÷1.01 | [÷1.03, ×1.01] | 0.3298 |
| `ladybug` | 2.04 | 1.91 | 🟢 ÷1.07 | [÷1.13, ÷1.02] | 0.0138 |
| `ladybug_bulk` | 1.36 | 1.91 | 🔴 ×1.40 | [×1.35, ×1.46] | 0.0006 |
| `neo4j` | 7.24 | 8.14 | 🔴 ×1.12 | [×1.07, ×1.18] | 0.0006 |

## load_100k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 460 | 488 | 🟡 ×1.06 | [×1.05, ×1.07] | 1.0000 |
| `rdflib` | 3,918 | 4,111 | 🟡 ×1.05 | [×1.05, ×1.05] | 1.0000 |
| `ladybug_view` | 1,259 | 1,341 | 🟡 ×1.07 | [×1.06, ×1.07] | 1.0000 |
| `ladybug_bulk` | 736 | 728 | 🟡 ÷1.01 | [÷1.02, ×1.00] | 1.0000 |
| `neo4j` | 5,304 | 4,999 | 🟡 ÷1.06 | [÷1.15, ×1.00] | 1.0000 |

Not in the earlier run: `ladybug`.

## load_again_100k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 407 | 433 | 🟡 ×1.06 | [×1.04, ×1.08] | 1.0000 |
| `rdflib` | 3,015 | 3,084 | 🟡 ×1.02 | [×1.01, ×1.04] | 1.0000 |
| `ladybug_view` | 1,194 | 1,261 | 🟡 ×1.06 | [×1.05, ×1.06] | 1.0000 |
| `ladybug_bulk` | 30,000 | 1,909 | 🟡 ÷16 | [÷16, ÷16] | 1.0000 |
| `neo4j` | 3,774 | 3,742 | 🟡 ÷1.01 | [÷1.08, ×1.03] | 1.0000 |

Not in the earlier run: `ladybug`.

## look_up_100k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 0.00187 | 0.00124 | 🟢 ÷1.51 | [÷1.79, ÷1.24] | 0.0015 |
| `rdflib` | 0.549 | 0.546 | 🟡 ÷1.01 | [÷1.02, ×1.01] | 0.8147 |
| `ladybug_view` | 0.342 | 0.36 | 🟡 ×1.05 | [÷1.02, ×1.13] | 0.5690 |
| `ladybug_bulk` | 0.383 | 0.392 | 🟡 ×1.02 | [÷1.04, ×1.09] | 0.8147 |
| `neo4j` | 2.73 | 2.9 | 🔴 ×1.06 | [×1.03, ×1.11] | 0.0136 |

Not in the earlier run: `ladybug`.

## two_steps_100k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 0.00291 | 0.00264 | 🟢 ÷1.10 | [÷1.16, ÷1.05] | 0.0045 |
| `rdflib` | 0.788 | 0.795 | 🟡 ×1.01 | [÷1.01, ×1.03] | 0.4176 |
| `ladybug_view` | 2.08 | 2.27 | 🔴 ×1.09 | [×1.06, ×1.13] | 0.0008 |
| `ladybug_bulk` | 5.76 | 2.24 | 🟢 ÷2.6 | [÷2.6, ÷2.5] | 0.0005 |
| `neo4j` | 3.68 | 3.27 | 🟢 ÷1.12 | [÷1.20, ÷1.05] | 0.0045 |

Not in the earlier run: `ladybug`.

## shortest_path_100k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 0.0152 | 0.0157 | 🟡 ×1.03 | [×1.00, ×1.07] | 0.3087 |
| `ladybug_view` | 1.78 | 1.81 | 🟡 ×1.02 | [×1.00, ×1.04] | 0.3087 |
| `ladybug_bulk` | 1.88 | 1.87 | 🟡 ÷1.01 | [÷1.04, ×1.03] | 0.7785 |
| `neo4j` | 3.76 | 3.43 | 🟢 ÷1.09 | [÷1.17, ÷1.03] | 0.0464 |

Not in the earlier run: `ladybug`.

## most_linked_100k

| Technique | Before | After | Difference | 95% interval | p after Holm |
|---|---|---|---|---|---|
| `networkx` | 23.4 | 25 | 🔴 ×1.07 | [×1.05, ×1.09] | 0.0005 |
| `rdflib` | 1,348 | 1,361 | 🔴 ×1.01 | [×1.01, ×1.01] | 0.0005 |
| `ladybug_view` | 11.9 | 12.1 | 🟡 ×1.01 | [×1.00, ×1.03] | 0.1940 |
| `ladybug_bulk` | 6.14 | 12 | 🔴 ×1.96 | [×1.91, ×2.0] | 0.0005 |
| `neo4j` | 32.6 | 35 | 🔴 ×1.07 | [×1.04, ×1.10] | 0.0005 |

Not in the earlier run: `ladybug`.

<!-- pager -->

---

↑ [🏁 Benchmark runs: s1_stores](../README.md)

<!-- /pager -->
