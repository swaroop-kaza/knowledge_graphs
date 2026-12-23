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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 23.2 | – | 🟢 ÷5.0 | 🟢 ÷5.9 | 🟢 ÷11 | 🟢 ÷19 | 🟢 ÷24 |
| 2 | `ladybug_view` | 116 | 🔴 ×5.0 | – | 🟡 ÷1.19 | 🟢 ÷2.1 | 🟢 ÷3.8 | 🟢 ÷4.7 |
| 3 | `ladybug_bulk` | 137 | 🔴 ×5.9 | 🟡 ×1.19 | – | 🟢 ÷1.77 | 🟢 ÷3.2 | 🟢 ÷4.0 |
| 4 | `ladybug` | 244 | 🔴 ×11 | 🔴 ×2.1 | 🔴 ×1.77 | – | 🟢 ÷1.80 | 🟢 ÷2.2 |
| 5 | `rdflib` | 439 | 🔴 ×19 | 🔴 ×3.8 | 🔴 ×3.2 | 🔴 ×1.80 | – | 🟡 ÷1.25 |
| 6 | `neo4j` | 549 | 🔴 ×24 | 🔴 ×4.7 | 🔴 ×4.0 | 🔴 ×2.2 | 🟡 ×1.25 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 5.0× | [2.4×, 9.8×] | 0.0390 | 🟢 better |
| `networkx` | `ladybug_bulk` | 5.9× | [2.6×, 11×] | 0.0390 | 🟢 better |
| `networkx` | `ladybug` | 11× | [4.6×, 19×] | 0.0390 | 🟢 better |
| `networkx` | `rdflib` | 19× | [8.1×, 36×] | 0.0390 | 🟢 better |
| `networkx` | `neo4j` | 24× | [11×, 42×] | 0.0390 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.19× | [0.81×, 1.72×] | 0.3506 | 🟡 too close to call |
| `ladybug_view` | `ladybug` | 2.1× | [1.43×, 3.1×] | 0.0471 | 🟢 better |
| `ladybug_view` | `rdflib` | 3.8× | [2.6×, 5.3×] | 0.0390 | 🟢 better |
| `ladybug_view` | `neo4j` | 4.7× | [3.1×, 7.1×] | 0.0390 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.77× | [1.73×, 1.82×] | 0.0390 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 3.2× | [2.9×, 3.6×] | 0.0390 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 4.0× | [3.4×, 5.0×] | 0.0390 | 🟢 better |
| `ladybug` | `rdflib` | 1.80× | [1.64×, 2.0×] | 0.0390 | 🟢 better |
| `ladybug` | `neo4j` | 2.2× | [1.90×, 2.8×] | 0.0390 | 🟢 better |
| `rdflib` | `neo4j` | 1.25× | [0.99×, 1.65×] | 0.2660 | 🟡 too close to call |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 18.7 | – | 🟢 ÷6.7 | 🟢 ÷11 | 🟢 ÷15 | 🟢 ÷20 | 🟢 ÷21 |
| 2 | `ladybug_view` | 125 | 🔴 ×6.7 | – | 🟡 ÷1.62 | 🟡 ÷2.3 | 🟢 ÷3.0 | 🟢 ÷3.1 |
| 3 | `ladybug_bulk` | 202 | 🔴 ×11 | 🟡 ×1.62 | – | 🟢 ÷1.40 | 🟢 ÷1.87 | 🟢 ÷1.92 |
| 4 | `ladybug` | 284 | 🔴 ×15 | 🟡 ×2.3 | 🔴 ×1.40 | – | 🟢 ÷1.33 | 🟡 ÷1.37 |
| 5 | `neo4j` | 378 | 🔴 ×20 | 🔴 ×3.0 | 🔴 ×1.87 | 🔴 ×1.33 | – | ⚪ ÷1.03 |
| 6 | `rdflib` | 388 | 🔴 ×21 | 🔴 ×3.1 | 🔴 ×1.92 | 🟡 ×1.37 | ⚪ ×1.03 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 6.7× | [3.0×, 13×] | 0.0390 | 🟢 better |
| `networkx` | `ladybug_bulk` | 11× | [5.9×, 15×] | 0.0390 | 🟢 better |
| `networkx` | `ladybug` | 15× | [8.3×, 21×] | 0.0390 | 🟢 better |
| `networkx` | `neo4j` | 20× | [13×, 26×] | 0.0390 | 🟢 better |
| `networkx` | `rdflib` | 21× | [11×, 32×] | 0.0390 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.62× | [1.10×, 2.3×] | 0.0882 | 🟡 too close to call |
| `ladybug_view` | `ladybug` | 2.3× | [1.55×, 3.3×] | 0.0684 | 🟡 too close to call |
| `ladybug_view` | `neo4j` | 3.0× | [1.92×, 4.6×] | 0.0390 | 🟢 better |
| `ladybug_view` | `rdflib` | 3.1× | [2.2×, 4.2×] | 0.0390 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.40× | [1.35×, 1.47×] | 0.0390 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 1.87× | [1.68×, 2.2×] | 0.0390 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 1.92× | [1.57×, 2.3×] | 0.0390 | 🟢 better |
| `ladybug` | `neo4j` | 1.33× | [1.19×, 1.55×] | 0.0390 | 🟢 better |
| `ladybug` | `rdflib` | 1.37× | [1.08×, 1.65×] | 0.0684 | 🟡 too close to call |
| `neo4j` | `rdflib` | 1.03× | [0.82×, 1.26×] | 0.8321 | ⚪ no real difference |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 0.001 | – | 🟢 ÷325 | 🟢 ÷369 | 🟢 ÷385 | 🟢 ÷548 | 🟢 ÷3,300 |
| 2 | `ladybug_view` | 0.325 | 🔴 ×325 | – | 🟢 ÷1.13 | 🟢 ÷1.18 | 🟢 ÷1.68 | 🟢 ÷10 |
| 3 | `ladybug` | 0.369 | 🔴 ×369 | 🔴 ×1.13 | – | 🟢 ÷1.04 | 🟢 ÷1.49 | 🟢 ÷9.0 |
| 4 | `ladybug_bulk` | 0.385 | 🔴 ×385 | 🔴 ×1.18 | 🔴 ×1.04 | – | 🟢 ÷1.42 | 🟢 ÷8.6 |
| 5 | `rdflib` | 0.548 | 🔴 ×548 | 🔴 ×1.68 | 🔴 ×1.49 | 🔴 ×1.42 | – | 🟢 ÷6.0 |
| 6 | `neo4j` | 3.3 | 🔴 ×3,300 | 🔴 ×10 | 🔴 ×9.0 | 🔴 ×8.6 | 🔴 ×6.0 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 325× | [316×, 334×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug` | 369× | [358×, 380×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_bulk` | 385× | [378×, 392×] | 0.0015 | 🟢 better |
| `networkx` | `rdflib` | 548× | [540×, 558×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 3,300× | [3,192×, 3,418×] | 0.0015 | 🟢 better |
| `ladybug_view` | `ladybug` | 1.13× | [1.08×, 1.19×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_view` | `ladybug_bulk` | 1.18× | [1.15×, 1.22×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_view` | `rdflib` | 1.68× | [1.63×, 1.74×] | 0.0015 | 🟢 better |
| `ladybug_view` | `neo4j` | 10× | [9.7×, 11×] | 0.0015 | 🟢 better |
| `ladybug` | `ladybug_bulk` | 1.04× | [1.01×, 1.08×] | 0.0198 | 🟢 better, but inside the margin |
| `ladybug` | `rdflib` | 1.49× | [1.44×, 1.54×] | 0.0015 | 🟢 better |
| `ladybug` | `neo4j` | 9.0× | [8.6×, 9.3×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 1.42× | [1.39×, 1.46×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 8.6× | [8.3×, 8.9×] | 0.0015 | 🟢 better |
| `rdflib` | `neo4j` | 6.0× | [5.8×, 6.3×] | 0.0015 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 0.00139 | – | 🟢 ÷568 | 🟢 ÷1,148 | 🟢 ÷1,151 | 🟢 ÷1,208 | 🟢 ÷3,369 |
| 2 | `rdflib` | 0.788 | 🔴 ×568 | – | 🟢 ÷2.0 | 🟢 ÷2.0 | 🟢 ÷2.1 | 🟢 ÷5.9 |
| 3 | `ladybug_view` | 1.59 | 🔴 ×1,148 | 🔴 ×2.0 | – | ⚪ ×1.00 | 🟢 ÷1.05 | 🟢 ÷2.9 |
| 4 | `ladybug` | 1.6 | 🔴 ×1,151 | 🔴 ×2.0 | ⚪ ×1.00 | – | 🟢 ÷1.05 | 🟢 ÷2.9 |
| 5 | `ladybug_bulk` | 1.67 | 🔴 ×1,208 | 🔴 ×2.1 | 🔴 ×1.05 | 🔴 ×1.05 | – | 🟢 ÷2.8 |
| 6 | `neo4j` | 4.67 | 🔴 ×3,369 | 🔴 ×5.9 | 🔴 ×2.9 | 🔴 ×2.9 | 🔴 ×2.8 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `rdflib` | 568× | [560×, 577×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_view` | 1,148× | [1,127×, 1,171×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug` | 1,151× | [1,124×, 1,180×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_bulk` | 1,208× | [1,184×, 1,234×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 3,369× | [3,270×, 3,484×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug_view` | 2.0× | [1.99×, 2.0×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug` | 2.0× | [1.98×, 2.1×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug_bulk` | 2.1× | [2.1×, 2.2×] | 0.0015 | 🟢 better |
| `rdflib` | `neo4j` | 5.9× | [5.8×, 6.1×] | 0.0015 | 🟢 better |
| `ladybug_view` | `ladybug` | 1.00× | [0.98×, 1.02×] | 0.8294 | ⚪ no real difference |
| `ladybug_view` | `ladybug_bulk` | 1.05× | [1.04×, 1.07×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_view` | `neo4j` | 2.9× | [2.9×, 3.0×] | 0.0015 | 🟢 better |
| `ladybug` | `ladybug_bulk` | 1.05× | [1.03×, 1.07×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug` | `neo4j` | 2.9× | [2.8×, 3.0×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 2.8× | [2.7×, 2.9×] | 0.0015 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `networkx` | 0.00884 | – | 🟢 ÷159 | 🟢 ÷163 | 🟢 ÷164 | 🟢 ÷484 |
| 2 | `ladybug_view` | 1.4 | 🔴 ×159 | – | 🟢 ÷1.03 | 🟢 ÷1.03 | 🟢 ÷3.0 |
| 3 | `ladybug_bulk` | 1.44 | 🔴 ×163 | 🔴 ×1.03 | – | ⚪ ×1.00 | 🟢 ÷3.0 |
| 4 | `ladybug` | 1.45 | 🔴 ×164 | 🔴 ×1.03 | ⚪ ×1.00 | – | 🟢 ÷3.0 |
| 5 | `neo4j` | 4.28 | 🔴 ×484 | 🔴 ×3.0 | 🔴 ×3.0 | 🔴 ×3.0 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 159× | [146×, 172×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug_bulk` | 163× | [151×, 176×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug` | 164× | [151×, 177×] | 0.0010 | 🟢 better |
| `networkx` | `neo4j` | 484× | [442×, 530×] | 0.0010 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.03× | [1.01×, 1.05×] | 0.0189 | 🟢 better, but inside the margin |
| `ladybug_view` | `ladybug` | 1.03× | [1.01×, 1.05×] | 0.0189 | 🟢 better, but inside the margin |
| `ladybug_view` | `neo4j` | 3.0× | [2.9×, 3.2×] | 0.0010 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.00× | [0.98×, 1.02×] | 0.7502 | ⚪ no real difference |
| `ladybug_bulk` | `neo4j` | 3.0× | [2.9×, 3.1×] | 0.0010 | 🟢 better |
| `ladybug` | `neo4j` | 3.0× | [2.9×, 3.1×] | 0.0010 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 1.47 | – | 🟢 ÷1.36 | 🟢 ÷1.36 | 🟢 ÷1.38 | 🟢 ÷5.3 | 🟢 ÷92 |
| 2 | `ladybug` | 2 | 🔴 ×1.36 | – | ⚪ ×1.00 | ⚪ ÷1.01 | 🟢 ÷3.9 | 🟢 ÷68 |
| 3 | `ladybug_view` | 2.01 | 🔴 ×1.36 | ⚪ ×1.00 | – | ⚪ ÷1.01 | 🟢 ÷3.9 | 🟢 ÷68 |
| 4 | `ladybug_bulk` | 2.03 | 🔴 ×1.38 | ⚪ ×1.01 | ⚪ ×1.01 | – | 🟢 ÷3.9 | 🟢 ÷67 |
| 5 | `neo4j` | 7.82 | 🔴 ×5.3 | 🔴 ×3.9 | 🔴 ×3.9 | 🔴 ×3.9 | – | 🟢 ÷17 |
| 6 | `rdflib` | 136 | 🔴 ×92 | 🔴 ×68 | 🔴 ×68 | 🔴 ×67 | 🔴 ×17 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug` | 1.36× | [1.34×, 1.38×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_view` | 1.36× | [1.35×, 1.38×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_bulk` | 1.38× | [1.37×, 1.39×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 5.3× | [5.2×, 5.4×] | 0.0015 | 🟢 better |
| `networkx` | `rdflib` | 92× | [86×, 100×] | 0.0015 | 🟢 better |
| `ladybug` | `ladybug_view` | 1.00× | [0.98×, 1.02×] | 0.9528 | ⚪ no real difference |
| `ladybug` | `ladybug_bulk` | 1.01× | [0.99×, 1.03×] | 0.3080 | ⚪ no real difference |
| `ladybug` | `neo4j` | 3.9× | [3.8×, 4.0×] | 0.0015 | 🟢 better |
| `ladybug` | `rdflib` | 68× | [63×, 73×] | 0.0015 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.01× | [1.00×, 1.02×] | 0.1971 | ⚪ no real difference |
| `ladybug_view` | `neo4j` | 3.9× | [3.8×, 4.0×] | 0.0015 | 🟢 better |
| `ladybug_view` | `rdflib` | 68× | [63×, 73×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 3.9× | [3.8×, 4.0×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 67× | [62×, 73×] | 0.0015 | 🟢 better |
| `neo4j` | `rdflib` | 17× | [16×, 19×] | 0.0015 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 445 | – | 🟢 ÷1.67 | 🟢 ÷2.9 | 🟢 ÷6.0 | 🟢 ÷9.0 | 🟢 ÷10 |
| 2 | `ladybug_bulk` | 745 | 🔴 ×1.67 | – | 🟢 ÷1.74 | 🟢 ÷3.6 | 🟢 ÷5.4 | 🟢 ÷6.1 |
| 3 | `ladybug_view` | 1,297 | 🔴 ×2.9 | 🔴 ×1.74 | – | 🟢 ÷2.0 | 🟢 ÷3.1 | 🟢 ÷3.5 |
| 4 | `ladybug` | 2,657 | 🔴 ×6.0 | 🔴 ×3.6 | 🔴 ×2.0 | – | 🟢 ÷1.50 | 🟢 ÷1.72 |
| 5 | `rdflib` | 3,987 | 🔴 ×9.0 | 🔴 ×5.4 | 🔴 ×3.1 | 🔴 ×1.50 | – | 🟢 ÷1.15 |
| 6 | `neo4j` | 4,574 | 🔴 ×10 | 🔴 ×6.1 | 🔴 ×3.5 | 🔴 ×1.72 | 🔴 ×1.15 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_bulk` | 1.67× | [1.48×, 1.84×] | 0.0390 | 🟢 better |
| `networkx` | `ladybug_view` | 2.9× | [2.6×, 3.3×] | 0.0390 | 🟢 better |
| `networkx` | `ladybug` | 6.0× | [5.3×, 6.5×] | 0.0390 | 🟢 better |
| `networkx` | `rdflib` | 9.0× | [8.1×, 9.8×] | 0.0390 | 🟢 better |
| `networkx` | `neo4j` | 10× | [9.1×, 11×] | 0.0390 | 🟢 better |
| `ladybug_bulk` | `ladybug_view` | 1.74× | [1.65×, 1.84×] | 0.0390 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 3.6× | [3.5×, 3.6×] | 0.0390 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 5.4× | [5.2×, 5.5×] | 0.0390 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 6.1× | [6.1×, 6.2×] | 0.0390 | 🟢 better |
| `ladybug_view` | `ladybug` | 2.0× | [1.93×, 2.2×] | 0.0390 | 🟢 better |
| `ladybug_view` | `rdflib` | 3.1× | [2.9×, 3.3×] | 0.0390 | 🟢 better |
| `ladybug_view` | `neo4j` | 3.5× | [3.3×, 3.7×] | 0.0390 | 🟢 better |
| `ladybug` | `rdflib` | 1.50× | [1.46×, 1.54×] | 0.0390 | 🟢 better |
| `ladybug` | `neo4j` | 1.72× | [1.69×, 1.75×] | 0.0390 | 🟢 better |
| `rdflib` | `neo4j` | 1.15× | [1.11×, 1.19×] | 0.0390 | 🟢 better, but inside the margin |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 358 | – | 🟢 ÷3.6 | 🟢 ÷5.5 | 🟢 ÷8.9 | 🟢 ÷9.4 | 🟢 ÷10 |
| 2 | `ladybug_view` | 1,272 | 🔴 ×3.6 | – | 🟢 ÷1.54 | 🟢 ÷2.5 | 🟢 ÷2.6 | 🟢 ÷3.0 |
| 3 | `ladybug_bulk` | 1,960 | 🔴 ×5.5 | 🔴 ×1.54 | – | 🟢 ÷1.63 | 🟢 ÷1.71 | 🟢 ÷1.91 |
| 4 | `ladybug` | 3,190 | 🔴 ×8.9 | 🔴 ×2.5 | 🔴 ×1.63 | – | ⚪ ÷1.05 | 🟢 ÷1.18 |
| 5 | `rdflib` | 3,354 | 🔴 ×9.4 | 🔴 ×2.6 | 🔴 ×1.71 | ⚪ ×1.05 | – | 🟢 ÷1.12 |
| 6 | `neo4j` | 3,752 | 🔴 ×10 | 🔴 ×3.0 | 🔴 ×1.91 | 🔴 ×1.18 | 🔴 ×1.12 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 3.6× | [2.4×, 5.4×] | 0.0390 | 🟢 better |
| `networkx` | `ladybug_bulk` | 5.5× | [3.9×, 8.0×] | 0.0390 | 🟢 better |
| `networkx` | `ladybug` | 8.9× | [6.3×, 13×] | 0.0390 | 🟢 better |
| `networkx` | `rdflib` | 9.4× | [6.8×, 13×] | 0.0390 | 🟢 better |
| `networkx` | `neo4j` | 10× | [7.4×, 15×] | 0.0390 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.54× | [1.46×, 1.63×] | 0.0390 | 🟢 better |
| `ladybug_view` | `ladybug` | 2.5× | [2.4×, 2.7×] | 0.0390 | 🟢 better |
| `ladybug_view` | `rdflib` | 2.6× | [2.5×, 2.8×] | 0.0390 | 🟢 better |
| `ladybug_view` | `neo4j` | 3.0× | [2.8×, 3.1×] | 0.0390 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.63× | [1.61×, 1.64×] | 0.0390 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 1.71× | [1.64×, 1.79×] | 0.0390 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 1.91× | [1.89×, 1.94×] | 0.0390 | 🟢 better |
| `ladybug` | `rdflib` | 1.05× | [1.00×, 1.11×] | 0.0822 | ⚪ no real difference |
| `ladybug` | `neo4j` | 1.18× | [1.15×, 1.21×] | 0.0390 | 🟢 better, but inside the margin |
| `rdflib` | `neo4j` | 1.12× | [1.07×, 1.17×] | 0.0390 | 🟢 better, but inside the margin |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 0.00135 | – | 🟢 ÷235 | 🟢 ÷270 | 🟢 ÷299 | 🟢 ÷433 | 🟢 ÷1,383 |
| 2 | `ladybug_view` | 0.317 | 🔴 ×235 | – | 🟢 ÷1.15 | 🟢 ÷1.27 | 🟢 ÷1.84 | 🟢 ÷5.9 |
| 3 | `ladybug_bulk` | 0.364 | 🔴 ×270 | 🔴 ×1.15 | – | 🟢 ÷1.11 | 🟢 ÷1.60 | 🟢 ÷5.1 |
| 4 | `ladybug` | 0.403 | 🔴 ×299 | 🔴 ×1.27 | 🔴 ×1.11 | – | 🟢 ÷1.45 | 🟢 ÷4.6 |
| 5 | `rdflib` | 0.583 | 🔴 ×433 | 🔴 ×1.84 | 🔴 ×1.60 | 🔴 ×1.45 | – | 🟢 ÷3.2 |
| 6 | `neo4j` | 1.86 | 🔴 ×1,383 | 🔴 ×5.9 | 🔴 ×5.1 | 🔴 ×4.6 | 🔴 ×3.2 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 235× | [219×, 252×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_bulk` | 270× | [249×, 292×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug` | 299× | [278×, 320×] | 0.0015 | 🟢 better |
| `networkx` | `rdflib` | 433× | [399×, 467×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 1,383× | [1,280×, 1,486×] | 0.0015 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.15× | [1.11×, 1.19×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_view` | `ladybug` | 1.27× | [1.22×, 1.32×] | 0.0015 | 🟢 better |
| `ladybug_view` | `rdflib` | 1.84× | [1.78×, 1.90×] | 0.0015 | 🟢 better |
| `ladybug_view` | `neo4j` | 5.9× | [5.7×, 6.1×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.11× | [1.07×, 1.15×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_bulk` | `rdflib` | 1.60× | [1.55×, 1.66×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 5.1× | [5.0×, 5.3×] | 0.0015 | 🟢 better |
| `ladybug` | `rdflib` | 1.45× | [1.39×, 1.51×] | 0.0015 | 🟢 better |
| `ladybug` | `neo4j` | 4.6× | [4.5×, 4.8×] | 0.0015 | 🟢 better |
| `rdflib` | `neo4j` | 3.2× | [3.1×, 3.3×] | 0.0015 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 0.00255 | – | 🟢 ÷323 | 🟢 ÷810 | 🟢 ÷863 | 🟢 ÷878 | 🟢 ÷956 |
| 2 | `rdflib` | 0.822 | 🔴 ×323 | – | 🟢 ÷2.5 | 🟢 ÷2.7 | 🟢 ÷2.7 | 🟢 ÷3.0 |
| 3 | `neo4j` | 2.07 | 🔴 ×810 | 🔴 ×2.5 | – | 🟢 ÷1.07 | 🟢 ÷1.08 | 🟢 ÷1.18 |
| 4 | `ladybug_view` | 2.2 | 🔴 ×863 | 🔴 ×2.7 | 🔴 ×1.07 | – | ⚪ ÷1.02 | 🟢 ÷1.11 |
| 5 | `ladybug_bulk` | 2.24 | 🔴 ×878 | 🔴 ×2.7 | 🔴 ×1.08 | ⚪ ×1.02 | – | 🟢 ÷1.09 |
| 6 | `ladybug` | 2.44 | 🔴 ×956 | 🔴 ×3.0 | 🔴 ×1.18 | 🔴 ×1.11 | 🔴 ×1.09 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `rdflib` | 323× | [312×, 335×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 810× | [772×, 855×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_view` | 863× | [834×, 897×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_bulk` | 878× | [850×, 912×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug` | 956× | [923×, 995×] | 0.0015 | 🟢 better |
| `rdflib` | `neo4j` | 2.5× | [2.4×, 2.6×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug_view` | 2.7× | [2.6×, 2.7×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug_bulk` | 2.7× | [2.7×, 2.8×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug` | 3.0× | [2.9×, 3.0×] | 0.0015 | 🟢 better |
| `neo4j` | `ladybug_view` | 1.07× | [1.03×, 1.10×] | 0.0015 | 🟢 better, but inside the margin |
| `neo4j` | `ladybug_bulk` | 1.08× | [1.05×, 1.12×] | 0.0015 | 🟢 better, but inside the margin |
| `neo4j` | `ladybug` | 1.18× | [1.14×, 1.22×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_view` | `ladybug_bulk` | 1.02× | [0.99×, 1.04×] | 0.1758 | ⚪ no real difference |
| `ladybug_view` | `ladybug` | 1.11× | [1.08×, 1.13×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_bulk` | `ladybug` | 1.09× | [1.06×, 1.12×] | 0.0015 | 🟢 better, but inside the margin |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `networkx` | 0.0157 | – | 🟢 ÷114 | 🟢 ÷118 | 🟢 ÷125 | 🟢 ÷216 |
| 2 | `ladybug_view` | 1.79 | 🔴 ×114 | – | 🟢 ÷1.03 | 🟢 ÷1.09 | 🟢 ÷1.89 |
| 3 | `ladybug_bulk` | 1.85 | 🔴 ×118 | 🔴 ×1.03 | – | 🟢 ÷1.06 | 🟢 ÷1.83 |
| 4 | `ladybug` | 1.95 | 🔴 ×125 | 🔴 ×1.09 | 🔴 ×1.06 | – | 🟢 ÷1.73 |
| 5 | `neo4j` | 3.38 | 🔴 ×216 | 🔴 ×1.89 | 🔴 ×1.83 | 🔴 ×1.73 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 114× | [102×, 127×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug_bulk` | 118× | [105×, 131×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug` | 125× | [112×, 139×] | 0.0010 | 🟢 better |
| `networkx` | `neo4j` | 216× | [183×, 256×] | 0.0010 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.03× | [1.01×, 1.05×] | 0.0010 | 🟢 better, but inside the margin |
| `ladybug_view` | `ladybug` | 1.09× | [1.07×, 1.11×] | 0.0010 | 🟢 better, but inside the margin |
| `ladybug_view` | `neo4j` | 1.89× | [1.70×, 2.1×] | 0.0010 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.06× | [1.04×, 1.08×] | 0.0010 | 🟢 better, but inside the margin |
| `ladybug_bulk` | `neo4j` | 1.83× | [1.65×, 2.0×] | 0.0010 | 🟢 better |
| `ladybug` | `neo4j` | 1.73× | [1.55×, 1.95×] | 0.0010 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `ladybug_bulk` | 12.5 | – | 🟢 ÷1.01 | 🟢 ÷1.02 | 🟢 ÷2.1 | 🟢 ÷3.0 | 🟢 ÷111 |
| 2 | `ladybug_view` | 12.7 | 🔴 ×1.01 | – | ⚪ ×1.00 | 🟢 ÷2.1 | 🟢 ÷3.0 | 🟢 ÷110 |
| 3 | `ladybug` | 12.7 | 🔴 ×1.02 | ⚪ ×1.00 | – | 🟢 ÷2.1 | 🟢 ÷3.0 | 🟢 ÷109 |
| 4 | `networkx` | 26.8 | 🔴 ×2.1 | 🔴 ×2.1 | 🔴 ×2.1 | – | 🟢 ÷1.40 | 🟢 ÷52 |
| 5 | `neo4j` | 37.6 | 🔴 ×3.0 | 🔴 ×3.0 | 🔴 ×3.0 | 🔴 ×1.40 | – | 🟢 ÷37 |
| 6 | `rdflib` | 1,388 | 🔴 ×111 | 🔴 ×110 | 🔴 ×109 | 🔴 ×52 | 🔴 ×37 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `ladybug_bulk` | `ladybug_view` | 1.01× | [1.00×, 1.02×] | 0.0190 | 🟢 better, but inside the margin |
| `ladybug_bulk` | `ladybug` | 1.02× | [1.01×, 1.03×] | 0.0030 | 🟢 better, but inside the margin |
| `ladybug_bulk` | `networkx` | 2.1× | [2.1×, 2.2×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 3.0× | [2.9×, 3.1×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 111× | [108×, 114×] | 0.0015 | 🟢 better |
| `ladybug_view` | `ladybug` | 1.00× | [1.00×, 1.01×] | 0.3909 | ⚪ no real difference |
| `ladybug_view` | `networkx` | 2.1× | [2.1×, 2.1×] | 0.0015 | 🟢 better |
| `ladybug_view` | `neo4j` | 3.0× | [2.9×, 3.1×] | 0.0015 | 🟢 better |
| `ladybug_view` | `rdflib` | 110× | [107×, 112×] | 0.0015 | 🟢 better |
| `ladybug` | `networkx` | 2.1× | [2.1×, 2.1×] | 0.0015 | 🟢 better |
| `ladybug` | `neo4j` | 3.0× | [2.9×, 3.1×] | 0.0015 | 🟢 better |
| `ladybug` | `rdflib` | 109× | [106×, 112×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 1.40× | [1.36×, 1.45×] | 0.0015 | 🟢 better |
| `networkx` | `rdflib` | 52× | [50×, 53×] | 0.0015 | 🟢 better |
| `neo4j` | `rdflib` | 37× | [35×, 38×] | 0.0015 | 🟢 better |

</details>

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
