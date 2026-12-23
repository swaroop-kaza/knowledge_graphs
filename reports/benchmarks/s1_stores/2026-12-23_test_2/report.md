<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# s1_stores v2: test run of 2026-12-23

Which graph store answers which kind of request fastest on one machine, at 10,000 and 100,000 edges, when each is written and asked the way this library does it?

Metric: Typical time, ms, lower is better, with 95% intervals (10,000 resamples of one request). Margin a ratio of ×1.26; α = 0.05 after Holm, within each group.

## load_10k

10 requests from synthetic graph, 10,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 23.2 | [13, 52.9] | 13.5 | 224 | 0.0 | 0 | 0.57 |
| `rdflib` | 439 | [402, 497] | 405 | 614 | 0.0 | 0 | 4.88 |
| `ladybug_view` | 116 | [79.5, 170] | 78.7 | 286 | 0.0 | 0 | 1.43 |
| `ladybug` | 244 | [242, 247] | 242 | 252 | 0.0 | 0 | 2.95 |
| `ladybug_bulk` | 137 | [135, 140] | 136 | 145 | 0.0 | 0 | 1.66 |
| `neo4j` | 549 | [462, 687] | 460 | 1,030 | 0.0 | 0 | 7.26 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.05 | [×0.03, ×0.12] | 0.0026 | 0.0390 | yes | no |
| `networkx` − `ladybug_view` | ×0.20 | [×0.10, ×0.42] | 0.0058 | 0.0390 | yes | no |
| `networkx` − `ladybug` | ×0.10 | [×0.05, ×0.22] | 0.0050 | 0.0390 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.17 | [×0.09, ×0.38] | 0.0082 | 0.0390 | yes | no |
| `networkx` − `neo4j` | ×0.04 | [×0.02, ×0.09] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `ladybug_view` | ×3.80 | [×2.61, ×5.31] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `ladybug` | ×1.80 | [×1.64, ×2.04] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `ladybug_bulk` | ×3.19 | [×2.94, ×3.56] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `neo4j` | ×0.80 | [×0.61, ×1.01] | 0.1330 | 0.2660 | no | no |
| `ladybug_view` − `ladybug` | ×0.47 | [×0.32, ×0.70] | 0.0157 | 0.0471 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×0.84 | [×0.58, ×1.24] | 0.3506 | 0.3506 | no | no |
| `ladybug_view` − `neo4j` | ×0.21 | [×0.14, ×0.32] | 0.0026 | 0.0390 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.77 | [×1.73, ×1.82] | 0.0026 | 0.0390 | yes | no |
| `ladybug` − `neo4j` | ×0.44 | [×0.36, ×0.53] | 0.0026 | 0.0390 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.25 | [×0.20, ×0.30] | 0.0026 | 0.0390 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## load_again_10k

10 requests from synthetic graph, 10,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 18.7 | [13.5, 33.7] | 14.2 | 143 | 0.0 | 0 | 0.392 |
| `rdflib` | 388 | [314, 460] | 409 | 531 | 0.0 | 0 | 4.69 |
| `ladybug_view` | 125 | [85.4, 185] | 86.3 | 315 | 0.0 | 0 | 1.53 |
| `ladybug` | 284 | [277, 292] | 280 | 305 | 0.0 | 0 | 2.86 |
| `ladybug_bulk` | 202 | [196, 210] | 198 | 225 | 0.0 | 0 | 2.04 |
| `neo4j` | 378 | [342, 435] | 345 | 560 | 0.0 | 0 | 3.97 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.05 | [×0.03, ×0.09] | 0.0026 | 0.0390 | yes | no |
| `networkx` − `ladybug_view` | ×0.15 | [×0.08, ×0.33] | 0.0037 | 0.0390 | yes | no |
| `networkx` − `ladybug` | ×0.07 | [×0.05, ×0.12] | 0.0026 | 0.0390 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.09 | [×0.07, ×0.17] | 0.0037 | 0.0390 | yes | no |
| `networkx` − `neo4j` | ×0.05 | [×0.04, ×0.08] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `ladybug_view` | ×3.12 | [×2.19, ×4.25] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `ladybug` | ×1.37 | [×1.08, ×1.65] | 0.0213 | 0.0684 | no | no |
| `rdflib` − `ladybug_bulk` | ×1.92 | [×1.57, ×2.28] | 0.0044 | 0.0390 | yes | no |
| `rdflib` − `neo4j` | ×1.03 | [×0.82, ×1.26] | 0.8321 | 0.8321 | no | yes |
| `ladybug_view` − `ladybug` | ×0.44 | [×0.30, ×0.65] | 0.0171 | 0.0684 | no | no |
| `ladybug_view` − `ladybug_bulk` | ×0.62 | [×0.43, ×0.91] | 0.0441 | 0.0882 | no | no |
| `ladybug_view` − `neo4j` | ×0.33 | [×0.22, ×0.52] | 0.0026 | 0.0390 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.40 | [×1.35, ×1.47] | 0.0026 | 0.0390 | yes | no |
| `ladybug` − `neo4j` | ×0.75 | [×0.65, ×0.84] | 0.0026 | 0.0390 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.53 | [×0.46, ×0.60] | 0.0026 | 0.0390 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## look_up_10k

100 requests from synthetic graph, 10,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.001 | [0.001, 0.001] | 0.000292 | 0.000458 | 0.0 | 0 | 0.0001 |
| `rdflib` | 0.548 | [0.54, 0.558] | 0.547 | 0.725 | 0.0 | 0 | 0.0571 |
| `ladybug_view` | 0.325 | [0.316, 0.334] | 0.331 | 0.407 | 0.0 | 0 | 0.0357 |
| `ladybug` | 0.369 | [0.358, 0.38] | 0.367 | 0.472 | 0.0 | 0 | 0.0389 |
| `ladybug_bulk` | 0.385 | [0.378, 0.392] | 0.382 | 0.456 | 0.0 | 0 | 0.0404 |
| `neo4j` | 3.3 | [3.19, 3.42] | 3.2 | 4.87 | 0.0 | 0 | 0.395 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×1.68 | [×1.63, ×1.74] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×1.49 | [×1.44, ×1.54] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×1.42 | [×1.39, ×1.46] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×0.17 | [×0.16, ×0.17] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×0.88 | [×0.84, ×0.92] | 0.0001 | 0.0015 | yes | yes |
| `ladybug_view` − `ladybug_bulk` | ×0.85 | [×0.82, ×0.87] | 0.0001 | 0.0015 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.10 | [×0.09, ×0.10] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×0.96 | [×0.93, ×0.99] | 0.0198 | 0.0198 | yes | yes |
| `ladybug` − `neo4j` | ×0.11 | [×0.11, ×0.12] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.12 | [×0.11, ×0.12] | 0.0001 | 0.0015 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## two_steps_10k

100 requests from synthetic graph, 10,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.00139 | [0.00136, 0.00141] | 0.00138 | 0.00154 | 0.0 | 0 | 0.0002 |
| `rdflib` | 0.788 | [0.785, 0.791] | 0.785 | 0.799 | 0.0 | 0 | 0.0816 |
| `ladybug_view` | 1.59 | [1.57, 1.61] | 1.59 | 1.8 | 0.0 | 0 | 0.166 |
| `ladybug` | 1.6 | [1.56, 1.63] | 1.57 | 1.91 | 0.0 | 0 | 0.167 |
| `ladybug_bulk` | 1.67 | [1.65, 1.7] | 1.66 | 1.88 | 0.0 | 0 | 0.174 |
| `neo4j` | 4.67 | [4.54, 4.81] | 4.72 | 5.81 | 0.0 | 0 | 0.579 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×0.49 | [×0.49, ×0.50] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×0.49 | [×0.48, ×0.50] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×0.47 | [×0.46, ×0.48] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×0.17 | [×0.16, ×0.17] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×1.00 | [×0.98, ×1.02] | 0.8294 | 0.8294 | no | yes |
| `ladybug_view` − `ladybug_bulk` | ×0.95 | [×0.93, ×0.97] | 0.0001 | 0.0015 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.34 | [×0.33, ×0.35] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×0.95 | [×0.93, ×0.98] | 0.0002 | 0.0015 | yes | yes |
| `ladybug` − `neo4j` | ×0.34 | [×0.33, ×0.35] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.36 | [×0.35, ×0.37] | 0.0001 | 0.0015 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## shortest_path_10k

100 requests from synthetic graph, 10,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.00884 | [0.00812, 0.00963] | 0.00881 | 0.0163 | 0.0 | 0 | 0.0013 |
| `ladybug_view` | 1.4 | [1.37, 1.44] | 1.43 | 1.65 | 0.0 | 0 | 0.148 |
| `ladybug` | 1.45 | [1.41, 1.48] | 1.47 | 1.7 | 0.0 | 0 | 0.15 |
| `ladybug_bulk` | 1.44 | [1.42, 1.47] | 1.46 | 1.61 | 0.0 | 0 | 0.15 |
| `neo4j` | 4.28 | [4.14, 4.43] | 4.31 | 5.57 | 0.0 | 0 | 0.512 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `ladybug_view` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `ladybug_view` − `ladybug` | ×0.97 | [×0.95, ×0.99] | 0.0063 | 0.0189 | yes | yes |
| `ladybug_view` − `ladybug_bulk` | ×0.97 | [×0.96, ×0.99] | 0.0089 | 0.0189 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.33 | [×0.32, ×0.34] | 0.0001 | 0.0010 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.00 | [×0.98, ×1.02] | 0.7502 | 0.7502 | no | yes |
| `ladybug` − `neo4j` | ×0.34 | [×0.33, ×0.35] | 0.0001 | 0.0010 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.34 | [×0.32, ×0.35] | 0.0001 | 0.0010 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## most_linked_10k

100 requests from synthetic graph, 10,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 1.47 | [1.47, 1.48] | 1.47 | 1.49 | 0.0 | 0 | 0.152 |
| `rdflib` | 136 | [127, 147] | 116 | 349 | 0.0 | 0 | 15.2 |
| `ladybug_view` | 2.01 | [1.98, 2.03] | 1.98 | 2.21 | 0.0 | 0 | 0.211 |
| `ladybug` | 2 | [1.97, 2.04] | 2.01 | 2.31 | 0.0 | 0 | 0.208 |
| `ladybug_bulk` | 2.03 | [2.02, 2.04] | 2.03 | 2.13 | 0.0 | 0 | 0.211 |
| `neo4j` | 7.82 | [7.64, 8.01] | 7.79 | 9.41 | 0.0 | 0 | 0.885 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×0.73 | [×0.73, ×0.74] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×0.74 | [×0.72, ×0.75] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.73 | [×0.72, ×0.73] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `neo4j` | ×0.19 | [×0.18, ×0.19] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×67.75 | [×63.02, ×73.44] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×67.80 | [×63.07, ×73.43] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×66.94 | [×62.29, ×72.51] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×17.37 | [×16.15, ×18.82] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×1.00 | [×0.98, ×1.02] | 0.9528 | 0.9528 | no | yes |
| `ladybug_view` − `ladybug_bulk` | ×0.99 | [×0.98, ×1.00] | 0.0657 | 0.1971 | no | yes |
| `ladybug_view` − `neo4j` | ×0.26 | [×0.25, ×0.26] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×0.99 | [×0.97, ×1.01] | 0.1540 | 0.3080 | no | yes |
| `ladybug` − `neo4j` | ×0.26 | [×0.25, ×0.26] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.26 | [×0.25, ×0.27] | 0.0001 | 0.0015 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## load_100k

10 requests from synthetic graph, 100,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 445 | [407, 504] | 411 | 624 | 0.0 | 0 | 4.78 |
| `rdflib` | 3,987 | [3,875, 4,096] | 4,034 | 4,202 | 0.0 | 0 | 44 |
| `ladybug_view` | 1,297 | [1,226, 1,371] | 1,292 | 1,454 | 0.0 | 0 | 13.1 |
| `ladybug` | 2,657 | [2,646, 2,668] | 2,659 | 2,682 | 0.0 | 0 | 27.5 |
| `ladybug_bulk` | 745 | [739, 753] | 741 | 765 | 0.0 | 0 | 7.78 |
| `neo4j` | 4,574 | [4,504, 4,654] | 4,530 | 4,789 | 0.0 | 0 | 56.4 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.11 | [×0.10, ×0.12] | 0.0026 | 0.0390 | yes | no |
| `networkx` − `ladybug_view` | ×0.34 | [×0.31, ×0.39] | 0.0026 | 0.0390 | yes | no |
| `networkx` − `ladybug` | ×0.17 | [×0.15, ×0.19] | 0.0026 | 0.0390 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.60 | [×0.54, ×0.68] | 0.0026 | 0.0390 | yes | no |
| `networkx` − `neo4j` | ×0.10 | [×0.09, ×0.11] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `ladybug_view` | ×3.07 | [×2.91, ×3.26] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `ladybug` | ×1.50 | [×1.46, ×1.54] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `ladybug_bulk` | ×5.35 | [×5.21, ×5.50] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `neo4j` | ×0.87 | [×0.84, ×0.90] | 0.0026 | 0.0390 | yes | yes |
| `ladybug_view` − `ladybug` | ×0.49 | [×0.46, ×0.52] | 0.0026 | 0.0390 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×1.74 | [×1.65, ×1.84] | 0.0026 | 0.0390 | yes | no |
| `ladybug_view` − `neo4j` | ×0.28 | [×0.27, ×0.30] | 0.0026 | 0.0390 | yes | no |
| `ladybug` − `ladybug_bulk` | ×3.57 | [×3.53, ×3.60] | 0.0026 | 0.0390 | yes | no |
| `ladybug` − `neo4j` | ×0.58 | [×0.57, ×0.59] | 0.0026 | 0.0390 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.16 | [×0.16, ×0.16] | 0.0026 | 0.0390 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## load_again_100k

10 requests from synthetic graph, 100,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 358 | [245, 504] | 416 | 683 | 0.0 | 0 | 4.41 |
| `rdflib` | 3,354 | [3,212, 3,512] | 3,326 | 3,757 | 0.0 | 0 | 37.7 |
| `ladybug_view` | 1,272 | [1,199, 1,349] | 1,258 | 1,443 | 0.0 | 0 | 12.8 |
| `ladybug` | 3,190 | [3,154, 3,222] | 3,196 | 3,253 | 0.0 | 0 | 31.9 |
| `ladybug_bulk` | 1,960 | [1,953, 1,967] | 1,961 | 1,974 | 0.0 | 0 | 19.6 |
| `neo4j` | 3,752 | [3,698, 3,809] | 3,722 | 3,894 | 0.0 | 0 | 37.8 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.11 | [×0.07, ×0.15] | 0.0026 | 0.0390 | yes | no |
| `networkx` − `ladybug_view` | ×0.28 | [×0.19, ×0.41] | 0.0026 | 0.0390 | yes | no |
| `networkx` − `ladybug` | ×0.11 | [×0.08, ×0.16] | 0.0026 | 0.0390 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.18 | [×0.12, ×0.26] | 0.0026 | 0.0390 | yes | no |
| `networkx` − `neo4j` | ×0.10 | [×0.07, ×0.13] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `ladybug_view` | ×2.64 | [×2.47, ×2.83] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `ladybug` | ×1.05 | [×1.00, ×1.11] | 0.0822 | 0.0822 | no | yes |
| `rdflib` − `ladybug_bulk` | ×1.71 | [×1.64, ×1.79] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `neo4j` | ×0.89 | [×0.85, ×0.93] | 0.0026 | 0.0390 | yes | yes |
| `ladybug_view` − `ladybug` | ×0.40 | [×0.38, ×0.42] | 0.0026 | 0.0390 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×0.65 | [×0.61, ×0.69] | 0.0026 | 0.0390 | yes | no |
| `ladybug_view` − `neo4j` | ×0.34 | [×0.32, ×0.36] | 0.0026 | 0.0390 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.63 | [×1.61, ×1.64] | 0.0026 | 0.0390 | yes | no |
| `ladybug` − `neo4j` | ×0.85 | [×0.83, ×0.87] | 0.0026 | 0.0390 | yes | yes |
| `ladybug_bulk` − `neo4j` | ×0.52 | [×0.51, ×0.53] | 0.0026 | 0.0390 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## look_up_100k

100 requests from synthetic graph, 100,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.00135 | [0.00126, 0.00145] | 0.00117 | 0.00314 | 0.0 | 0 | 0.0002 |
| `rdflib` | 0.583 | [0.572, 0.597] | 0.571 | 0.755 | 0.0 | 0 | 0.061 |
| `ladybug_view` | 0.317 | [0.309, 0.325] | 0.316 | 0.385 | 0.0 | 0 | 0.0335 |
| `ladybug` | 0.403 | [0.391, 0.415] | 0.412 | 0.523 | 0.0 | 0 | 0.0423 |
| `ladybug_bulk` | 0.364 | [0.354, 0.374] | 0.357 | 0.453 | 0.0 | 0 | 0.0383 |
| `neo4j` | 1.86 | [1.83, 1.89] | 1.85 | 2.18 | 0.0 | 0 | 0.205 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×1.84 | [×1.78, ×1.90] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×1.45 | [×1.39, ×1.51] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×1.60 | [×1.55, ×1.66] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×0.31 | [×0.30, ×0.32] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×0.79 | [×0.76, ×0.82] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×0.87 | [×0.84, ×0.90] | 0.0001 | 0.0015 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.17 | [×0.16, ×0.18] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.11 | [×1.07, ×1.15] | 0.0001 | 0.0015 | yes | yes |
| `ladybug` − `neo4j` | ×0.22 | [×0.21, ×0.22] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.20 | [×0.19, ×0.20] | 0.0001 | 0.0015 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## two_steps_100k

100 requests from synthetic graph, 100,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.00255 | [0.00246, 0.00263] | 0.00258 | 0.00309 | 0.0 | 0 | 0.0003 |
| `rdflib` | 0.822 | [0.817, 0.828] | 0.814 | 0.862 | 0.0 | 0 | 0.0851 |
| `ladybug_view` | 2.2 | [2.17, 2.24] | 2.21 | 2.56 | 0.0 | 0 | 0.229 |
| `ladybug` | 2.44 | [2.4, 2.48] | 2.39 | 2.77 | 0.0 | 0 | 0.254 |
| `ladybug_bulk` | 2.24 | [2.2, 2.28] | 2.24 | 2.62 | 0.0 | 0 | 0.232 |
| `neo4j` | 2.07 | [2.01, 2.13] | 2.01 | 2.81 | 0.0 | 0 | 0.239 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×0.37 | [×0.37, ×0.38] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×0.34 | [×0.33, ×0.34] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×0.37 | [×0.36, ×0.37] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×0.40 | [×0.39, ×0.41] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×0.90 | [×0.88, ×0.92] | 0.0001 | 0.0015 | yes | yes |
| `ladybug_view` − `ladybug_bulk` | ×0.98 | [×0.96, ×1.01] | 0.1758 | 0.1758 | no | yes |
| `ladybug_view` − `neo4j` | ×1.07 | [×1.03, ×1.10] | 0.0007 | 0.0015 | yes | yes |
| `ladybug` − `ladybug_bulk` | ×1.09 | [×1.06, ×1.12] | 0.0001 | 0.0015 | yes | yes |
| `ladybug` − `neo4j` | ×1.18 | [×1.14, ×1.22] | 0.0001 | 0.0015 | yes | yes |
| `ladybug_bulk` − `neo4j` | ×1.08 | [×1.05, ×1.12] | 0.0001 | 0.0015 | yes | yes |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## shortest_path_100k

100 requests from synthetic graph, 100,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.0157 | [0.0138, 0.0178] | 0.0165 | 0.0369 | 0.0 | 0 | 0.0021 |
| `ladybug_view` | 1.79 | [1.74, 1.84] | 1.82 | 2.17 | 0.0 | 0 | 0.186 |
| `ladybug` | 1.95 | [1.88, 2.02] | 2.05 | 2.46 | 0.0 | 0 | 0.204 |
| `ladybug_bulk` | 1.85 | [1.79, 1.9] | 1.87 | 2.36 | 0.0 | 0 | 0.193 |
| `neo4j` | 3.38 | [3.07, 3.76] | 3.11 | 8.48 | 0.0 | 0 | 0.423 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `ladybug_view` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `ladybug_view` − `ladybug` | ×0.92 | [×0.90, ×0.94] | 0.0001 | 0.0010 | yes | yes |
| `ladybug_view` − `ladybug_bulk` | ×0.97 | [×0.95, ×0.99] | 0.0006 | 0.0010 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.53 | [×0.47, ×0.59] | 0.0001 | 0.0010 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.06 | [×1.04, ×1.08] | 0.0001 | 0.0010 | yes | yes |
| `ladybug` − `neo4j` | ×0.58 | [×0.51, ×0.65] | 0.0001 | 0.0010 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.55 | [×0.49, ×0.61] | 0.0001 | 0.0010 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## most_linked_100k

100 requests from synthetic graph, 100,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 26.8 | [26.5, 27.1] | 26.7 | 29.1 | 0.0 | 0 | 2.76 |
| `rdflib` | 1,388 | [1,353, 1,424] | 1,469 | 1,578 | 0.0 | 0 | 144 |
| `ladybug_view` | 12.7 | [12.6, 12.7] | 12.7 | 13.2 | 0.0 | 0 | 1.31 |
| `ladybug` | 12.7 | [12.6, 12.8] | 12.7 | 13.2 | 0.0 | 0 | 1.31 |
| `ladybug_bulk` | 12.5 | [12.4, 12.6] | 12.5 | 13.2 | 0.0 | 0 | 1.29 |
| `neo4j` | 37.6 | [36.6, 38.8] | 37.2 | 46.8 | 0.0 | 0 | 3.95 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.02 | [×0.02, ×0.02] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×2.11 | [×2.09, ×2.14] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×2.11 | [×2.08, ×2.13] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×2.15 | [×2.12, ×2.18] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `neo4j` | ×0.71 | [×0.69, ×0.73] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×109.56 | [×106.71, ×112.48] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×109.21 | [×106.37, ×112.11] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×111.14 | [×108.31, ×113.96] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×36.90 | [×35.48, ×38.30] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×1.00 | [×0.99, ×1.00] | 0.3909 | 0.3909 | no | yes |
| `ladybug_view` − `ladybug_bulk` | ×1.01 | [×1.00, ×1.02] | 0.0095 | 0.0190 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.34 | [×0.33, ×0.35] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.02 | [×1.01, ×1.03] | 0.0010 | 0.0030 | yes | yes |
| `ladybug` − `neo4j` | ×0.34 | [×0.33, ×0.35] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.33 | [×0.32, ×0.34] | 0.0001 | 0.0015 | yes | no |

**Decision (best).** ladybug_bulk is ahead of every other technique after Holm correction.

## How it was run

Rule: For each size and kind of request, the store with the shortest typical time (the geometric mean) is named if its paired difference to every other is significant after Holm correction. If every store it does not beat is equivalent to it (the whole 95% interval of the ratio between 0.79 and 1.26), the simplest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size". A wrong, refused or late answer counts as a failure and as the 30 second limit.

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `networkx` | `networkx_exporter` | none | 0.044 |
| `rdflib` | `rdflib_sparql_engine` | none | 0.0 |
| `ladybug_view` | `ladybug_cypher_engine` | none | 0.0 |
| `ladybug` | `ladybug_ingestion_adapter` | none | 0.01 |
| `ladybug_bulk` | `ladybug_ingestion_adapter` | none | 0.008 |
| `neo4j` | `neo4j_ingestion_adapter` | `Neo4j Kernel@5.26.28` | 0.0 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `23bd13063785`; 512.668 s in all, peak memory 3527.5 MB. `run.json` has the full record.

## Limits

- One generated graph with random links and one kind of node and link. Real graphs have many kinds and other shapes.
- One request at a time from one process. Neo4j is a server made for many users at once, and that strength is not measured.
- Neo4j runs in Docker with its default memory and is reached over the network interface; the others run inside the Python process.
- The adapters write what the pipeline writes, with evidence and constraints, so a loading time is the adapter's and not the database's best.
- Loading is repeated ten times per size on the test split, enough to show a difference only when nearly every repetition agrees, and three times on the development split, where none can be shown.
- The questions are asked after the graph has been loaded a second time. Ladybug lays out a merged graph differently from a freshly copied one, which made one question faster and another slower in its bulk-loaded store.
- NetworkX and rdflib keep everything in memory and lose it when the process ends, unless the graph is saved.

<!-- pager -->

---

↑ [🏁 Benchmark runs: s1_stores](../README.md)

<!-- /pager -->
