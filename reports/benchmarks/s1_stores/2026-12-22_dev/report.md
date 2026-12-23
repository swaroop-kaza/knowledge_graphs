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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 34.2 | – | 🟡 ÷3.5 | 🟡 ÷4.0 | 🟡 ÷13 | 🟡 ÷13 | 🟡 ÷579 |
| 2 | `ladybug_view` | 119 | 🟡 ×3.5 | – | 🟡 ÷1.16 | 🟡 ÷3.8 | 🟡 ÷3.8 | 🟡 ÷166 |
| 3 | `ladybug_bulk` | 138 | 🟡 ×4.0 | 🟡 ×1.16 | – | 🟡 ÷3.3 | 🟡 ÷3.3 | 🟡 ÷144 |
| 4 | `rdflib` | 451 | 🟡 ×13 | 🟡 ×3.8 | 🟡 ×3.3 | – | 🟡 ÷1.01 | 🟡 ÷44 |
| 5 | `neo4j` | 453 | 🟡 ×13 | 🟡 ×3.8 | 🟡 ×3.3 | 🟡 ×1.01 | – | 🟡 ÷44 |
| 6 | `ladybug` | 19,781 | 🟡 ×579 | 🟡 ×166 | 🟡 ×144 | 🟡 ×44 | 🟡 ×44 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 3.5× | [0.38×, 20×] | 1.0000 | 🟡 too close to call |
| `networkx` | `ladybug_bulk` | 4.0× | [0.69×, 11×] | 1.0000 | 🟡 too close to call |
| `networkx` | `rdflib` | 13× | [1.99×, 45×] | 1.0000 | 🟡 too close to call |
| `networkx` | `neo4j` | 13× | [2.3×, 34×] | 1.0000 | 🟡 too close to call |
| `networkx` | `ladybug` | 579× | [100×, 1,486×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `ladybug_bulk` | 1.16× | [0.52×, 1.83×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `rdflib` | 3.8× | [2.2×, 5.3×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `neo4j` | 3.8× | [1.67×, 6.1×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `ladybug` | 166× | [74×, 265×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `rdflib` | 3.3× | [2.9×, 4.2×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `neo4j` | 3.3× | [3.2×, 3.4×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `ladybug` | 144× | [141×, 145×] | 1.0000 | 🟡 too close to call |
| `rdflib` | `neo4j` | 1.01× | [0.75×, 1.16×] | 1.0000 | 🟡 too close to call |
| `rdflib` | `ladybug` | 44× | [33×, 51×] | 1.0000 | 🟡 too close to call |
| `neo4j` | `ladybug` | 44× | [43×, 44×] | 1.0000 | 🟡 too close to call |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 12.6 | – | 🟡 ÷9.4 | 🟡 ÷27 | 🟡 ÷32 | 🟡 ÷1,406 | 🟡 ÷2,390 |
| 2 | `ladybug_view` | 118 | 🟡 ×9.4 | – | 🟡 ÷2.9 | 🟡 ÷3.4 | 🟡 ÷150 | 🟡 ÷255 |
| 3 | `neo4j` | 338 | 🟡 ×27 | 🟡 ×2.9 | – | ⚪ ÷1.18 | 🟡 ÷52 | 🟡 ÷89 |
| 4 | `rdflib` | 400 | 🟡 ×32 | 🟡 ×3.4 | ⚪ ×1.18 | – | 🟡 ÷44 | 🟡 ÷75 |
| 5 | `ladybug` | 17,641 | 🟡 ×1,406 | 🟡 ×150 | 🟡 ×52 | 🟡 ×44 | – | 🟡 ÷1.70 |
| 6 | `ladybug_bulk` | 30,000 | 🟡 ×2,390 | 🟡 ×255 | 🟡 ×89 | 🟡 ×75 | 🟡 ×1.70 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 9.4× | [5.9×, 23×] | 1.0000 | 🟡 too close to call |
| `networkx` | `neo4j` | 27× | [26×, 28×] | 1.0000 | 🟡 too close to call |
| `networkx` | `rdflib` | 32× | [30×, 33×] | 1.0000 | 🟡 too close to call |
| `networkx` | `ladybug` | 1,406× | [1,367×, 1,444×] | 1.0000 | 🟡 too close to call |
| `networkx` | `ladybug_bulk` | 2,390× | [2,324×, 2,452×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `neo4j` | 2.9× | [1.19×, 4.5×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `rdflib` | 3.4× | [1.41×, 5.4×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `ladybug` | 150× | [62×, 233×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `ladybug_bulk` | 255× | [105×, 398×] | 1.0000 | 🟡 too close to call |
| `neo4j` | `rdflib` | 1.18× | [1.14×, 1.23×] | 1.0000 | ⚪ no real difference |
| `neo4j` | `ladybug` | 52× | [52×, 53×] | 1.0000 | 🟡 too close to call |
| `neo4j` | `ladybug_bulk` | 89× | [88×, 91×] | 1.0000 | 🟡 too close to call |
| `rdflib` | `ladybug` | 44× | [43×, 45×] | 1.0000 | 🟡 too close to call |
| `rdflib` | `ladybug_bulk` | 75× | [74×, 77×] | 1.0000 | 🟡 too close to call |
| `ladybug` | `ladybug_bulk` | 1.70× | [1.70×, 1.70×] | 1.0000 | 🟡 too close to call |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 0.001 | – | 🟢 ÷341 | 🟢 ÷399 | 🟢 ÷406 | 🟢 ÷539 | 🟢 ÷2,868 |
| 2 | `ladybug_view` | 0.341 | 🔴 ×341 | – | 🟢 ÷1.17 | 🟢 ÷1.19 | 🟢 ÷1.58 | 🟢 ÷8.4 |
| 3 | `ladybug_bulk` | 0.399 | 🔴 ×399 | 🔴 ×1.17 | – | ⚪ ÷1.02 | 🟢 ÷1.35 | 🟢 ÷7.2 |
| 4 | `ladybug` | 0.406 | 🔴 ×406 | 🔴 ×1.19 | ⚪ ×1.02 | – | 🟢 ÷1.33 | 🟢 ÷7.1 |
| 5 | `rdflib` | 0.539 | 🔴 ×539 | 🔴 ×1.58 | 🔴 ×1.35 | 🔴 ×1.33 | – | 🟢 ÷5.3 |
| 6 | `neo4j` | 2.87 | 🔴 ×2,868 | 🔴 ×8.4 | 🔴 ×7.2 | 🔴 ×7.1 | 🔴 ×5.3 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 341× | [326×, 357×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_bulk` | 399× | [388×, 410×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug` | 406× | [385×, 426×] | 0.0015 | 🟢 better |
| `networkx` | `rdflib` | 539× | [524×, 556×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 2,868× | [2,789×, 2,953×] | 0.0015 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.17× | [1.11×, 1.23×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_view` | `ladybug` | 1.19× | [1.11×, 1.27×] | 0.0015 | 🟢 better |
| `ladybug_view` | `rdflib` | 1.58× | [1.50×, 1.66×] | 0.0015 | 🟢 better |
| `ladybug_view` | `neo4j` | 8.4× | [8.0×, 8.8×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.02× | [0.97×, 1.07×] | 0.4452 | ⚪ no real difference |
| `ladybug_bulk` | `rdflib` | 1.35× | [1.30×, 1.42×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 7.2× | [7.0×, 7.4×] | 0.0015 | 🟢 better |
| `ladybug` | `rdflib` | 1.33× | [1.26×, 1.40×] | 0.0015 | 🟢 better |
| `ladybug` | `neo4j` | 7.1× | [6.8×, 7.4×] | 0.0015 | 🟢 better |
| `rdflib` | `neo4j` | 5.3× | [5.1×, 5.6×] | 0.0015 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 0.00133 | – | 🟢 ÷586 | 🟢 ÷1,187 | 🟢 ÷1,204 | 🟢 ÷1,375 | 🟢 ÷2,780 |
| 2 | `rdflib` | 0.781 | 🔴 ×586 | – | 🟢 ÷2.0 | 🟢 ÷2.1 | 🟢 ÷2.3 | 🟢 ÷4.7 |
| 3 | `ladybug_view` | 1.58 | 🔴 ×1,187 | 🔴 ×2.0 | – | ⚪ ÷1.01 | 🟢 ÷1.16 | 🟢 ÷2.3 |
| 4 | `ladybug_bulk` | 1.6 | 🔴 ×1,204 | 🔴 ×2.1 | ⚪ ×1.01 | – | 🟢 ÷1.14 | 🟢 ÷2.3 |
| 5 | `ladybug` | 1.83 | 🔴 ×1,375 | 🔴 ×2.3 | 🔴 ×1.16 | 🔴 ×1.14 | – | 🟢 ÷2.0 |
| 6 | `neo4j` | 3.71 | 🔴 ×2,780 | 🔴 ×4.7 | 🔴 ×2.3 | 🔴 ×2.3 | 🔴 ×2.0 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `rdflib` | 586× | [562×, 610×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_view` | 1,187× | [1,139×, 1,237×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_bulk` | 1,204× | [1,153×, 1,261×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug` | 1,375× | [1,272×, 1,484×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 2,780× | [2,643×, 2,949×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug_view` | 2.0× | [1.98×, 2.1×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug_bulk` | 2.1× | [2.0×, 2.1×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug` | 2.3× | [2.2×, 2.5×] | 0.0015 | 🟢 better |
| `rdflib` | `neo4j` | 4.7× | [4.6×, 4.9×] | 0.0015 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.01× | [0.98×, 1.05×] | 0.3643 | ⚪ no real difference |
| `ladybug_view` | `ladybug` | 1.16× | [1.07×, 1.26×] | 0.0078 | 🟢 better |
| `ladybug_view` | `neo4j` | 2.3× | [2.3×, 2.4×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.14× | [1.06×, 1.24×] | 0.0078 | 🟢 better, but inside the margin |
| `ladybug_bulk` | `neo4j` | 2.3× | [2.2×, 2.4×] | 0.0015 | 🟢 better |
| `ladybug` | `neo4j` | 2.0× | [1.86×, 2.2×] | 0.0015 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `networkx` | 0.00918 | – | 🟢 ÷146 | 🟢 ÷153 | 🟢 ÷161 | 🟢 ÷430 |
| 2 | `ladybug_view` | 1.34 | 🔴 ×146 | – | 🟢 ÷1.05 | 🟢 ÷1.10 | 🟢 ÷2.9 |
| 3 | `ladybug_bulk` | 1.4 | 🔴 ×153 | 🔴 ×1.05 | – | 🟢 ÷1.05 | 🟢 ÷2.8 |
| 4 | `ladybug` | 1.48 | 🔴 ×161 | 🔴 ×1.10 | 🔴 ×1.05 | – | 🟢 ÷2.7 |
| 5 | `neo4j` | 3.94 | 🔴 ×430 | 🔴 ×2.9 | 🔴 ×2.8 | 🔴 ×2.7 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 146× | [129×, 166×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug_bulk` | 153× | [134×, 175×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug` | 161× | [141×, 183×] | 0.0010 | 🟢 better |
| `networkx` | `neo4j` | 430× | [367×, 502×] | 0.0010 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.05× | [1.02×, 1.07×] | 0.0034 | 🟢 better, but inside the margin |
| `ladybug_view` | `ladybug` | 1.10× | [1.07×, 1.13×] | 0.0010 | 🟢 better, but inside the margin |
| `ladybug_view` | `neo4j` | 2.9× | [2.8×, 3.1×] | 0.0010 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.05× | [1.02×, 1.09×] | 0.0113 | 🟢 better, but inside the margin |
| `ladybug_bulk` | `neo4j` | 2.8× | [2.7×, 3.0×] | 0.0010 | 🟢 better |
| `ladybug` | `neo4j` | 2.7× | [2.5×, 2.8×] | 0.0010 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `ladybug_bulk` | 1.36 | – | 🟢 ÷1.07 | 🟢 ÷1.43 | 🟢 ÷1.50 | 🟢 ÷5.3 | 🟢 ÷95 |
| 2 | `networkx` | 1.45 | 🔴 ×1.07 | – | 🟢 ÷1.34 | 🟢 ÷1.41 | 🟢 ÷5.0 | 🟢 ÷89 |
| 3 | `ladybug_view` | 1.95 | 🔴 ×1.43 | 🔴 ×1.34 | – | 🟢 ÷1.05 | 🟢 ÷3.7 | 🟢 ÷67 |
| 4 | `ladybug` | 2.04 | 🔴 ×1.50 | 🔴 ×1.41 | 🔴 ×1.05 | – | 🟢 ÷3.5 | 🟢 ÷64 |
| 5 | `neo4j` | 7.24 | 🔴 ×5.3 | 🔴 ×5.0 | 🔴 ×3.7 | 🔴 ×3.5 | – | 🟢 ÷18 |
| 6 | `rdflib` | 130 | 🔴 ×95 | 🔴 ×89 | 🔴 ×67 | 🔴 ×64 | 🔴 ×18 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `ladybug_bulk` | `networkx` | 1.07× | [1.04×, 1.09×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_bulk` | `ladybug_view` | 1.43× | [1.39×, 1.48×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.50× | [1.43×, 1.59×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 5.3× | [5.2×, 5.5×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 95× | [84×, 111×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_view` | 1.34× | [1.32×, 1.36×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug` | 1.41× | [1.35×, 1.48×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 5.0× | [4.9×, 5.1×] | 0.0015 | 🟢 better |
| `networkx` | `rdflib` | 89× | [80×, 103×] | 0.0015 | 🟢 better |
| `ladybug_view` | `ladybug` | 1.05× | [1.01×, 1.10×] | 0.0347 | 🟢 better, but inside the margin |
| `ladybug_view` | `neo4j` | 3.7× | [3.7×, 3.8×] | 0.0015 | 🟢 better |
| `ladybug_view` | `rdflib` | 67× | [60×, 77×] | 0.0015 | 🟢 better |
| `ladybug` | `neo4j` | 3.5× | [3.4×, 3.7×] | 0.0015 | 🟢 better |
| `ladybug` | `rdflib` | 64× | [56×, 73×] | 0.0015 | 🟢 better |
| `neo4j` | `rdflib` | 18× | [16×, 21×] | 0.0015 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `networkx` | 460 | – | 🟡 ÷1.60 | 🟡 ÷2.7 | 🟡 ÷8.5 | 🟡 ÷12 |
| 2 | `ladybug_bulk` | 736 | 🟡 ×1.60 | – | 🟡 ÷1.71 | 🟡 ÷5.3 | 🟡 ÷7.2 |
| 3 | `ladybug_view` | 1,259 | 🟡 ×2.7 | 🟡 ×1.71 | – | 🟡 ÷3.1 | 🟡 ÷4.2 |
| 4 | `rdflib` | 3,918 | 🟡 ×8.5 | 🟡 ×5.3 | 🟡 ×3.1 | – | 🟡 ÷1.35 |
| 5 | `neo4j` | 5,304 | 🟡 ×12 | 🟡 ×7.2 | 🟡 ×4.2 | 🟡 ×1.35 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_bulk` | 1.60× | [1.18×, 1.93×] | 1.0000 | 🟡 too close to call |
| `networkx` | `ladybug_view` | 2.7× | [2.1×, 3.4×] | 1.0000 | 🟡 too close to call |
| `networkx` | `rdflib` | 8.5× | [6.3×, 10.0×] | 1.0000 | 🟡 too close to call |
| `networkx` | `neo4j` | 12× | [8.3×, 16×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `ladybug_view` | 1.71× | [1.50×, 1.90×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `rdflib` | 5.3× | [5.1×, 5.5×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `neo4j` | 7.2× | [6.3×, 8.4×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `rdflib` | 3.1× | [2.9×, 3.4×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `neo4j` | 4.2× | [3.3×, 5.6×] | 1.0000 | 🟡 too close to call |
| `rdflib` | `neo4j` | 1.35× | [1.14×, 1.65×] | 1.0000 | 🟡 too close to call |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `networkx` | 407 | – | 🟡 ÷2.9 | 🟡 ÷7.4 | 🟡 ÷9.3 | 🟡 ÷74 |
| 2 | `ladybug_view` | 1,194 | 🟡 ×2.9 | – | 🟡 ÷2.5 | 🟡 ÷3.2 | 🟡 ÷25 |
| 3 | `rdflib` | 3,015 | 🟡 ×7.4 | 🟡 ×2.5 | – | 🟡 ÷1.25 | 🟡 ÷9.9 |
| 4 | `neo4j` | 3,774 | 🟡 ×9.3 | 🟡 ×3.2 | 🟡 ×1.25 | – | 🟡 ÷8.0 |
| 5 | `ladybug_bulk` | 30,000 | 🟡 ×74 | 🟡 ×25 | 🟡 ×9.9 | 🟡 ×8.0 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 2.9× | [2.6×, 3.3×] | 1.0000 | 🟡 too close to call |
| `networkx` | `rdflib` | 7.4× | [7.0×, 7.9×] | 1.0000 | 🟡 too close to call |
| `networkx` | `neo4j` | 9.3× | [8.9×, 10×] | 1.0000 | 🟡 too close to call |
| `networkx` | `ladybug_bulk` | 74× | [71×, 78×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `rdflib` | 2.5× | [2.4×, 2.7×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `neo4j` | 3.2× | [2.7×, 3.5×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `ladybug_bulk` | 25× | [22×, 27×] | 1.0000 | 🟡 too close to call |
| `rdflib` | `neo4j` | 1.25× | [1.13×, 1.37×] | 1.0000 | 🟡 too close to call |
| `rdflib` | `ladybug_bulk` | 9.9× | [9.1×, 11×] | 1.0000 | 🟡 too close to call |
| `neo4j` | `ladybug_bulk` | 8.0× | [7.8×, 8.1×] | 1.0000 | 🟡 too close to call |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `networkx` | 0.00187 | – | 🟢 ÷183 | 🟢 ÷205 | 🟢 ÷294 | 🟢 ÷1,459 |
| 2 | `ladybug_view` | 0.342 | 🔴 ×183 | – | 🟢 ÷1.12 | 🟢 ÷1.60 | 🟢 ÷8.0 |
| 3 | `ladybug_bulk` | 0.383 | 🔴 ×205 | 🔴 ×1.12 | – | 🟢 ÷1.44 | 🟢 ÷7.1 |
| 4 | `rdflib` | 0.549 | 🔴 ×294 | 🔴 ×1.60 | 🔴 ×1.44 | – | 🟢 ÷5.0 |
| 5 | `neo4j` | 2.73 | 🔴 ×1,459 | 🔴 ×8.0 | 🔴 ×7.1 | 🔴 ×5.0 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 183× | [157×, 213×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug_bulk` | 205× | [176×, 238×] | 0.0010 | 🟢 better |
| `networkx` | `rdflib` | 294× | [254×, 339×] | 0.0010 | 🟢 better |
| `networkx` | `neo4j` | 1,459× | [1,260×, 1,686×] | 0.0010 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.12× | [1.07×, 1.17×] | 0.0010 | 🟢 better, but inside the margin |
| `ladybug_view` | `rdflib` | 1.60× | [1.54×, 1.67×] | 0.0010 | 🟢 better |
| `ladybug_view` | `neo4j` | 8.0× | [7.6×, 8.3×] | 0.0010 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 1.44× | [1.38×, 1.50×] | 0.0010 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 7.1× | [6.8×, 7.4×] | 0.0010 | 🟢 better |
| `rdflib` | `neo4j` | 5.0× | [4.8×, 5.1×] | 0.0010 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `networkx` | 0.00291 | – | 🟢 ÷271 | 🟢 ÷713 | 🟢 ÷1,262 | 🟢 ÷1,976 |
| 2 | `rdflib` | 0.788 | 🔴 ×271 | – | 🟢 ÷2.6 | 🟢 ÷4.7 | 🟢 ÷7.3 |
| 3 | `ladybug_view` | 2.08 | 🔴 ×713 | 🔴 ×2.6 | – | 🟢 ÷1.77 | 🟢 ÷2.8 |
| 4 | `neo4j` | 3.68 | 🔴 ×1,262 | 🔴 ×4.7 | 🔴 ×1.77 | – | 🟢 ÷1.57 |
| 5 | `ladybug_bulk` | 5.76 | 🔴 ×1,976 | 🔴 ×7.3 | 🔴 ×2.8 | 🔴 ×1.57 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `rdflib` | 271× | [240×, 314×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug_view` | 713× | [629×, 828×] | 0.0010 | 🟢 better |
| `networkx` | `neo4j` | 1,262× | [1,115×, 1,456×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug_bulk` | 1,976× | [1,745×, 2,295×] | 0.0010 | 🟢 better |
| `rdflib` | `ladybug_view` | 2.6× | [2.6×, 2.7×] | 0.0010 | 🟢 better |
| `rdflib` | `neo4j` | 4.7× | [4.4×, 4.9×] | 0.0010 | 🟢 better |
| `rdflib` | `ladybug_bulk` | 7.3× | [7.1×, 7.5×] | 0.0010 | 🟢 better |
| `ladybug_view` | `neo4j` | 1.77× | [1.70×, 1.85×] | 0.0010 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 2.8× | [2.7×, 2.8×] | 0.0010 | 🟢 better |
| `neo4j` | `ladybug_bulk` | 1.57× | [1.49×, 1.64×] | 0.0010 | 🟢 better |

</details>

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## shortest_path_100k

30 requests from synthetic graph, 100,000 edges, seed 20261222, dev split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.0152 | [0.0116, 0.0196] | 0.0165 | 0.0512 | 0.0 | 0 | 0.0007 |
| `ladybug_view` | 1.78 | [1.69, 1.87] | 1.89 | 2.09 | 0.0 | 0 | 0.0589 |
| `ladybug_bulk` | 1.88 | [1.78, 1.98] | 1.94 | 2.27 | 0.0 | 0 | 0.0626 |
| `neo4j` | 3.76 | [3.53, 3.99] | 3.97 | 4.63 | 0.0 | 0 | 0.15 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 |
|---:|---|---:|---|---|---|---|
| 1 | `networkx` | 0.0152 | – | 🟢 ÷117 | 🟢 ÷124 | 🟢 ÷248 |
| 2 | `ladybug_view` | 1.78 | 🔴 ×117 | – | 🟢 ÷1.06 | 🟢 ÷2.1 |
| 3 | `ladybug_bulk` | 1.88 | 🔴 ×124 | 🔴 ×1.06 | – | 🟢 ÷2.0 |
| 4 | `neo4j` | 3.76 | 🔴 ×248 | 🔴 ×2.1 | 🔴 ×2.0 | – |

<details><summary>The tests behind it: 6 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 117× | [93×, 149×] | 0.0006 | 🟢 better |
| `networkx` | `ladybug_bulk` | 124× | [98×, 157×] | 0.0006 | 🟢 better |
| `networkx` | `neo4j` | 248× | [187×, 332×] | 0.0006 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.06× | [1.03×, 1.08×] | 0.0006 | 🟢 better, but inside the margin |
| `ladybug_view` | `neo4j` | 2.1× | [1.94×, 2.3×] | 0.0006 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 2.0× | [1.83×, 2.2×] | 0.0006 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `ladybug_bulk` | 6.14 | – | 🟢 ÷1.94 | 🟢 ÷3.8 | 🟢 ÷5.3 | 🟢 ÷219 |
| 2 | `ladybug_view` | 11.9 | 🔴 ×1.94 | – | 🟢 ÷1.96 | 🟢 ÷2.7 | 🟢 ÷113 |
| 3 | `networkx` | 23.4 | 🔴 ×3.8 | 🔴 ×1.96 | – | 🟢 ÷1.40 | 🟢 ÷58 |
| 4 | `neo4j` | 32.6 | 🔴 ×5.3 | 🔴 ×2.7 | 🔴 ×1.40 | – | 🟢 ÷41 |
| 5 | `rdflib` | 1,348 | 🔴 ×219 | 🔴 ×113 | 🔴 ×58 | 🔴 ×41 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `ladybug_bulk` | `ladybug_view` | 1.94× | [1.90×, 1.98×] | 0.0010 | 🟢 better |
| `ladybug_bulk` | `networkx` | 3.8× | [3.7×, 3.9×] | 0.0010 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 5.3× | [5.2×, 5.5×] | 0.0010 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 219× | [209×, 229×] | 0.0010 | 🟢 better |
| `ladybug_view` | `networkx` | 1.96× | [1.93×, 2.00×] | 0.0010 | 🟢 better |
| `ladybug_view` | `neo4j` | 2.7× | [2.7×, 2.8×] | 0.0010 | 🟢 better |
| `ladybug_view` | `rdflib` | 113× | [108×, 118×] | 0.0010 | 🟢 better |
| `networkx` | `neo4j` | 1.40× | [1.36×, 1.43×] | 0.0010 | 🟢 better |
| `networkx` | `rdflib` | 58× | [55×, 60×] | 0.0010 | 🟢 better |
| `neo4j` | `rdflib` | 41× | [39×, 43×] | 0.0010 | 🟢 better |

</details>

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
