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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 35.1 | – | 🟡 ÷3.6 | 🟡 ÷3.8 | 🟡 ÷6.7 | 🟡 ÷14 | 🟡 ÷21 |
| 2 | `ladybug_view` | 125 | 🟡 ×3.6 | – | 🟡 ÷1.07 | 🟡 ÷1.86 | 🟡 ÷3.9 | 🟡 ÷5.8 |
| 3 | `ladybug_bulk` | 135 | 🟡 ×3.8 | 🟡 ×1.07 | – | 🟡 ÷1.73 | 🟡 ÷3.6 | 🟡 ÷5.4 |
| 4 | `ladybug` | 233 | 🟡 ×6.7 | 🟡 ×1.86 | 🟡 ×1.73 | – | 🟡 ÷2.1 | 🟡 ÷3.1 |
| 5 | `rdflib` | 484 | 🟡 ×14 | 🟡 ×3.9 | 🟡 ×3.6 | 🟡 ×2.1 | – | 🟡 ÷1.50 |
| 6 | `neo4j` | 727 | 🟡 ×21 | 🟡 ×5.8 | 🟡 ×5.4 | 🟡 ×3.1 | 🟡 ×1.50 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 3.6× | [0.35×, 21×] | 1.0000 | 🟡 too close to call |
| `networkx` | `ladybug_bulk` | 3.8× | [0.64×, 9.7×] | 1.0000 | 🟡 too close to call |
| `networkx` | `ladybug` | 6.7× | [1.12×, 16×] | 1.0000 | 🟡 too close to call |
| `networkx` | `rdflib` | 14× | [2.0×, 47×] | 1.0000 | 🟡 too close to call |
| `networkx` | `neo4j` | 21× | [2.8×, 91×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `ladybug_bulk` | 1.07× | [0.45×, 1.84×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `ladybug` | 1.86× | [0.77×, 3.2×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `rdflib` | 3.9× | [2.2×, 5.8×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `neo4j` | 5.8× | [1.62×, 15×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `ladybug` | 1.73× | [1.70×, 1.76×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `rdflib` | 3.6× | [3.0×, 4.8×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `neo4j` | 5.4× | [3.6×, 10.0×] | 1.0000 | 🟡 too close to call |
| `ladybug` | `rdflib` | 2.1× | [1.73×, 2.8×] | 1.0000 | 🟡 too close to call |
| `ladybug` | `neo4j` | 3.1× | [2.1×, 5.7×] | 1.0000 | 🟡 too close to call |
| `rdflib` | `neo4j` | 1.50× | [0.74×, 3.3×] | 1.0000 | 🟡 too close to call |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 12.8 | – | 🟡 ÷9.5 | 🟡 ÷15 | 🟡 ÷21 | 🟡 ÷29 | 🟡 ÷33 |
| 2 | `ladybug_view` | 123 | 🟡 ×9.5 | – | 🟡 ÷1.57 | 🟡 ÷2.2 | 🟡 ÷3.0 | 🟡 ÷3.5 |
| 3 | `ladybug_bulk` | 192 | 🟡 ×15 | 🟡 ×1.57 | – | 🟡 ÷1.41 | 🟡 ÷1.92 | 🟡 ÷2.2 |
| 4 | `ladybug` | 271 | 🟡 ×21 | 🟡 ×2.2 | 🟡 ×1.41 | – | 🟡 ÷1.36 | 🟡 ÷1.57 |
| 5 | `neo4j` | 369 | 🟡 ×29 | 🟡 ×3.0 | 🟡 ×1.92 | 🟡 ×1.36 | – | 🟡 ÷1.15 |
| 6 | `rdflib` | 426 | 🟡 ×33 | 🟡 ×3.5 | 🟡 ×2.2 | 🟡 ×1.57 | 🟡 ×1.15 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 9.5× | [5.8×, 25×] | 1.0000 | 🟡 too close to call |
| `networkx` | `ladybug_bulk` | 15× | [15×, 15×] | 1.0000 | 🟡 too close to call |
| `networkx` | `ladybug` | 21× | [19×, 24×] | 1.0000 | 🟡 too close to call |
| `networkx` | `neo4j` | 29× | [27×, 33×] | 1.0000 | 🟡 too close to call |
| `networkx` | `rdflib` | 33× | [31×, 34×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `ladybug_bulk` | 1.57× | [0.61×, 2.5×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `ladybug` | 2.2× | [0.97×, 3.4×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `neo4j` | 3.0× | [1.07×, 5.7×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `rdflib` | 3.5× | [1.38×, 5.6×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `ladybug` | 1.41× | [1.30×, 1.58×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `neo4j` | 1.92× | [1.74×, 2.2×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `rdflib` | 2.2× | [2.1×, 2.3×] | 1.0000 | 🟡 too close to call |
| `ladybug` | `neo4j` | 1.36× | [1.10×, 1.72×] | 1.0000 | 🟡 too close to call |
| `ladybug` | `rdflib` | 1.57× | [1.43×, 1.65×] | 1.0000 | 🟡 too close to call |
| `neo4j` | `rdflib` | 1.15× | [0.96×, 1.29×] | 1.0000 | 🟡 too close to call |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 0.00108 | – | 🟢 ÷312 | 🟢 ÷347 | 🟢 ÷365 | 🟢 ÷515 | 🟢 ÷3,014 |
| 2 | `ladybug_view` | 0.336 | 🔴 ×312 | – | 🟢 ÷1.11 | 🟢 ÷1.17 | 🟢 ÷1.65 | 🟢 ÷9.6 |
| 3 | `ladybug` | 0.373 | 🔴 ×347 | 🔴 ×1.11 | – | ⚪ ÷1.05 | 🟢 ÷1.48 | 🟢 ÷8.7 |
| 4 | `ladybug_bulk` | 0.392 | 🔴 ×365 | 🔴 ×1.17 | ⚪ ×1.05 | – | 🟢 ÷1.41 | 🟢 ÷8.3 |
| 5 | `rdflib` | 0.554 | 🔴 ×515 | 🔴 ×1.65 | 🔴 ×1.48 | 🔴 ×1.41 | – | 🟢 ÷5.9 |
| 6 | `neo4j` | 3.24 | 🔴 ×3,014 | 🔴 ×9.6 | 🔴 ×8.7 | 🔴 ×8.3 | 🔴 ×5.9 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 312× | [291×, 332×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug` | 347× | [320×, 374×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_bulk` | 365× | [338×, 392×] | 0.0015 | 🟢 better |
| `networkx` | `rdflib` | 515× | [481×, 545×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 3,014× | [2,771×, 3,264×] | 0.0015 | 🟢 better |
| `ladybug_view` | `ladybug` | 1.11× | [1.05×, 1.18×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_view` | `ladybug_bulk` | 1.17× | [1.10×, 1.25×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_view` | `rdflib` | 1.65× | [1.57×, 1.73×] | 0.0015 | 🟢 better |
| `ladybug_view` | `neo4j` | 9.6× | [9.2×, 10×] | 0.0015 | 🟢 better |
| `ladybug` | `ladybug_bulk` | 1.05× | [1.00×, 1.11×] | 0.0594 | ⚪ no real difference |
| `ladybug` | `rdflib` | 1.48× | [1.41×, 1.56×] | 0.0015 | 🟢 better |
| `ladybug` | `neo4j` | 8.7× | [8.2×, 9.2×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 1.41× | [1.34×, 1.49×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 8.3× | [7.8×, 8.9×] | 0.0015 | 🟢 better |
| `rdflib` | `neo4j` | 5.9× | [5.5×, 6.2×] | 0.0015 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 0.00142 | – | 🟢 ÷558 | 🟢 ÷1,102 | 🟢 ÷1,110 | 🟢 ÷1,127 | 🟢 ÷3,623 |
| 2 | `rdflib` | 0.795 | 🔴 ×558 | – | 🟢 ÷1.97 | 🟢 ÷1.99 | 🟢 ÷2.0 | 🟢 ÷6.5 |
| 3 | `ladybug_bulk` | 1.57 | 🔴 ×1,102 | 🔴 ×1.97 | – | ⚪ ÷1.01 | ⚪ ÷1.02 | 🟢 ÷3.3 |
| 4 | `ladybug_view` | 1.58 | 🔴 ×1,110 | 🔴 ×1.99 | ⚪ ×1.01 | – | ⚪ ÷1.01 | 🟢 ÷3.3 |
| 5 | `ladybug` | 1.6 | 🔴 ×1,127 | 🔴 ×2.0 | ⚪ ×1.02 | ⚪ ×1.01 | – | 🟢 ÷3.2 |
| 6 | `neo4j` | 5.16 | 🔴 ×3,623 | 🔴 ×6.5 | 🔴 ×3.3 | 🔴 ×3.3 | 🔴 ×3.2 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `rdflib` | 558× | [530×, 581×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_bulk` | 1,102× | [1,031×, 1,159×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_view` | 1,110× | [1,052×, 1,161×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug` | 1,127× | [1,058×, 1,191×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 3,623× | [3,372×, 3,873×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug_bulk` | 1.97× | [1.92×, 2.0×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug_view` | 1.99× | [1.93×, 2.0×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug` | 2.0× | [1.94×, 2.1×] | 0.0015 | 🟢 better |
| `rdflib` | `neo4j` | 6.5× | [6.2×, 6.8×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `ladybug_view` | 1.01× | [0.97×, 1.04×] | 0.8499 | ⚪ no real difference |
| `ladybug_bulk` | `ladybug` | 1.02× | [0.98×, 1.06×] | 0.8477 | ⚪ no real difference |
| `ladybug_bulk` | `neo4j` | 3.3× | [3.1×, 3.5×] | 0.0015 | 🟢 better |
| `ladybug_view` | `ladybug` | 1.01× | [0.98×, 1.05×] | 0.8499 | ⚪ no real difference |
| `ladybug_view` | `neo4j` | 3.3× | [3.1×, 3.4×] | 0.0015 | 🟢 better |
| `ladybug` | `neo4j` | 3.2× | [3.0×, 3.4×] | 0.0015 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `networkx` | 0.00969 | – | 🟢 ÷137 | 🟢 ÷145 | 🟢 ÷148 | 🟢 ÷505 |
| 2 | `ladybug_view` | 1.33 | 🔴 ×137 | – | 🟢 ÷1.06 | 🟢 ÷1.08 | 🟢 ÷3.7 |
| 3 | `ladybug_bulk` | 1.41 | 🔴 ×145 | 🔴 ×1.06 | – | ⚪ ÷1.02 | 🟢 ÷3.5 |
| 4 | `ladybug` | 1.43 | 🔴 ×148 | 🔴 ×1.08 | ⚪ ×1.02 | – | 🟢 ÷3.4 |
| 5 | `neo4j` | 4.89 | 🔴 ×505 | 🔴 ×3.7 | 🔴 ×3.5 | 🔴 ×3.4 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 137× | [123×, 154×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug_bulk` | 145× | [130×, 163×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug` | 148× | [132×, 165×] | 0.0010 | 🟢 better |
| `networkx` | `neo4j` | 505× | [436×, 583×] | 0.0010 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.06× | [1.03×, 1.09×] | 0.0034 | 🟢 better, but inside the margin |
| `ladybug_view` | `ladybug` | 1.08× | [1.04×, 1.11×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_view` | `neo4j` | 3.7× | [3.5×, 3.9×] | 0.0010 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.02× | [0.98×, 1.05×] | 0.3491 | ⚪ no real difference |
| `ladybug_bulk` | `neo4j` | 3.5× | [3.3×, 3.7×] | 0.0010 | 🟢 better |
| `ladybug` | `neo4j` | 3.4× | [3.2×, 3.7×] | 0.0010 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 1.47 | – | 🟢 ÷1.30 | 🟢 ÷1.30 | 🟢 ÷1.31 | 🟢 ÷5.5 | 🟢 ÷90 |
| 2 | `ladybug_bulk` | 1.91 | 🔴 ×1.30 | – | ⚪ ×1.00 | ⚪ ÷1.01 | 🟢 ÷4.3 | 🟢 ÷69 |
| 3 | `ladybug` | 1.91 | 🔴 ×1.30 | ⚪ ×1.00 | – | ⚪ ÷1.01 | 🟢 ÷4.3 | 🟢 ÷69 |
| 4 | `ladybug_view` | 1.93 | 🔴 ×1.31 | ⚪ ×1.01 | ⚪ ×1.01 | – | 🟢 ÷4.2 | 🟢 ÷68 |
| 5 | `neo4j` | 8.14 | 🔴 ×5.5 | 🔴 ×4.3 | 🔴 ×4.3 | 🔴 ×4.2 | – | 🟢 ÷16 |
| 6 | `rdflib` | 132 | 🔴 ×90 | 🔴 ×69 | 🔴 ×69 | 🔴 ×68 | 🔴 ×16 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_bulk` | 1.30× | [1.26×, 1.33×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug` | 1.30× | [1.28×, 1.32×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_view` | 1.31× | [1.30×, 1.33×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 5.5× | [5.3×, 5.8×] | 0.0015 | 🟢 better |
| `networkx` | `rdflib` | 90× | [80×, 105×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.00× | [0.97×, 1.04×] | 1.0000 | ⚪ no real difference |
| `ladybug_bulk` | `ladybug_view` | 1.01× | [0.98×, 1.04×] | 1.0000 | ⚪ no real difference |
| `ladybug_bulk` | `neo4j` | 4.3× | [4.0×, 4.6×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 69× | [61×, 81×] | 0.0015 | 🟢 better |
| `ladybug` | `ladybug_view` | 1.01× | [0.99×, 1.03×] | 1.0000 | ⚪ no real difference |
| `ladybug` | `neo4j` | 4.3× | [4.0×, 4.5×] | 0.0015 | 🟢 better |
| `ladybug` | `rdflib` | 69× | [61×, 80×] | 0.0015 | 🟢 better |
| `ladybug_view` | `neo4j` | 4.2× | [4.0×, 4.4×] | 0.0015 | 🟢 better |
| `ladybug_view` | `rdflib` | 68× | [61×, 80×] | 0.0015 | 🟢 better |
| `neo4j` | `rdflib` | 16× | [14×, 19×] | 0.0015 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 488 | – | 🟡 ÷1.49 | 🟡 ÷2.7 | 🟡 ÷5.2 | 🟡 ÷8.4 | 🟡 ÷10 |
| 2 | `ladybug_bulk` | 728 | 🟡 ×1.49 | – | 🟡 ÷1.84 | 🟡 ÷3.5 | 🟡 ÷5.6 | 🟡 ÷6.9 |
| 3 | `ladybug_view` | 1,341 | 🟡 ×2.7 | 🟡 ×1.84 | – | 🟡 ÷1.91 | 🟡 ÷3.1 | 🟡 ÷3.7 |
| 4 | `ladybug` | 2,563 | 🟡 ×5.2 | 🟡 ×3.5 | 🟡 ×1.91 | – | 🟡 ÷1.60 | 🟡 ÷1.95 |
| 5 | `rdflib` | 4,111 | 🟡 ×8.4 | 🟡 ×5.6 | 🟡 ×3.1 | 🟡 ×1.60 | – | 🟡 ÷1.22 |
| 6 | `neo4j` | 4,999 | 🟡 ×10 | 🟡 ×6.9 | 🟡 ×3.7 | 🟡 ×1.95 | 🟡 ×1.22 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_bulk` | 1.49× | [1.09×, 1.79×] | 1.0000 | 🟡 too close to call |
| `networkx` | `ladybug_view` | 2.7× | [2.1×, 3.5×] | 1.0000 | 🟡 too close to call |
| `networkx` | `ladybug` | 5.2× | [3.8×, 6.3×] | 1.0000 | 🟡 too close to call |
| `networkx` | `rdflib` | 8.4× | [6.2×, 9.9×] | 1.0000 | 🟡 too close to call |
| `networkx` | `neo4j` | 10× | [6.8×, 15×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `ladybug_view` | 1.84× | [1.62×, 2.0×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `ladybug` | 3.5× | [3.5×, 3.5×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `rdflib` | 5.6× | [5.4×, 5.8×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `neo4j` | 6.9× | [6.3×, 8.1×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `ladybug` | 1.91× | [1.73×, 2.2×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `rdflib` | 3.1× | [2.9×, 3.4×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `neo4j` | 3.7× | [3.1×, 5.0×] | 1.0000 | 🟡 too close to call |
| `ladybug` | `rdflib` | 1.60× | [1.54×, 1.66×] | 1.0000 | 🟡 too close to call |
| `ladybug` | `neo4j` | 1.95× | [1.78×, 2.3×] | 1.0000 | 🟡 too close to call |
| `rdflib` | `neo4j` | 1.22× | [1.09×, 1.50×] | 1.0000 | 🟡 too close to call |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 433 | – | 🟡 ÷2.9 | 🟡 ÷4.4 | 🟡 ÷6.9 | 🟡 ÷7.1 | 🟡 ÷8.6 |
| 2 | `ladybug_view` | 1,261 | 🟡 ×2.9 | – | 🟡 ÷1.51 | 🟡 ÷2.4 | 🟡 ÷2.4 | 🟡 ÷3.0 |
| 3 | `ladybug_bulk` | 1,909 | 🟡 ×4.4 | 🟡 ×1.51 | – | 🟡 ÷1.57 | 🟡 ÷1.62 | 🟡 ÷1.96 |
| 4 | `ladybug` | 3,002 | 🟡 ×6.9 | 🟡 ×2.4 | 🟡 ×1.57 | – | ⚪ ÷1.03 | 🟡 ÷1.25 |
| 5 | `rdflib` | 3,084 | 🟡 ×7.1 | 🟡 ×2.4 | 🟡 ×1.62 | ⚪ ×1.03 | – | 🟡 ÷1.21 |
| 6 | `neo4j` | 3,742 | 🟡 ×8.6 | 🟡 ×3.0 | 🟡 ×1.96 | 🟡 ×1.25 | 🟡 ×1.21 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 2.9× | [2.6×, 3.3×] | 1.0000 | 🟡 too close to call |
| `networkx` | `ladybug_bulk` | 4.4× | [4.3×, 4.6×] | 1.0000 | 🟡 too close to call |
| `networkx` | `ladybug` | 6.9× | [6.8×, 7.1×] | 1.0000 | 🟡 too close to call |
| `networkx` | `rdflib` | 7.1× | [6.8×, 7.5×] | 1.0000 | 🟡 too close to call |
| `networkx` | `neo4j` | 8.6× | [7.9×, 9.4×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `ladybug_bulk` | 1.51× | [1.31×, 1.64×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `ladybug` | 2.4× | [2.1×, 2.6×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `rdflib` | 2.4× | [2.3×, 2.6×] | 1.0000 | 🟡 too close to call |
| `ladybug_view` | `neo4j` | 3.0× | [2.6×, 3.3×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `ladybug` | 1.57× | [1.55×, 1.59×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `rdflib` | 1.62× | [1.53×, 1.75×] | 1.0000 | 🟡 too close to call |
| `ladybug_bulk` | `neo4j` | 1.96× | [1.83×, 2.1×] | 1.0000 | 🟡 too close to call |
| `ladybug` | `rdflib` | 1.03× | [0.99×, 1.11×] | 1.0000 | ⚪ no real difference |
| `ladybug` | `neo4j` | 1.25× | [1.15×, 1.32×] | 1.0000 | 🟡 too close to call |
| `rdflib` | `neo4j` | 1.21× | [1.15×, 1.34×] | 1.0000 | 🟡 too close to call |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 0.00124 | – | 🟢 ÷290 | 🟢 ÷316 | 🟢 ÷337 | 🟢 ÷441 | 🟢 ÷2,339 |
| 2 | `ladybug_view` | 0.36 | 🔴 ×290 | – | ⚪ ÷1.09 | 🟢 ÷1.16 | 🟢 ÷1.52 | 🟢 ÷8.1 |
| 3 | `ladybug_bulk` | 0.392 | 🔴 ×316 | ⚪ ×1.09 | – | ⚪ ÷1.07 | 🟢 ÷1.39 | 🟢 ÷7.4 |
| 4 | `ladybug` | 0.418 | 🔴 ×337 | 🔴 ×1.16 | ⚪ ×1.07 | – | 🟢 ÷1.31 | 🟢 ÷6.9 |
| 5 | `rdflib` | 0.546 | 🔴 ×441 | 🔴 ×1.52 | 🔴 ×1.39 | 🔴 ×1.31 | – | 🟢 ÷5.3 |
| 6 | `neo4j` | 2.9 | 🔴 ×2,339 | 🔴 ×8.1 | 🔴 ×7.4 | 🔴 ×6.9 | 🔴 ×5.3 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 290× | [239×, 339×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_bulk` | 316× | [263×, 366×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug` | 337× | [277×, 393×] | 0.0015 | 🟢 better |
| `networkx` | `rdflib` | 441× | [374×, 503×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 2,339× | [1,928×, 2,739×] | 0.0015 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.09× | [1.02×, 1.17×] | 0.0546 | ⚪ no real difference |
| `ladybug_view` | `ladybug` | 1.16× | [1.11×, 1.22×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_view` | `rdflib` | 1.52× | [1.43×, 1.61×] | 0.0015 | 🟢 better |
| `ladybug_view` | `neo4j` | 8.1× | [7.6×, 8.5×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.07× | [1.00×, 1.14×] | 0.0659 | ⚪ no real difference |
| `ladybug_bulk` | `rdflib` | 1.39× | [1.32×, 1.48×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 7.4× | [6.9×, 7.9×] | 0.0015 | 🟢 better |
| `ladybug` | `rdflib` | 1.31× | [1.26×, 1.37×] | 0.0015 | 🟢 better |
| `ladybug` | `neo4j` | 6.9× | [6.6×, 7.3×] | 0.0015 | 🟢 better |
| `rdflib` | `neo4j` | 5.3× | [5.1×, 5.6×] | 0.0015 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 0.00264 | – | 🟢 ÷301 | 🟢 ÷850 | 🟢 ÷859 | 🟢 ÷869 | 🟢 ÷1,240 |
| 2 | `rdflib` | 0.795 | 🔴 ×301 | – | 🟢 ÷2.8 | 🟢 ÷2.8 | 🟢 ÷2.9 | 🟢 ÷4.1 |
| 3 | `ladybug_bulk` | 2.24 | 🔴 ×850 | 🔴 ×2.8 | – | ⚪ ÷1.01 | ⚪ ÷1.02 | 🟢 ÷1.46 |
| 4 | `ladybug_view` | 2.27 | 🔴 ×859 | 🔴 ×2.8 | ⚪ ×1.01 | – | ⚪ ÷1.01 | 🟢 ÷1.44 |
| 5 | `ladybug` | 2.29 | 🔴 ×869 | 🔴 ×2.9 | ⚪ ×1.02 | ⚪ ×1.01 | – | 🟢 ÷1.43 |
| 6 | `neo4j` | 3.27 | 🔴 ×1,240 | 🔴 ×4.1 | 🔴 ×1.46 | 🔴 ×1.44 | 🔴 ×1.43 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `rdflib` | 301× | [271×, 343×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_bulk` | 850× | [765×, 970×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_view` | 859× | [763×, 991×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug` | 869× | [782×, 989×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 1,240× | [1,091×, 1,448×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug_bulk` | 2.8× | [2.8×, 2.9×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug_view` | 2.8× | [2.8×, 3.0×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug` | 2.9× | [2.8×, 3.0×] | 0.0015 | 🟢 better |
| `rdflib` | `neo4j` | 4.1× | [4.0×, 4.3×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `ladybug_view` | 1.01× | [0.97×, 1.05×] | 1.0000 | ⚪ no real difference |
| `ladybug_bulk` | `ladybug` | 1.02× | [0.98×, 1.06×] | 0.8822 | ⚪ no real difference |
| `ladybug_bulk` | `neo4j` | 1.46× | [1.39×, 1.53×] | 0.0015 | 🟢 better |
| `ladybug_view` | `ladybug` | 1.01× | [0.97×, 1.06×] | 1.0000 | ⚪ no real difference |
| `ladybug_view` | `neo4j` | 1.44× | [1.39×, 1.50×] | 0.0015 | 🟢 better |
| `ladybug` | `neo4j` | 1.43× | [1.35×, 1.50×] | 0.0015 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `networkx` | 0.0157 | – | 🟢 ÷115 | 🟢 ÷119 | 🟢 ÷126 | 🟢 ÷219 |
| 2 | `ladybug_view` | 1.81 | 🔴 ×115 | – | 🟢 ÷1.03 | 🟢 ÷1.09 | 🟢 ÷1.90 |
| 3 | `ladybug_bulk` | 1.87 | 🔴 ×119 | 🔴 ×1.03 | – | 🟢 ÷1.06 | 🟢 ÷1.84 |
| 4 | `ladybug` | 1.98 | 🔴 ×126 | 🔴 ×1.09 | 🔴 ×1.06 | – | 🟢 ÷1.73 |
| 5 | `neo4j` | 3.43 | 🔴 ×219 | 🔴 ×1.90 | 🔴 ×1.84 | 🔴 ×1.73 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 115× | [92×, 145×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug_bulk` | 119× | [95×, 151×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug` | 126× | [100×, 160×] | 0.0010 | 🟢 better |
| `networkx` | `neo4j` | 219× | [171×, 282×] | 0.0010 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.03× | [1.01×, 1.05×] | 0.0010 | 🟢 better, but inside the margin |
| `ladybug_view` | `ladybug` | 1.09× | [1.06×, 1.13×] | 0.0010 | 🟢 better, but inside the margin |
| `ladybug_view` | `neo4j` | 1.90× | [1.79×, 2.0×] | 0.0010 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.06× | [1.03×, 1.10×] | 0.0010 | 🟢 better, but inside the margin |
| `ladybug_bulk` | `neo4j` | 1.84× | [1.74×, 1.95×] | 0.0010 | 🟢 better |
| `ladybug` | `neo4j` | 1.73× | [1.64×, 1.84×] | 0.0010 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `ladybug_bulk` | 12 | – | ⚪ ×1.00 | ⚪ ÷1.01 | 🟢 ÷2.1 | 🟢 ÷2.9 | 🟢 ÷113 |
| 2 | `ladybug_view` | 12.1 | ⚪ ×1.00 | – | ⚪ ÷1.01 | 🟢 ÷2.1 | 🟢 ÷2.9 | 🟢 ÷113 |
| 3 | `ladybug` | 12.1 | ⚪ ×1.01 | ⚪ ×1.01 | – | 🟢 ÷2.1 | 🟢 ÷2.9 | 🟢 ÷112 |
| 4 | `networkx` | 25 | 🔴 ×2.1 | 🔴 ×2.1 | 🔴 ×2.1 | – | 🟢 ÷1.40 | 🟢 ÷54 |
| 5 | `neo4j` | 35 | 🔴 ×2.9 | 🔴 ×2.9 | 🔴 ×2.9 | 🔴 ×1.40 | – | 🟢 ÷39 |
| 6 | `rdflib` | 1,361 | 🔴 ×113 | 🔴 ×113 | 🔴 ×112 | 🔴 ×54 | 🔴 ×39 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `ladybug_bulk` | `ladybug_view` | 1.00× | [0.98×, 1.02×] | 0.9177 | ⚪ no real difference |
| `ladybug_bulk` | `ladybug` | 1.01× | [1.00×, 1.02×] | 0.3432 | ⚪ no real difference |
| `ladybug_bulk` | `networkx` | 2.1× | [2.1×, 2.1×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 2.9× | [2.8×, 3.0×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 113× | [108×, 118×] | 0.0015 | 🟢 better |
| `ladybug_view` | `ladybug` | 1.01× | [0.99×, 1.02×] | 0.9177 | ⚪ no real difference |
| `ladybug_view` | `networkx` | 2.1× | [2.0×, 2.1×] | 0.0015 | 🟢 better |
| `ladybug_view` | `neo4j` | 2.9× | [2.8×, 3.0×] | 0.0015 | 🟢 better |
| `ladybug_view` | `rdflib` | 113× | [108×, 118×] | 0.0015 | 🟢 better |
| `ladybug` | `networkx` | 2.1× | [2.0×, 2.1×] | 0.0015 | 🟢 better |
| `ladybug` | `neo4j` | 2.9× | [2.8×, 3.0×] | 0.0015 | 🟢 better |
| `ladybug` | `rdflib` | 112× | [107×, 117×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 1.40× | [1.37×, 1.43×] | 0.0015 | 🟢 better |
| `networkx` | `rdflib` | 54× | [52×, 57×] | 0.0015 | 🟢 better |
| `neo4j` | `rdflib` | 39× | [37×, 41×] | 0.0015 | 🟢 better |

</details>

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
