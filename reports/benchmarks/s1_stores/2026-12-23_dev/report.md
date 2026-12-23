<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# s1_stores v2: dev run of 2026-12-23

Which graph store answers which kind of request fastest on one machine, at 10,000 and 100,000 edges, when each is written and asked the way this library does it?

Metric: Typical time, ms, lower is better, with 95% intervals (10,000 resamples of one request). Margin a ratio of ×1.26; α = 0.05 after Holm, within each group.

## load_10k

3 requests from synthetic graph, 10,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 35.1 | [13.9, 211] | 14.7 | 192 | 0.0 | 0 | 0.246 |
| `rdflib` | 484 | [407, 650] | 430 | 628 | 0.0 | 0 | 1.62 |
| `ladybug_view` | 125 | [73.8, 298] | 89.8 | 277 | 0.0 | 0 | 0.473 |
| `ladybug` | 233 | [229, 236] | 235 | 236 | 0.0 | 0 | 0.832 |
| `ladybug_bulk` | 135 | [134, 136] | 135 | 136 | 0.0 | 0 | 0.489 |
| `neo4j` | 727 | [482, 1,334] | 598 | 1,261 | 0.0 | 0 | 3.11 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.07 | [×0.02, ×0.49] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug_view` | ×0.28 | [×0.05, ×2.86] | 0.5093 | 1.0000 | no | no |
| `networkx` − `ladybug` | ×0.15 | [×0.06, ×0.90] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug_bulk` | ×0.26 | [×0.10, ×1.55] | 0.5093 | 1.0000 | no | no |
| `networkx` − `neo4j` | ×0.05 | [×0.01, ×0.35] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug_view` | ×3.86 | [×2.18, ×5.83] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug` | ×2.08 | [×1.73, ×2.83] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug_bulk` | ×3.59 | [×3.04, ×4.82] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `neo4j` | ×0.67 | [×0.30, ×1.35] | 0.4922 | 1.0000 | no | no |
| `ladybug_view` − `ladybug` | ×0.54 | [×0.31, ×1.30] | 0.4922 | 1.0000 | no | no |
| `ladybug_view` − `ladybug_bulk` | ×0.93 | [×0.54, ×2.21] | 1.0000 | 1.0000 | no | no |
| `ladybug_view` − `neo4j` | ×0.17 | [×0.07, ×0.62] | 0.2496 | 1.0000 | no | no |
| `ladybug` − `ladybug_bulk` | ×1.73 | [×1.70, ×1.76] | 0.2496 | 1.0000 | no | no |
| `ladybug` − `neo4j` | ×0.32 | [×0.18, ×0.48] | 0.2496 | 1.0000 | no | no |
| `ladybug_bulk` − `neo4j` | ×0.19 | [×0.10, ×0.28] | 0.2496 | 1.0000 | no | no |

**Decision (no difference detected).** networkx leads, but its difference to rdflib, ladybug_view, ladybug, ladybug_bulk, neo4j is neither significant nor inside ±0.1: no difference detected at this sample size.

## load_again_10k

3 requests from synthetic graph, 10,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 12.8 | [12.5, 13.3] | 12.7 | 13.3 | 0.0 | 0 | 0.0436 |
| `rdflib` | 426 | [417, 430] | 430 | 430 | 0.0 | 0 | 1.4 |
| `ladybug_view` | 123 | [76.7, 311] | 77.3 | 288 | 0.0 | 0 | 0.469 |
| `ladybug` | 271 | [253, 301] | 260 | 297 | 0.0 | 0 | 0.82 |
| `ladybug_bulk` | 192 | [190, 195] | 191 | 195 | 0.0 | 0 | 0.581 |
| `neo4j` | 369 | [332, 436] | 347 | 427 | 0.0 | 0 | 1.15 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.03 | [×0.03, ×0.03] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug_view` | ×0.10 | [×0.04, ×0.17] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug` | ×0.05 | [×0.04, ×0.05] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug_bulk` | ×0.07 | [×0.07, ×0.07] | 0.2496 | 1.0000 | no | no |
| `networkx` − `neo4j` | ×0.03 | [×0.03, ×0.04] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug_view` | ×3.47 | [×1.38, ×5.56] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug` | ×1.57 | [×1.43, ×1.65] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug_bulk` | ×2.22 | [×2.14, ×2.26] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `neo4j` | ×1.15 | [×0.96, ×1.29] | 0.4977 | 1.0000 | no | no |
| `ladybug_view` − `ladybug` | ×0.45 | [×0.30, ×1.03] | 0.4922 | 1.0000 | no | no |
| `ladybug_view` − `ladybug_bulk` | ×0.64 | [×0.39, ×1.63] | 0.4922 | 1.0000 | no | no |
| `ladybug_view` − `neo4j` | ×0.33 | [×0.18, ×0.94] | 0.2496 | 1.0000 | no | no |
| `ladybug` − `ladybug_bulk` | ×1.41 | [×1.30, ×1.58] | 0.2496 | 1.0000 | no | no |
| `ladybug` − `neo4j` | ×0.73 | [×0.58, ×0.91] | 0.2496 | 1.0000 | no | no |
| `ladybug_bulk` − `neo4j` | ×0.52 | [×0.45, ×0.58] | 0.2496 | 1.0000 | no | no |

**Decision (no difference detected).** networkx leads, but its difference to rdflib, ladybug_view, ladybug, ladybug_bulk, neo4j is neither significant nor inside ±0.1: no difference detected at this sample size.

## look_up_10k

30 requests from synthetic graph, 10,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.00108 | [0.00102, 0.00115] | 0.000375 | 0.00155 | 0.0 | 0 | 0.0001 |
| `rdflib` | 0.554 | [0.538, 0.572] | 0.553 | 0.658 | 0.0 | 0 | 0.0186 |
| `ladybug_view` | 0.336 | [0.323, 0.349] | 0.335 | 0.396 | 0.0 | 0 | 0.0127 |
| `ladybug` | 0.373 | [0.359, 0.389] | 0.368 | 0.439 | 0.0 | 0 | 0.0126 |
| `ladybug_bulk` | 0.392 | [0.376, 0.411] | 0.379 | 0.512 | 0.0 | 0 | 0.0134 |
| `neo4j` | 3.24 | [3.1, 3.42] | 3.12 | 3.94 | 0.0 | 0 | 0.138 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×1.65 | [×1.57, ×1.73] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×1.48 | [×1.41, ×1.56] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×1.41 | [×1.34, ×1.49] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×0.17 | [×0.16, ×0.18] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×0.90 | [×0.85, ×0.95] | 0.0006 | 0.0015 | yes | yes |
| `ladybug_view` − `ladybug_bulk` | ×0.86 | [×0.80, ×0.91] | 0.0001 | 0.0015 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.10 | [×0.10, ×0.11] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×0.95 | [×0.90, ×1.00] | 0.0594 | 0.0594 | no | yes |
| `ladybug` − `neo4j` | ×0.12 | [×0.11, ×0.12] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.12 | [×0.11, ×0.13] | 0.0001 | 0.0015 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## two_steps_10k

30 requests from synthetic graph, 10,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.00142 | [0.00137, 0.0015] | 0.00142 | 0.00158 | 0.0 | 0 | 0.0001 |
| `rdflib` | 0.795 | [0.783, 0.812] | 0.783 | 0.87 | 0.0 | 0 | 0.0264 |
| `ladybug_view` | 1.58 | [1.55, 1.61] | 1.57 | 1.73 | 0.0 | 0 | 0.0534 |
| `ladybug` | 1.6 | [1.55, 1.66] | 1.61 | 1.79 | 0.0 | 0 | 0.0534 |
| `ladybug_bulk` | 1.57 | [1.53, 1.61] | 1.57 | 1.77 | 0.0 | 0 | 0.0526 |
| `neo4j` | 5.16 | [4.94, 5.4] | 5.05 | 6.35 | 0.0 | 0 | 0.225 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×0.50 | [×0.49, ×0.52] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×0.50 | [×0.48, ×0.51] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×0.51 | [×0.49, ×0.52] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×0.15 | [×0.15, ×0.16] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×0.99 | [×0.95, ×1.02] | 0.4250 | 0.8499 | no | yes |
| `ladybug_view` − `ladybug_bulk` | ×1.01 | [×0.97, ×1.04] | 0.6644 | 0.8499 | no | yes |
| `ladybug_view` − `neo4j` | ×0.31 | [×0.29, ×0.32] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.02 | [×0.98, ×1.06] | 0.2826 | 0.8477 | no | yes |
| `ladybug` − `neo4j` | ×0.31 | [×0.30, ×0.33] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.30 | [×0.29, ×0.32] | 0.0001 | 0.0015 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## shortest_path_10k

30 requests from synthetic graph, 10,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.00969 | [0.00853, 0.0109] | 0.00983 | 0.0163 | 0.0 | 0 | 0.0006 |
| `ladybug_view` | 1.33 | [1.29, 1.37] | 1.34 | 1.5 | 0.0 | 0 | 0.0459 |
| `ladybug` | 1.43 | [1.39, 1.48] | 1.42 | 1.63 | 0.0 | 0 | 0.0478 |
| `ladybug_bulk` | 1.41 | [1.36, 1.45] | 1.44 | 1.56 | 0.0 | 0 | 0.047 |
| `neo4j` | 4.89 | [4.62, 5.18] | 4.9 | 6.19 | 0.0 | 0 | 0.221 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `ladybug_view` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `ladybug_view` − `ladybug` | ×0.93 | [×0.90, ×0.96] | 0.0005 | 0.0015 | yes | yes |
| `ladybug_view` − `ladybug_bulk` | ×0.95 | [×0.92, ×0.97] | 0.0017 | 0.0034 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.27 | [×0.26, ×0.29] | 0.0001 | 0.0010 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.02 | [×0.98, ×1.05] | 0.3491 | 0.3491 | no | yes |
| `ladybug` − `neo4j` | ×0.29 | [×0.27, ×0.31] | 0.0001 | 0.0010 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.29 | [×0.27, ×0.31] | 0.0001 | 0.0010 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## most_linked_10k

30 requests from synthetic graph, 10,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 1.47 | [1.47, 1.47] | 1.46 | 1.49 | 0.0 | 0 | 0.0489 |
| `rdflib` | 132 | [117, 154] | 113 | 354 | 0.0 | 0 | 4.71 |
| `ladybug_view` | 1.93 | [1.91, 1.95] | 1.93 | 2.03 | 0.0 | 0 | 0.0666 |
| `ladybug` | 1.91 | [1.88, 1.94] | 1.9 | 2.09 | 0.0 | 0 | 0.0645 |
| `ladybug_bulk` | 1.91 | [1.86, 1.96] | 1.89 | 2.19 | 0.0 | 0 | 0.0641 |
| `neo4j` | 8.14 | [7.74, 8.6] | 7.74 | 11 | 0.0 | 0 | 0.329 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×0.76 | [×0.75, ×0.77] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×0.77 | [×0.76, ×0.78] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.77 | [×0.75, ×0.79] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `neo4j` | ×0.18 | [×0.17, ×0.19] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×68.28 | [×60.51, ×79.63] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×69.04 | [×61.04, ×80.38] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×69.16 | [×61.03, ×80.64] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×16.19 | [×14.01, ×19.10] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×1.01 | [×0.99, ×1.03] | 0.3549 | 1.0000 | no | yes |
| `ladybug_view` − `ladybug_bulk` | ×1.01 | [×0.98, ×1.04] | 0.3923 | 1.0000 | no | yes |
| `ladybug_view` − `neo4j` | ×0.24 | [×0.23, ×0.25] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.00 | [×0.97, ×1.04] | 0.9302 | 1.0000 | no | yes |
| `ladybug` − `neo4j` | ×0.23 | [×0.22, ×0.25] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.23 | [×0.22, ×0.25] | 0.0001 | 0.0015 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## load_100k

3 requests from synthetic graph, 100,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 488 | [409, 670] | 425 | 645 | 0.0 | 0 | 1.58 |
| `rdflib` | 4,111 | [3,957, 4,212] | 4,169 | 4,207 | 0.0 | 0 | 13.5 |
| `ladybug_view` | 1,341 | [1,181, 1,469] | 1,391 | 1,461 | 0.0 | 0 | 4.06 |
| `ladybug` | 2,563 | [2,543, 2,575] | 2,572 | 2,574 | 0.0 | 0 | 7.93 |
| `ladybug_bulk` | 728 | [725, 731] | 728 | 731 | 0.0 | 0 | 2.29 |
| `neo4j` | 4,999 | [4,567, 5,951] | 4,597 | 5,815 | 0.0 | 0 | 18 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.12 | [×0.10, ×0.16] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug_view` | ×0.36 | [×0.29, ×0.48] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug` | ×0.19 | [×0.16, ×0.26] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug_bulk` | ×0.67 | [×0.56, ×0.92] | 0.2496 | 1.0000 | no | no |
| `networkx` − `neo4j` | ×0.10 | [×0.07, ×0.15] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug_view` | ×3.07 | [×2.87, ×3.35] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug` | ×1.60 | [×1.54, ×1.66] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug_bulk` | ×5.65 | [×5.41, ×5.81] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `neo4j` | ×0.82 | [×0.67, ×0.92] | 0.2496 | 1.0000 | no | no |
| `ladybug_view` − `ladybug` | ×0.52 | [×0.46, ×0.58] | 0.2496 | 1.0000 | no | no |
| `ladybug_view` − `ladybug_bulk` | ×1.84 | [×1.62, ×2.03] | 0.2496 | 1.0000 | no | no |
| `ladybug_view` − `neo4j` | ×0.27 | [×0.20, ×0.32] | 0.2496 | 1.0000 | no | no |
| `ladybug` − `ladybug_bulk` | ×3.52 | [×3.51, ×3.53] | 0.2496 | 1.0000 | no | no |
| `ladybug` − `neo4j` | ×0.51 | [×0.43, ×0.56] | 0.2496 | 1.0000 | no | no |
| `ladybug_bulk` − `neo4j` | ×0.15 | [×0.12, ×0.16] | 0.2496 | 1.0000 | no | no |

**Decision (no difference detected).** networkx leads, but its difference to rdflib, ladybug_view, ladybug, ladybug_bulk, neo4j is neither significant nor inside ±0.1: no difference detected at this sample size.

## load_again_100k

3 requests from synthetic graph, 100,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 433 | [412, 446] | 442 | 446 | 0.0 | 0 | 1.38 |
| `rdflib` | 3,084 | [2,905, 3,354] | 3,010 | 3,320 | 0.0 | 0 | 10.4 |
| `ladybug_view` | 1,261 | [1,169, 1,466] | 1,171 | 1,437 | 0.0 | 0 | 3.81 |
| `ladybug` | 3,002 | [2,946, 3,046] | 3,016 | 3,043 | 0.0 | 0 | 9.02 |
| `ladybug_bulk` | 1,909 | [1,895, 1,920] | 1,914 | 1,919 | 0.0 | 0 | 5.74 |
| `neo4j` | 3,742 | [3,504, 3,893] | 3,842 | 3,888 | 0.0 | 0 | 11.3 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.14 | [×0.13, ×0.15] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug_view` | ×0.34 | [×0.30, ×0.38] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug` | ×0.14 | [×0.14, ×0.15] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug_bulk` | ×0.23 | [×0.22, ×0.23] | 0.2496 | 1.0000 | no | no |
| `networkx` − `neo4j` | ×0.12 | [×0.11, ×0.13] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug_view` | ×2.44 | [×2.29, ×2.57] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug` | ×1.03 | [×0.99, ×1.11] | 1.0000 | 1.0000 | no | yes |
| `rdflib` − `ladybug_bulk` | ×1.62 | [×1.53, ×1.75] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `neo4j` | ×0.82 | [×0.75, ×0.87] | 0.2496 | 1.0000 | no | no |
| `ladybug_view` − `ladybug` | ×0.42 | [×0.38, ×0.49] | 0.2496 | 1.0000 | no | no |
| `ladybug_view` − `ladybug_bulk` | ×0.66 | [×0.61, ×0.76] | 0.2496 | 1.0000 | no | no |
| `ladybug_view` − `neo4j` | ×0.34 | [×0.30, ×0.38] | 0.2496 | 1.0000 | no | no |
| `ladybug` − `ladybug_bulk` | ×1.57 | [×1.55, ×1.59] | 0.2496 | 1.0000 | no | no |
| `ladybug` − `neo4j` | ×0.80 | [×0.76, ×0.87] | 0.2496 | 1.0000 | no | no |
| `ladybug_bulk` − `neo4j` | ×0.51 | [×0.49, ×0.55] | 0.2496 | 1.0000 | no | no |

**Decision (no difference detected).** networkx leads, but its difference to rdflib, ladybug_view, ladybug, ladybug_bulk, neo4j is neither significant nor inside ±0.1: no difference detected at this sample size.

## look_up_100k

30 requests from synthetic graph, 100,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.00124 | [0.00107, 0.00149] | 0.000771 | 0.00321 | 0.0 | 0 | 0.0001 |
| `rdflib` | 0.546 | [0.535, 0.56] | 0.549 | 0.569 | 0.0 | 0 | 0.0184 |
| `ladybug_view` | 0.36 | [0.342, 0.379] | 0.356 | 0.457 | 0.0 | 0 | 0.0122 |
| `ladybug` | 0.418 | [0.404, 0.431] | 0.422 | 0.479 | 0.0 | 0 | 0.0142 |
| `ladybug_bulk` | 0.392 | [0.372, 0.413] | 0.377 | 0.501 | 0.0 | 0 | 0.0132 |
| `neo4j` | 2.9 | [2.78, 3.04] | 2.92 | 3.44 | 0.0 | 0 | 0.493 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×1.52 | [×1.43, ×1.61] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×1.31 | [×1.26, ×1.37] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×1.39 | [×1.32, ×1.48] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×0.19 | [×0.18, ×0.20] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×0.86 | [×0.82, ×0.90] | 0.0001 | 0.0015 | yes | yes |
| `ladybug_view` − `ladybug_bulk` | ×0.92 | [×0.85, ×0.98] | 0.0273 | 0.0546 | no | yes |
| `ladybug_view` − `neo4j` | ×0.12 | [×0.12, ×0.13] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.07 | [×1.00, ×1.14] | 0.0659 | 0.0659 | no | yes |
| `ladybug` − `neo4j` | ×0.14 | [×0.14, ×0.15] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.14 | [×0.13, ×0.14] | 0.0001 | 0.0015 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## two_steps_100k

30 requests from synthetic graph, 100,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.00264 | [0.00232, 0.00293] | 0.00292 | 0.00336 | 0.0 | 0 | 0.0001 |
| `rdflib` | 0.795 | [0.787, 0.806] | 0.785 | 0.866 | 0.0 | 0 | 0.0265 |
| `ladybug_view` | 2.27 | [2.19, 2.35] | 2.25 | 2.59 | 0.0 | 0 | 0.0758 |
| `ladybug` | 2.29 | [2.23, 2.36] | 2.28 | 2.64 | 0.0 | 0 | 0.0761 |
| `ladybug_bulk` | 2.24 | [2.19, 2.3] | 2.22 | 2.56 | 0.0 | 0 | 0.0747 |
| `neo4j` | 3.27 | [3.16, 3.4] | 3.26 | 3.87 | 0.0 | 0 | 0.154 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×0.35 | [×0.34, ×0.36] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×0.35 | [×0.34, ×0.36] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×0.35 | [×0.35, ×0.36] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×0.24 | [×0.23, ×0.25] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×0.99 | [×0.95, ×1.03] | 0.5914 | 1.0000 | no | yes |
| `ladybug_view` − `ladybug_bulk` | ×1.01 | [×0.97, ×1.05] | 0.6734 | 1.0000 | no | yes |
| `ladybug_view` − `neo4j` | ×0.69 | [×0.66, ×0.72] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.02 | [×0.98, ×1.06] | 0.2941 | 0.8822 | no | yes |
| `ladybug` − `neo4j` | ×0.70 | [×0.67, ×0.74] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.69 | [×0.66, ×0.72] | 0.0001 | 0.0015 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## shortest_path_100k

30 requests from synthetic graph, 100,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.0157 | [0.012, 0.0203] | 0.0162 | 0.0553 | 0.0 | 0 | 0.0007 |
| `ladybug_view` | 1.81 | [1.72, 1.91] | 1.93 | 2.13 | 0.0 | 0 | 0.0601 |
| `ladybug` | 1.98 | [1.87, 2.09] | 2.07 | 2.39 | 0.0 | 0 | 0.0656 |
| `ladybug_bulk` | 1.87 | [1.78, 1.96] | 1.92 | 2.16 | 0.0 | 0 | 0.0619 |
| `neo4j` | 3.43 | [3.33, 3.55] | 3.34 | 4.04 | 0.0 | 0 | 0.14 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `ladybug_view` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `ladybug_view` − `ladybug` | ×0.91 | [×0.89, ×0.94] | 0.0001 | 0.0010 | yes | yes |
| `ladybug_view` − `ladybug_bulk` | ×0.97 | [×0.95, ×0.99] | 0.0004 | 0.0010 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.53 | [×0.50, ×0.56] | 0.0001 | 0.0010 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.06 | [×1.03, ×1.10] | 0.0008 | 0.0010 | yes | yes |
| `ladybug` − `neo4j` | ×0.58 | [×0.54, ×0.61] | 0.0001 | 0.0010 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.54 | [×0.51, ×0.57] | 0.0001 | 0.0010 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## most_linked_100k

30 requests from synthetic graph, 100,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 25 | [24.8, 25.2] | 24.9 | 25.8 | 0.0 | 0 | 0.83 |
| `rdflib` | 1,361 | [1,304, 1,420] | 1,476 | 1,490 | 0.0 | 0 | 45.4 |
| `ladybug_view` | 12.1 | [11.9, 12.2] | 12.2 | 12.7 | 0.0 | 0 | 0.399 |
| `ladybug` | 12.1 | [12.1, 12.2] | 12.1 | 12.5 | 0.0 | 0 | 0.401 |
| `ladybug_bulk` | 12 | [11.9, 12.1] | 12 | 12.6 | 0.0 | 0 | 0.397 |
| `neo4j` | 35 | [34.2, 35.8] | 34.6 | 38.5 | 0.0 | 0 | 1.21 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.02 | [×0.02, ×0.02] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×2.07 | [×2.04, ×2.11] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×2.06 | [×2.04, ×2.08] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×2.08 | [×2.05, ×2.11] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `neo4j` | ×0.72 | [×0.70, ×0.73] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×112.90 | [×107.74, ×117.88] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×112.22 | [×107.29, ×117.14] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×113.30 | [×108.36, ×118.15] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×38.94 | [×36.97, ×40.93] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×0.99 | [×0.98, ×1.01] | 0.4589 | 0.9177 | no | yes |
| `ladybug_view` − `ladybug_bulk` | ×1.00 | [×0.98, ×1.02] | 0.7206 | 0.9177 | no | yes |
| `ladybug_view` − `neo4j` | ×0.34 | [×0.33, ×0.36] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.01 | [×1.00, ×1.02] | 0.1144 | 0.3432 | no | yes |
| `ladybug` − `neo4j` | ×0.35 | [×0.34, ×0.35] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.34 | [×0.34, ×0.35] | 0.0001 | 0.0015 | yes | no |

**Decision (equivalent).** ladybug_view, ladybug, ladybug_bulk are equivalent within ±0.1; the simplest, ladybug_view, is named.

## How it was run

Rule: For each size and kind of request, the store with the shortest typical time (the geometric mean) is named if its paired difference to every other is significant after Holm correction. If every store it does not beat is equivalent to it (the whole 95% interval of the ratio between 0.79 and 1.26), the simplest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size". A wrong, refused or late answer counts as a failure and as the 30 second limit.

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `networkx` | `networkx_exporter` | none | 0.082 |
| `rdflib` | `rdflib_sparql_engine` | none | 0.0 |
| `ladybug_view` | `ladybug_cypher_engine` | none | 0.0 |
| `ladybug` | `ladybug_ingestion_adapter` | none | 0.012 |
| `ladybug_bulk` | `ladybug_ingestion_adapter` | none | 0.009 |
| `neo4j` | `neo4j_ingestion_adapter` | `Neo4j Kernel@5.26.28` | 0.0 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `f4f747f92c83` with uncommitted changes; 160.07 s in all, peak memory 2168.2 MB. `run.json` has the full record.

## Limits

- One generated graph with random links and one kind of node and link. Real graphs have many kinds and other shapes.
- One request at a time from one process. Neo4j is a server made for many users at once, and that strength is not measured.
- Neo4j runs in Docker with its default memory and is reached over the network interface; the others run inside the Python process.
- The adapters write what the pipeline writes, with evidence and constraints, so a loading time is the adapter's and not the database's best.
- Loading is repeated ten times per size on the test split, enough to show a difference only when nearly every repetition agrees, and three times on the development split, where none can be shown.
- NetworkX and rdflib keep everything in memory and lose it when the process ends, unless the graph is saved.

<!-- pager -->

---

↑ [🏁 Benchmark runs: s1_stores](../README.md)

<!-- /pager -->
