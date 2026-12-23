<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# s1_stores v1: test run of 2026-12-23

Which graph store answers which kind of request fastest on one machine, at 10,000 and 100,000 edges, when each is written and asked the way this library does it?

Metric: Typical time, ms, lower is better, with 95% intervals (10,000 resamples of one request). Margin a ratio of ×1.26; α = 0.05 after Holm, within each group.

## load_10k

10 requests from synthetic graph, 10,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 23.6 | [13.2, 53.6] | 13.6 | 224 | 0.0 | 0 | 0.57 |
| `rdflib` | 447 | [409, 505] | 416 | 625 | 0.0 | 0 | 4.97 |
| `ladybug_view` | 117 | [81.3, 172] | 79.4 | 290 | 0.0 | 0 | 1.45 |
| `ladybug` | 23,976 | [22,569, 25,326] | 24,591 | 26,631 | 0.0 | 0 | 245 |
| `ladybug_bulk` | 142 | [138, 146] | 139 | 154 | 0.0 | 0 | 1.7 |
| `neo4j` | 577 | [487, 717] | 510 | 1,053 | 0.0 | 0 | 7.68 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.05 | [×0.03, ×0.12] | 0.0026 | 0.0390 | yes | no |
| `networkx` − `ladybug_view` | ×0.20 | [×0.10, ×0.42] | 0.0058 | 0.0390 | yes | no |
| `networkx` − `ladybug` | ×0.00 | [×0.00, ×0.00] | 0.0026 | 0.0390 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.17 | [×0.09, ×0.37] | 0.0082 | 0.0390 | yes | no |
| `networkx` − `neo4j` | ×0.04 | [×0.02, ×0.09] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `ladybug_view` | ×3.82 | [×2.62, ×5.36] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `ladybug` | ×0.02 | [×0.02, ×0.02] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `ladybug_bulk` | ×3.16 | [×2.86, ×3.59] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `neo4j` | ×0.78 | [×0.59, ×0.98] | 0.0922 | 0.1844 | no | no |
| `ladybug_view` − `ladybug` | ×0.00 | [×0.00, ×0.01] | 0.0026 | 0.0390 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×0.83 | [×0.57, ×1.23] | 0.3358 | 0.3358 | no | no |
| `ladybug_view` − `neo4j` | ×0.20 | [×0.14, ×0.30] | 0.0026 | 0.0390 | yes | no |
| `ladybug` − `ladybug_bulk` | ×169.43 | [×156.00, ×181.75] | 0.0026 | 0.0390 | yes | no |
| `ladybug` − `neo4j` | ×41.56 | [×32.03, ×50.68] | 0.0026 | 0.0390 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.25 | [×0.20, ×0.29] | 0.0026 | 0.0390 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## load_again_10k

10 requests from synthetic graph, 10,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 17.7 | [13, 32.1] | 13 | 141 | 0.0 | 0 | 0.382 |
| `rdflib` | 425 | [343, 499] | 452 | 576 | 0.0 | 0 | 5.12 |
| `ladybug_view` | 115 | [77.7, 171] | 77.5 | 291 | 0.0 | 0 | 1.42 |
| `ladybug` | 20,660 | [19,832, 21,454] | 21,083 | 22,233 | 0.0 | 0 | 207 |
| `ladybug_bulk` | 30,000 | [30,000, 30,000] | 30,000 | 30,000 | 100.0 | 10 | 0.523 |
| `neo4j` | 467 | [418, 533] | 457 | 644 | 0.0 | 0 | 4.95 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.04 | [×0.03, ×0.08] | 0.0026 | 0.0390 | yes | no |
| `networkx` − `ladybug_view` | ×0.15 | [×0.08, ×0.35] | 0.0046 | 0.0390 | yes | no |
| `networkx` − `ladybug` | ×0.00 | [×0.00, ×0.00] | 0.0026 | 0.0390 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.0026 | 0.0390 | yes | no |
| `networkx` − `neo4j` | ×0.04 | [×0.03, ×0.07] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `ladybug_view` | ×3.69 | [×2.58, ×5.11] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `ladybug` | ×0.02 | [×0.02, ×0.02] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `ladybug_bulk` | ×0.01 | [×0.01, ×0.02] | 0.0026 | 0.0390 | yes | no |
| `rdflib` − `neo4j` | ×0.91 | [×0.70, ×1.14] | 0.5707 | 0.5707 | no | no |
| `ladybug_view` − `ladybug` | ×0.01 | [×0.00, ×0.01] | 0.0026 | 0.0390 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.01] | 0.0026 | 0.0390 | yes | no |
| `ladybug_view` − `neo4j` | ×0.25 | [×0.16, ×0.40] | 0.0026 | 0.0390 | yes | no |
| `ladybug` − `ladybug_bulk` | ×0.69 | [×0.66, ×0.72] | 0.0026 | 0.0390 | yes | no |
| `ladybug` − `neo4j` | ×44.23 | [×38.53, ×50.28] | 0.0026 | 0.0390 | yes | no |
| `ladybug_bulk` − `neo4j` | ×64.22 | [×56.27, ×71.71] | 0.0026 | 0.0390 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## look_up_10k

100 requests from synthetic graph, 10,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.001 | [0.001, 0.001] | 0.000292 | 0.000417 | 0.0 | 0 | 0.0001 |
| `rdflib` | 0.582 | [0.57, 0.596] | 0.574 | 0.785 | 0.0 | 0 | 0.061 |
| `ladybug_view` | 0.31 | [0.303, 0.317] | 0.307 | 0.374 | 0.0 | 0 | 0.0336 |
| `ladybug` | 0.381 | [0.37, 0.393] | 0.369 | 0.482 | 0.0 | 0 | 0.0404 |
| `ladybug_bulk` | 0.378 | [0.372, 0.385] | 0.373 | 0.444 | 0.0 | 0 | 0.0398 |
| `neo4j` | 5.2 | [4.6, 5.92] | 3.99 | 17.9 | 0.0 | 0 | 0.759 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×1.88 | [×1.82, ×1.94] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×1.53 | [×1.47, ×1.58] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×1.54 | [×1.50, ×1.59] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×0.11 | [×0.10, ×0.13] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×0.81 | [×0.79, ×0.84] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×0.82 | [×0.80, ×0.84] | 0.0001 | 0.0015 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.06 | [×0.05, ×0.07] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.01 | [×0.98, ×1.04] | 0.6261 | 0.6261 | no | yes |
| `ladybug` − `neo4j` | ×0.07 | [×0.06, ×0.08] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.07 | [×0.06, ×0.08] | 0.0001 | 0.0015 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## two_steps_10k

100 requests from synthetic graph, 10,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.0014 | [0.00138, 0.00142] | 0.00142 | 0.00158 | 0.0 | 0 | 0.0002 |
| `rdflib` | 0.878 | [0.865, 0.891] | 0.869 | 1.04 | 0.0 | 0 | 0.0913 |
| `ladybug_view` | 1.55 | [1.53, 1.57] | 1.54 | 1.76 | 0.0 | 0 | 0.162 |
| `ladybug` | 1.89 | [1.8, 1.99] | 1.66 | 2.89 | 0.0 | 0 | 0.204 |
| `ladybug_bulk` | 1.7 | [1.66, 1.74] | 1.65 | 2.23 | 0.0 | 0 | 0.178 |
| `neo4j` | 5.18 | [4.78, 5.69] | 4.59 | 17.1 | 0.0 | 0 | 0.703 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×0.57 | [×0.55, ×0.58] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×0.46 | [×0.44, ×0.49] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×0.52 | [×0.50, ×0.53] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×0.17 | [×0.15, ×0.18] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×0.82 | [×0.78, ×0.86] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×0.91 | [×0.89, ×0.94] | 0.0001 | 0.0015 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.30 | [×0.27, ×0.32] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.11 | [×1.05, ×1.18] | 0.0003 | 0.0015 | yes | yes |
| `ladybug` − `neo4j` | ×0.37 | [×0.33, ×0.40] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.33 | [×0.30, ×0.35] | 0.0001 | 0.0015 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## shortest_path_10k

100 requests from synthetic graph, 10,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.0089 | [0.00817, 0.00971] | 0.00894 | 0.0161 | 0.0 | 0 | 0.0013 |
| `ladybug_view` | 1.33 | [1.31, 1.36] | 1.36 | 1.52 | 0.0 | 0 | 0.14 |
| `ladybug` | 1.48 | [1.45, 1.52] | 1.49 | 1.76 | 0.0 | 0 | 0.155 |
| `ladybug_bulk` | 1.45 | [1.42, 1.47] | 1.45 | 1.66 | 0.0 | 0 | 0.15 |
| `neo4j` | 4.82 | [4.55, 5.11] | 4.53 | 8.71 | 0.0 | 0 | 0.657 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `ladybug_view` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `ladybug_view` − `ladybug` | ×0.90 | [×0.88, ×0.92] | 0.0001 | 0.0010 | yes | yes |
| `ladybug_view` − `ladybug_bulk` | ×0.92 | [×0.91, ×0.94] | 0.0001 | 0.0010 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.28 | [×0.26, ×0.29] | 0.0001 | 0.0010 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.02 | [×1.01, ×1.04] | 0.0124 | 0.0124 | yes | yes |
| `ladybug` − `neo4j` | ×0.31 | [×0.29, ×0.33] | 0.0001 | 0.0010 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.30 | [×0.28, ×0.32] | 0.0001 | 0.0010 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## most_linked_10k

100 requests from synthetic graph, 10,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 1.49 | [1.49, 1.5] | 1.49 | 1.52 | 0.0 | 0 | 0.154 |
| `rdflib` | 140 | [131, 151] | 120 | 359 | 0.0 | 0 | 15.7 |
| `ladybug_view` | 1.88 | [1.86, 1.9] | 1.87 | 2.09 | 0.0 | 0 | 0.198 |
| `ladybug` | 2.2 | [2.15, 2.25] | 2.11 | 2.81 | 0.0 | 0 | 0.231 |
| `ladybug_bulk` | 1.41 | [1.39, 1.43] | 1.4 | 1.52 | 0.0 | 0 | 0.147 |
| `neo4j` | 5.87 | [5.73, 6.04] | 5.7 | 7.94 | 0.0 | 0 | 0.688 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×0.79 | [×0.78, ×0.80] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×0.68 | [×0.66, ×0.69] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×1.06 | [×1.05, ×1.07] | 0.0001 | 0.0015 | yes | yes |
| `networkx` − `neo4j` | ×0.25 | [×0.25, ×0.26] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×74.40 | [×69.35, ×80.55] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×63.55 | [×59.03, ×68.83] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×99.41 | [×92.49, ×107.64] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×23.83 | [×22.04, ×25.91] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×0.85 | [×0.83, ×0.87] | 0.0001 | 0.0015 | yes | yes |
| `ladybug_view` − `ladybug_bulk` | ×1.34 | [×1.31, ×1.36] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `neo4j` | ×0.32 | [×0.31, ×0.33] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.56 | [×1.52, ×1.61] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `neo4j` | ×0.37 | [×0.36, ×0.39] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.24 | [×0.23, ×0.25] | 0.0001 | 0.0015 | yes | no |

**Decision (best).** ladybug_bulk is ahead of every other technique after Holm correction.

## load_100k

10 requests from synthetic graph, 100,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 452 | [413, 511] | 416 | 634 | 0.0 | 0 | 4.85 |
| `rdflib` | 3,952 | [3,833, 4,084] | 3,915 | 4,301 | 0.0 | 0 | 43.6 |
| `ladybug_view` | 1,273 | [1,198, 1,351] | 1,273 | 1,437 | 0.0 | 0 | 12.8 |
| `ladybug_bulk` | 781 | [766, 797] | 769 | 820 | 0.0 | 0 | 8.13 |
| `neo4j` | 4,506 | [4,418, 4,611] | 4,416 | 4,776 | 0.0 | 0 | 55.1 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.11 | [×0.10, ×0.13] | 0.0026 | 0.0260 | yes | no |
| `networkx` − `ladybug_view` | ×0.35 | [×0.32, ×0.41] | 0.0026 | 0.0260 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.58 | [×0.53, ×0.65] | 0.0026 | 0.0260 | yes | no |
| `networkx` − `neo4j` | ×0.10 | [×0.09, ×0.11] | 0.0026 | 0.0260 | yes | no |
| `rdflib` − `ladybug_view` | ×3.10 | [×2.91, ×3.33] | 0.0026 | 0.0260 | yes | no |
| `rdflib` − `ladybug_bulk` | ×5.06 | [×4.89, ×5.23] | 0.0026 | 0.0260 | yes | no |
| `rdflib` − `neo4j` | ×0.88 | [×0.84, ×0.92] | 0.0026 | 0.0260 | yes | yes |
| `ladybug_view` − `ladybug_bulk` | ×1.63 | [×1.51, ×1.75] | 0.0026 | 0.0260 | yes | no |
| `ladybug_view` − `neo4j` | ×0.28 | [×0.27, ×0.30] | 0.0026 | 0.0260 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.17 | [×0.17, ×0.18] | 0.0026 | 0.0260 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## load_again_100k

10 requests from synthetic graph, 100,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 437 | [426, 446] | 445 | 449 | 0.0 | 0 | 4.63 |
| `rdflib` | 3,238 | [3,116, 3,347] | 3,282 | 3,473 | 0.0 | 0 | 36.5 |
| `ladybug_view` | 1,252 | [1,178, 1,331] | 1,243 | 1,423 | 0.0 | 0 | 12.6 |
| `ladybug_bulk` | 30,000 | [30,000, 30,000] | 30,000 | 30,000 | 100.0 | 10 | 4.27 |
| `neo4j` | 3,744 | [3,693, 3,801] | 3,723 | 3,893 | 0.0 | 0 | 37.7 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.14 | [×0.13, ×0.14] | 0.0026 | 0.0260 | yes | no |
| `networkx` − `ladybug_view` | ×0.35 | [×0.33, ×0.37] | 0.0026 | 0.0260 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.01 | [×0.01, ×0.01] | 0.0026 | 0.0260 | yes | no |
| `networkx` − `neo4j` | ×0.12 | [×0.11, ×0.12] | 0.0026 | 0.0260 | yes | no |
| `rdflib` − `ladybug_view` | ×2.59 | [×2.43, ×2.76] | 0.0026 | 0.0260 | yes | no |
| `rdflib` − `ladybug_bulk` | ×0.11 | [×0.10, ×0.11] | 0.0026 | 0.0260 | yes | no |
| `rdflib` − `neo4j` | ×0.87 | [×0.83, ×0.90] | 0.0026 | 0.0260 | yes | yes |
| `ladybug_view` − `ladybug_bulk` | ×0.04 | [×0.04, ×0.04] | 0.0026 | 0.0260 | yes | no |
| `ladybug_view` − `neo4j` | ×0.33 | [×0.32, ×0.35] | 0.0026 | 0.0260 | yes | no |
| `ladybug_bulk` − `neo4j` | ×8.01 | [×7.89, ×8.12] | 0.0026 | 0.0260 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## look_up_100k

100 requests from synthetic graph, 100,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.00102 | [0.001, 0.00103] | 0.000792 | 0.00109 | 0.0 | 0 | 0.0002 |
| `rdflib` | 0.58 | [0.57, 0.591] | 0.572 | 0.765 | 0.0 | 0 | 0.0605 |
| `ladybug_view` | 0.318 | [0.311, 0.325] | 0.315 | 0.38 | 0.0 | 0 | 0.0335 |
| `ladybug_bulk` | 0.379 | [0.373, 0.385] | 0.377 | 0.429 | 0.0 | 0 | 0.0398 |
| `neo4j` | 1.68 | [1.65, 1.72] | 1.65 | 1.92 | 0.0 | 0 | 0.186 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_view` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `ladybug_view` | ×1.82 | [×1.78, ×1.87] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `ladybug_bulk` | ×1.53 | [×1.49, ×1.57] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `neo4j` | ×0.34 | [×0.33, ×0.35] | 0.0001 | 0.0010 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×0.84 | [×0.82, ×0.86] | 0.0001 | 0.0010 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.19 | [×0.18, ×0.19] | 0.0001 | 0.0010 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.23 | [×0.22, ×0.23] | 0.0001 | 0.0010 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## two_steps_100k

100 requests from synthetic graph, 100,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.00278 | [0.00267, 0.00288] | 0.00287 | 0.00337 | 0.0 | 0 | 0.0004 |
| `rdflib` | 0.839 | [0.834, 0.846] | 0.836 | 0.863 | 0.0 | 0 | 0.0868 |
| `ladybug_view` | 2.1 | [2.06, 2.13] | 2.09 | 2.4 | 0.0 | 0 | 0.217 |
| `ladybug_bulk` | 5.84 | [5.78, 5.91] | 5.79 | 6.68 | 0.0 | 0 | 0.604 |
| `neo4j` | 2.14 | [2.08, 2.2] | 2.11 | 2.75 | 0.0 | 0 | 0.243 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_view` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `ladybug_view` | ×0.40 | [×0.39, ×0.41] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `ladybug_bulk` | ×0.14 | [×0.14, ×0.15] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `neo4j` | ×0.39 | [×0.38, ×0.40] | 0.0001 | 0.0010 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×0.36 | [×0.35, ×0.37] | 0.0001 | 0.0010 | yes | no |
| `ladybug_view` − `neo4j` | ×0.98 | [×0.95, ×1.01] | 0.2618 | 0.2618 | no | yes |
| `ladybug_bulk` − `neo4j` | ×2.73 | [×2.65, ×2.81] | 0.0001 | 0.0010 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## shortest_path_100k

100 requests from synthetic graph, 100,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.0171 | [0.015, 0.0195] | 0.0172 | 0.0431 | 0.0 | 0 | 0.0023 |
| `ladybug_view` | 1.8 | [1.74, 1.86] | 1.8 | 2.27 | 0.0 | 0 | 0.189 |
| `ladybug_bulk` | 1.89 | [1.83, 1.95] | 1.97 | 2.29 | 0.0 | 0 | 0.197 |
| `neo4j` | 2.23 | [2.15, 2.3] | 2.19 | 2.97 | 0.0 | 0 | 0.248 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `ladybug_view` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0006 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0006 | yes | no |
| `networkx` − `neo4j` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0006 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×0.95 | [×0.93, ×0.97] | 0.0001 | 0.0006 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.81 | [×0.77, ×0.85] | 0.0001 | 0.0006 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.85 | [×0.81, ×0.89] | 0.0001 | 0.0006 | yes | yes |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## most_linked_100k

100 requests from synthetic graph, 100,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 27.7 | [27.3, 28] | 28.1 | 30.4 | 0.0 | 0 | 2.86 |
| `rdflib` | 1,399 | [1,366, 1,432] | 1,495 | 1,577 | 0.0 | 0 | 146 |
| `ladybug_view` | 12.3 | [12.2, 12.4] | 12.2 | 13.1 | 0.0 | 0 | 1.27 |
| `ladybug_bulk` | 6.28 | [6.19, 6.37] | 6.2 | 7.15 | 0.0 | 0 | 0.651 |
| `neo4j` | 32.6 | [32.2, 33.1] | 32 | 36.6 | 0.0 | 0 | 3.4 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.02 | [×0.02, ×0.02] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_view` | ×2.25 | [×2.22, ×2.28] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_bulk` | ×4.41 | [×4.32, ×4.49] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `neo4j` | ×0.85 | [×0.83, ×0.86] | 0.0001 | 0.0010 | yes | yes |
| `rdflib` − `ladybug_view` | ×113.93 | [×111.24, ×116.62] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `ladybug_bulk` | ×222.89 | [×217.34, ×228.56] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `neo4j` | ×42.89 | [×41.62, ×44.14] | 0.0001 | 0.0010 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×1.96 | [×1.93, ×1.99] | 0.0001 | 0.0010 | yes | no |
| `ladybug_view` − `neo4j` | ×0.38 | [×0.37, ×0.38] | 0.0001 | 0.0010 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.19 | [×0.19, ×0.20] | 0.0001 | 0.0010 | yes | no |

**Decision (best).** ladybug_bulk is ahead of every other technique after Holm correction.

## How it was run

Rule: For each size and kind of request, the store with the shortest typical time (the geometric mean) is named if its paired difference to every other is significant after Holm correction. If every store it does not beat is equivalent to it (the whole 95% interval of the ratio between 0.79 and 1.26), the simplest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size". A wrong, refused or late answer counts as a failure and as the 30 second limit.

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `networkx` | `networkx_exporter` | none | 0.044 |
| `rdflib` | `rdflib_sparql_engine` | none | 0.0 |
| `ladybug_view` | `ladybug_cypher_engine` | none | 0.0 |
| `ladybug` | `ladybug_ingestion_adapter` | none | 0.018 |
| `ladybug_bulk` | `ladybug_ingestion_adapter` | none | 0.009 |
| `neo4j` | `neo4j_ingestion_adapter` | `Neo4j Kernel@5.26.28` | 0.0 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `f4f747f92c83`; 884.524 s in all, peak memory 7572.2 MB. `run.json` has the full record.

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
