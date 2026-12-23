<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# s1_stores v1: dev run of 2026-12-22

Which graph store answers which kind of request fastest on one machine, at 10,000 and 100,000 edges, when each is written and asked the way this library does it?

Metric: Typical time, ms, lower is better, with 95% intervals (10,000 resamples of one request). Margin a ratio of ×1.26; α = 0.05 after Holm, within each group.

## load_10k

3 requests from synthetic graph, 10,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 34.2 | [13.6, 198] | 14.9 | 180 | 0.0 | 0 | 0.232 |
| `rdflib` | 451 | [383, 607] | 394 | 585 | 0.0 | 0 | 1.51 |
| `ladybug_view` | 119 | [74.7, 273] | 82.8 | 254 | 0.0 | 0 | 0.443 |
| `ladybug` | 19,781 | [19,376, 20,148] | 19,827 | 20,116 | 0.0 | 0 | 60.2 |
| `ladybug_bulk` | 138 | [133, 143] | 137 | 143 | 0.0 | 0 | 0.493 |
| `neo4j` | 453 | [446, 457] | 457 | 457 | 0.0 | 0 | 1.64 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.08 | [×0.02, ×0.50] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug_view` | ×0.29 | [×0.05, ×2.65] | 0.5093 | 1.0000 | no | no |
| `networkx` − `ladybug` | ×0.00 | [×0.00, ×0.01] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug_bulk` | ×0.25 | [×0.09, ×1.45] | 0.5093 | 1.0000 | no | no |
| `networkx` − `neo4j` | ×0.08 | [×0.03, ×0.43] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug_view` | ×3.78 | [×2.22, ×5.27] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug` | ×0.02 | [×0.02, ×0.03] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug_bulk` | ×3.27 | [×2.88, ×4.24] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `neo4j` | ×0.99 | [×0.86, ×1.33] | 1.0000 | 1.0000 | no | no |
| `ladybug_view` − `ladybug` | ×0.01 | [×0.00, ×0.01] | 0.2496 | 1.0000 | no | no |
| `ladybug_view` − `ladybug_bulk` | ×0.87 | [×0.55, ×1.91] | 1.0000 | 1.0000 | no | no |
| `ladybug_view` − `neo4j` | ×0.26 | [×0.16, ×0.60] | 0.2496 | 1.0000 | no | no |
| `ladybug` − `ladybug_bulk` | ×143.72 | [×140.71, ×145.50] | 0.2496 | 1.0000 | no | no |
| `ladybug` − `neo4j` | ×43.64 | [×43.39, ×44.11] | 0.2496 | 1.0000 | no | no |
| `ladybug_bulk` − `neo4j` | ×0.30 | [×0.30, ×0.31] | 0.2496 | 1.0000 | no | no |

**Decision (no difference detected).** networkx leads, but its difference to rdflib, ladybug_view, ladybug, ladybug_bulk, neo4j is neither significant nor inside ±0.1: no difference detected at this sample size.

## load_again_10k

3 requests from synthetic graph, 10,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 12.6 | [12.2, 12.9] | 12.5 | 12.9 | 0.0 | 0 | 0.0425 |
| `rdflib` | 400 | [389, 405] | 404 | 405 | 0.0 | 0 | 1.32 |
| `ladybug_view` | 118 | [75.4, 286] | 75.9 | 265 | 0.0 | 0 | 0.442 |
| `ladybug` | 17,641 | [17,604, 17,667] | 17,651 | 17,665 | 0.0 | 0 | 52.9 |
| `ladybug_bulk` | 30,000 | [30,000, 30,000] | 30,000 | 30,000 | 100.0 | 3 | 0.156 |
| `neo4j` | 338 | [331, 342] | 341 | 342 | 0.0 | 0 | 1.04 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.03 | [×0.03, ×0.03] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug_view` | ×0.11 | [×0.04, ×0.17] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug` | ×0.00 | [×0.00, ×0.00] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.2496 | 1.0000 | no | no |
| `networkx` − `neo4j` | ×0.04 | [×0.04, ×0.04] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug_view` | ×3.39 | [×1.41, ×5.37] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug` | ×0.02 | [×0.02, ×0.02] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug_bulk` | ×0.01 | [×0.01, ×0.01] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `neo4j` | ×1.18 | [×1.14, ×1.23] | 0.2496 | 1.0000 | no | yes |
| `ladybug_view` − `ladybug` | ×0.01 | [×0.00, ×0.02] | 0.2496 | 1.0000 | no | no |
| `ladybug_view` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.01] | 0.2496 | 1.0000 | no | no |
| `ladybug_view` − `neo4j` | ×0.35 | [×0.22, ×0.84] | 0.2496 | 1.0000 | no | no |
| `ladybug` − `ladybug_bulk` | ×0.59 | [×0.59, ×0.59] | 0.2496 | 1.0000 | no | no |
| `ladybug` − `neo4j` | ×52.22 | [×51.58, ×53.25] | 0.2496 | 1.0000 | no | no |
| `ladybug_bulk` − `neo4j` | ×88.81 | [×87.66, ×90.75] | 0.2496 | 1.0000 | no | no |

**Decision (no difference detected).** networkx leads, but its difference to rdflib, ladybug_view, ladybug, ladybug_bulk, neo4j is neither significant nor inside ±0.1: no difference detected at this sample size.

## look_up_10k

30 requests from synthetic graph, 10,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.001 | [0.001, 0.001] | 0.000313 | 0.000459 | 0.0 | 0 | 0 |
| `rdflib` | 0.539 | [0.524, 0.556] | 0.538 | 0.637 | 0.0 | 0 | 0.0181 |
| `ladybug_view` | 0.341 | [0.326, 0.357] | 0.34 | 0.411 | 0.0 | 0 | 0.0129 |
| `ladybug` | 0.406 | [0.385, 0.426] | 0.414 | 0.484 | 0.0 | 0 | 0.014 |
| `ladybug_bulk` | 0.399 | [0.388, 0.41] | 0.394 | 0.467 | 0.0 | 0 | 0.0137 |
| `neo4j` | 2.87 | [2.79, 2.95] | 2.83 | 3.3 | 0.0 | 0 | 0.0988 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×1.58 | [×1.50, ×1.66] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×1.33 | [×1.26, ×1.40] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×1.35 | [×1.30, ×1.42] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×0.19 | [×0.18, ×0.20] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×0.84 | [×0.79, ×0.90] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×0.86 | [×0.81, ×0.90] | 0.0002 | 0.0015 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.12 | [×0.11, ×0.13] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.02 | [×0.97, ×1.07] | 0.4452 | 0.4452 | no | yes |
| `ladybug` − `neo4j` | ×0.14 | [×0.13, ×0.15] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.14 | [×0.14, ×0.14] | 0.0001 | 0.0015 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## two_steps_10k

30 requests from synthetic graph, 10,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.00133 | [0.00128, 0.00139] | 0.00137 | 0.00156 | 0.0 | 0 | 0.0001 |
| `rdflib` | 0.781 | [0.774, 0.793] | 0.775 | 0.792 | 0.0 | 0 | 0.0259 |
| `ladybug_view` | 1.58 | [1.55, 1.62] | 1.56 | 1.74 | 0.0 | 0 | 0.0533 |
| `ladybug` | 1.83 | [1.7, 1.98] | 1.83 | 2.59 | 0.0 | 0 | 0.0622 |
| `ladybug_bulk` | 1.6 | [1.58, 1.63] | 1.59 | 1.77 | 0.0 | 0 | 0.0541 |
| `neo4j` | 3.71 | [3.6, 3.83] | 3.67 | 4.15 | 0.0 | 0 | 0.126 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×0.49 | [×0.48, ×0.51] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×0.43 | [×0.39, ×0.46] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×0.49 | [×0.48, ×0.50] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×0.21 | [×0.20, ×0.22] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×0.86 | [×0.79, ×0.94] | 0.0026 | 0.0078 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×0.99 | [×0.96, ×1.02] | 0.3643 | 0.3643 | no | yes |
| `ladybug_view` − `neo4j` | ×0.43 | [×0.41, ×0.44] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.14 | [×1.06, ×1.24] | 0.0028 | 0.0078 | yes | yes |
| `ladybug` − `neo4j` | ×0.49 | [×0.46, ×0.54] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.43 | [×0.42, ×0.45] | 0.0001 | 0.0015 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## shortest_path_10k

30 requests from synthetic graph, 10,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.00918 | [0.00794, 0.0106] | 0.00933 | 0.017 | 0.0 | 0 | 0.0006 |
| `ladybug_view` | 1.34 | [1.3, 1.38] | 1.34 | 1.54 | 0.0 | 0 | 0.0461 |
| `ladybug` | 1.48 | [1.42, 1.54] | 1.49 | 1.82 | 0.0 | 0 | 0.0498 |
| `ladybug_bulk` | 1.4 | [1.36, 1.44] | 1.41 | 1.53 | 0.0 | 0 | 0.0468 |
| `neo4j` | 3.94 | [3.79, 4.1] | 3.92 | 4.69 | 0.0 | 0 | 0.132 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `ladybug_view` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `ladybug_view` − `ladybug` | ×0.91 | [×0.88, ×0.94] | 0.0001 | 0.0010 | yes | yes |
| `ladybug_view` − `ladybug_bulk` | ×0.96 | [×0.93, ×0.98] | 0.0017 | 0.0034 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.34 | [×0.32, ×0.36] | 0.0001 | 0.0010 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.05 | [×1.02, ×1.09] | 0.0113 | 0.0113 | yes | yes |
| `ladybug` − `neo4j` | ×0.37 | [×0.35, ×0.40] | 0.0001 | 0.0010 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.36 | [×0.34, ×0.37] | 0.0001 | 0.0010 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## most_linked_10k

30 requests from synthetic graph, 10,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 1.45 | [1.45, 1.46] | 1.45 | 1.48 | 0.0 | 0 | 0.0482 |
| `rdflib` | 130 | [116, 150] | 112 | 331 | 0.0 | 0 | 4.59 |
| `ladybug_view` | 1.95 | [1.92, 1.97] | 1.94 | 2.08 | 0.0 | 0 | 0.0674 |
| `ladybug` | 2.04 | [1.96, 2.15] | 1.97 | 2.83 | 0.0 | 0 | 0.0684 |
| `ladybug_bulk` | 1.36 | [1.33, 1.4] | 1.36 | 1.54 | 0.0 | 0 | 0.0459 |
| `neo4j` | 7.24 | [7.14, 7.35] | 7.2 | 7.72 | 0.0 | 0 | 0.243 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_view` | ×0.75 | [×0.74, ×0.75] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug` | ×0.71 | [×0.68, ×0.74] | 0.0001 | 0.0015 | yes | no |
| `networkx` − `ladybug_bulk` | ×1.07 | [×1.04, ×1.09] | 0.0001 | 0.0015 | yes | yes |
| `networkx` − `neo4j` | ×0.20 | [×0.20, ×0.20] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_view` | ×66.69 | [×59.54, ×77.17] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug` | ×63.51 | [×56.27, ×73.27] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `ladybug_bulk` | ×95.40 | [×84.00, ×111.24] | 0.0001 | 0.0015 | yes | no |
| `rdflib` − `neo4j` | ×17.93 | [×15.94, ×20.78] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `ladybug` | ×0.95 | [×0.91, ×0.99] | 0.0347 | 0.0347 | yes | yes |
| `ladybug_view` − `ladybug_bulk` | ×1.43 | [×1.39, ×1.48] | 0.0001 | 0.0015 | yes | no |
| `ladybug_view` − `neo4j` | ×0.27 | [×0.26, ×0.27] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `ladybug_bulk` | ×1.50 | [×1.43, ×1.59] | 0.0001 | 0.0015 | yes | no |
| `ladybug` − `neo4j` | ×0.28 | [×0.27, ×0.30] | 0.0001 | 0.0015 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.19 | [×0.18, ×0.19] | 0.0001 | 0.0015 | yes | no |

**Decision (best).** ladybug_bulk is ahead of every other technique after Holm correction.

## load_100k

3 requests from synthetic graph, 100,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 460 | [383, 630] | 403 | 607 | 0.0 | 0 | 1.49 |
| `rdflib` | 3,918 | [3,771, 4,021] | 3,966 | 4,015 | 0.0 | 0 | 12.9 |
| `ladybug_view` | 1,259 | [1,107, 1,378] | 1,308 | 1,371 | 0.0 | 0 | 3.81 |
| `ladybug_bulk` | 736 | [726, 741] | 740 | 741 | 0.0 | 0 | 2.3 |
| `neo4j` | 5,304 | [4,582, 6,225] | 5,231 | 6,125 | 0.0 | 0 | 19.6 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.12 | [×0.10, ×0.16] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug_view` | ×0.37 | [×0.29, ×0.48] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug_bulk` | ×0.63 | [×0.52, ×0.85] | 0.2496 | 1.0000 | no | no |
| `networkx` − `neo4j` | ×0.09 | [×0.06, ×0.12] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug_view` | ×3.11 | [×2.92, ×3.41] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug_bulk` | ×5.33 | [×5.10, ×5.54] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `neo4j` | ×0.74 | [×0.61, ×0.88] | 0.2496 | 1.0000 | no | no |
| `ladybug_view` − `ladybug_bulk` | ×1.71 | [×1.50, ×1.90] | 0.2496 | 1.0000 | no | no |
| `ladybug_view` − `neo4j` | ×0.24 | [×0.18, ×0.30] | 0.2496 | 1.0000 | no | no |
| `ladybug_bulk` − `neo4j` | ×0.14 | [×0.12, ×0.16] | 0.2496 | 1.0000 | no | no |

**Decision (no difference detected).** networkx leads, but its difference to rdflib, ladybug_view, ladybug_bulk, neo4j is neither significant nor inside ±0.1: no difference detected at this sample size.

## load_again_100k

3 requests from synthetic graph, 100,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 407 | [383, 424] | 417 | 423 | 0.0 | 0 | 1.29 |
| `rdflib` | 3,015 | [2,791, 3,292] | 2,985 | 3,261 | 0.0 | 0 | 10.2 |
| `ladybug_view` | 1,194 | [1,108, 1,381] | 1,113 | 1,354 | 0.0 | 0 | 3.61 |
| `ladybug_bulk` | 30,000 | [30,000, 30,000] | 30,000 | 30,000 | 100.0 | 3 | 1.27 |
| `neo4j` | 3,774 | [3,713, 3,832] | 3,776 | 3,826 | 0.0 | 0 | 11.4 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.14 | [×0.13, ×0.14] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug_view` | ×0.34 | [×0.30, ×0.38] | 0.2496 | 1.0000 | no | no |
| `networkx` − `ladybug_bulk` | ×0.01 | [×0.01, ×0.01] | 0.2496 | 1.0000 | no | no |
| `networkx` − `neo4j` | ×0.11 | [×0.10, ×0.11] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug_view` | ×2.53 | [×2.38, ×2.68] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `ladybug_bulk` | ×0.10 | [×0.09, ×0.11] | 0.2496 | 1.0000 | no | no |
| `rdflib` − `neo4j` | ×0.80 | [×0.73, ×0.89] | 0.2496 | 1.0000 | no | no |
| `ladybug_view` − `ladybug_bulk` | ×0.04 | [×0.04, ×0.05] | 0.2496 | 1.0000 | no | no |
| `ladybug_view` − `neo4j` | ×0.32 | [×0.29, ×0.37] | 0.2496 | 1.0000 | no | no |
| `ladybug_bulk` − `neo4j` | ×7.95 | [×7.83, ×8.08] | 0.2496 | 1.0000 | no | no |

**Decision (no difference detected).** networkx leads, but its difference to rdflib, ladybug_view, ladybug_bulk, neo4j is neither significant nor inside ±0.1: no difference detected at this sample size.

## look_up_100k

30 requests from synthetic graph, 100,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.00187 | [0.00163, 0.00216] | 0.00188 | 0.00375 | 0.0 | 0 | 0.0001 |
| `rdflib` | 0.549 | [0.536, 0.567] | 0.538 | 0.584 | 0.0 | 0 | 0.0187 |
| `ladybug_view` | 0.342 | [0.329, 0.357] | 0.346 | 0.413 | 0.0 | 0 | 0.0117 |
| `ladybug_bulk` | 0.383 | [0.367, 0.398] | 0.39 | 0.449 | 0.0 | 0 | 0.0133 |
| `neo4j` | 2.73 | [2.64, 2.81] | 2.73 | 3.1 | 0.0 | 0 | 0.106 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_view` | ×0.01 | [×0.00, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.01] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `ladybug_view` | ×1.60 | [×1.54, ×1.67] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `ladybug_bulk` | ×1.44 | [×1.38, ×1.50] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `neo4j` | ×0.20 | [×0.20, ×0.21] | 0.0001 | 0.0010 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×0.90 | [×0.85, ×0.94] | 0.0003 | 0.0010 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.13 | [×0.12, ×0.13] | 0.0001 | 0.0010 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.14 | [×0.13, ×0.15] | 0.0001 | 0.0010 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## two_steps_100k

30 requests from synthetic graph, 100,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.00291 | [0.00252, 0.00328] | 0.00308 | 0.00407 | 0.0 | 0 | 0.0001 |
| `rdflib` | 0.788 | [0.773, 0.806] | 0.775 | 0.861 | 0.0 | 0 | 0.0263 |
| `ladybug_view` | 2.08 | [2.03, 2.12] | 2.1 | 2.21 | 0.0 | 0 | 0.0696 |
| `ladybug_bulk` | 5.76 | [5.69, 5.82] | 5.76 | 6.04 | 0.0 | 0 | 0.191 |
| `neo4j` | 3.68 | [3.51, 3.85] | 3.6 | 4.75 | 0.0 | 0 | 0.153 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_view` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.00] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `ladybug_view` | ×0.38 | [×0.37, ×0.39] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `ladybug_bulk` | ×0.14 | [×0.13, ×0.14] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `neo4j` | ×0.21 | [×0.20, ×0.23] | 0.0001 | 0.0010 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×0.36 | [×0.35, ×0.37] | 0.0001 | 0.0010 | yes | no |
| `ladybug_view` − `neo4j` | ×0.56 | [×0.54, ×0.59] | 0.0001 | 0.0010 | yes | no |
| `ladybug_bulk` − `neo4j` | ×1.57 | [×1.49, ×1.64] | 0.0001 | 0.0010 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## shortest_path_100k

30 requests from synthetic graph, 100,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.0152 | [0.0116, 0.0196] | 0.0165 | 0.0512 | 0.0 | 0 | 0.0007 |
| `ladybug_view` | 1.78 | [1.69, 1.87] | 1.89 | 2.09 | 0.0 | 0 | 0.0589 |
| `ladybug_bulk` | 1.88 | [1.78, 1.98] | 1.94 | 2.27 | 0.0 | 0 | 0.0626 |
| `neo4j` | 3.76 | [3.53, 3.99] | 3.97 | 4.63 | 0.0 | 0 | 0.15 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `ladybug_view` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0006 | yes | no |
| `networkx` − `ladybug_bulk` | ×0.01 | [×0.01, ×0.01] | 0.0001 | 0.0006 | yes | no |
| `networkx` − `neo4j` | ×0.00 | [×0.00, ×0.01] | 0.0001 | 0.0006 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×0.95 | [×0.92, ×0.97] | 0.0004 | 0.0006 | yes | yes |
| `ladybug_view` − `neo4j` | ×0.47 | [×0.43, ×0.52] | 0.0001 | 0.0006 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.50 | [×0.46, ×0.55] | 0.0001 | 0.0006 | yes | no |

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## most_linked_100k

30 requests from synthetic graph, 100,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 23.4 | [23, 23.8] | 23.2 | 25.9 | 0.0 | 0 | 0.776 |
| `rdflib` | 1,348 | [1,295, 1,402] | 1,453 | 1,470 | 0.0 | 0 | 45 |
| `ladybug_view` | 11.9 | [11.8, 12.1] | 11.9 | 12.5 | 0.0 | 0 | 0.395 |
| `ladybug_bulk` | 6.14 | [6.03, 6.26] | 6.15 | 6.78 | 0.0 | 0 | 0.205 |
| `neo4j` | 32.6 | [32.1, 33.4] | 32 | 35.3 | 0.0 | 0 | 1.11 |

| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |
|---|---|---|---|---|---|---|
| `networkx` − `rdflib` | ×0.02 | [×0.02, ×0.02] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_view` | ×1.96 | [×1.93, ×2.00] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `ladybug_bulk` | ×3.80 | [×3.71, ×3.91] | 0.0001 | 0.0010 | yes | no |
| `networkx` − `neo4j` | ×0.72 | [×0.70, ×0.73] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `ladybug_view` | ×113.03 | [×108.48, ×117.53] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `ladybug_bulk` | ×219.39 | [×209.39, ×229.17] | 0.0001 | 0.0010 | yes | no |
| `rdflib` − `neo4j` | ×41.30 | [×39.36, ×43.14] | 0.0001 | 0.0010 | yes | no |
| `ladybug_view` − `ladybug_bulk` | ×1.94 | [×1.90, ×1.98] | 0.0001 | 0.0010 | yes | no |
| `ladybug_view` − `neo4j` | ×0.37 | [×0.36, ×0.37] | 0.0001 | 0.0010 | yes | no |
| `ladybug_bulk` − `neo4j` | ×0.19 | [×0.18, ×0.19] | 0.0001 | 0.0010 | yes | no |

**Decision (best).** ladybug_bulk is ahead of every other technique after Holm correction.

## How it was run

Rule: For each size and kind of request, the store with the shortest typical time (the geometric mean) is named if its paired difference to every other is significant after Holm correction. If every store it does not beat is equivalent to it (the whole 95% interval of the ratio between 0.79 and 1.26), the simplest of those, first in the list, is named. Otherwise the result is "no difference detected at this sample size". A wrong, refused or late answer counts as a failure and as the 30 second limit.

| Technique | Variant | Model | Load, s |
|---|---|---|---|
| `networkx` | `networkx_exporter` | none | 0.042 |
| `rdflib` | `rdflib_sparql_engine` | none | 0.0 |
| `ladybug_view` | `ladybug_cypher_engine` | none | 0.0 |
| `ladybug` | `ladybug_ingestion_adapter` | none | 0.01 |
| `ladybug_bulk` | `ladybug_ingestion_adapter` | none | 0.009 |
| `neo4j` | `neo4j_ingestion_adapter` | `Neo4j Kernel@5.26.28` | 0.0 |

Run on Apple M4 Pro with 48.0 GB, Python 3.12.9, commit `f2f5874c0324` with uncommitted changes; 246.659 s in all, peak memory 3570.6 MB. `run.json` has the full record.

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
