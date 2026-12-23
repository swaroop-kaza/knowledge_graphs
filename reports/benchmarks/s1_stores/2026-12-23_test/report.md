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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 23.6 | – | 🟢 ÷5.0 | 🟢 ÷6.0 | 🟢 ÷19 | 🟢 ÷24 | 🟢 ÷1,018 |
| 2 | `ladybug_view` | 117 | 🔴 ×5.0 | – | 🟡 ÷1.21 | 🟢 ÷3.8 | 🟢 ÷4.9 | 🟢 ÷205 |
| 3 | `ladybug_bulk` | 142 | 🔴 ×6.0 | 🟡 ×1.21 | – | 🟢 ÷3.2 | 🟢 ÷4.1 | 🟢 ÷169 |
| 4 | `rdflib` | 447 | 🔴 ×19 | 🔴 ×3.8 | 🔴 ×3.2 | – | 🟡 ÷1.29 | 🟢 ÷54 |
| 5 | `neo4j` | 577 | 🔴 ×24 | 🔴 ×4.9 | 🔴 ×4.1 | 🟡 ×1.29 | – | 🟢 ÷42 |
| 6 | `ladybug` | 23,976 | 🔴 ×1,018 | 🔴 ×205 | 🔴 ×169 | 🔴 ×54 | 🔴 ×42 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 5.0× | [2.4×, 9.8×] | 0.0390 | 🟢 better |
| `networkx` | `ladybug_bulk` | 6.0× | [2.7×, 11×] | 0.0390 | 🟢 better |
| `networkx` | `rdflib` | 19× | [8.2×, 36×] | 0.0390 | 🟢 better |
| `networkx` | `neo4j` | 24× | [12×, 43×] | 0.0390 | 🟢 better |
| `networkx` | `ladybug` | 1,018× | [449×, 1,859×] | 0.0390 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.21× | [0.81×, 1.75×] | 0.3358 | 🟡 too close to call |
| `ladybug_view` | `rdflib` | 3.8× | [2.6×, 5.4×] | 0.0390 | 🟢 better |
| `ladybug_view` | `neo4j` | 4.9× | [3.3×, 7.1×] | 0.0390 | 🟢 better |
| `ladybug_view` | `ladybug` | 205× | [141×, 286×] | 0.0390 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 3.2× | [2.9×, 3.6×] | 0.0390 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 4.1× | [3.5×, 5.0×] | 0.0390 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 169× | [156×, 182×] | 0.0390 | 🟢 better |
| `rdflib` | `neo4j` | 1.29× | [1.02×, 1.70×] | 0.1844 | 🟡 too close to call |
| `rdflib` | `ladybug` | 54× | [47×, 60×] | 0.0390 | 🟢 better |
| `neo4j` | `ladybug` | 42× | [32×, 51×] | 0.0390 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 17.7 | – | 🟢 ÷6.5 | 🟢 ÷24 | 🟢 ÷26 | 🟢 ÷1,166 | 🟢 ÷1,693 |
| 2 | `ladybug_view` | 115 | 🔴 ×6.5 | – | 🟢 ÷3.7 | 🟢 ÷4.1 | 🟢 ÷180 | 🟢 ÷261 |
| 3 | `rdflib` | 425 | 🔴 ×24 | 🔴 ×3.7 | – | 🟡 ÷1.10 | 🟢 ÷49 | 🟢 ÷71 |
| 4 | `neo4j` | 467 | 🔴 ×26 | 🔴 ×4.1 | 🟡 ×1.10 | – | 🟢 ÷44 | 🟢 ÷64 |
| 5 | `ladybug` | 20,660 | 🔴 ×1,166 | 🔴 ×180 | 🔴 ×49 | 🔴 ×44 | – | 🟢 ÷1.45 |
| 6 | `ladybug_bulk` | 30,000 | 🔴 ×1,693 | 🔴 ×261 | 🔴 ×71 | 🔴 ×64 | 🔴 ×1.45 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 6.5× | [2.8×, 13×] | 0.0390 | 🟢 better |
| `networkx` | `rdflib` | 24× | [13×, 37×] | 0.0390 | 🟢 better |
| `networkx` | `neo4j` | 26× | [13×, 39×] | 0.0390 | 🟢 better |
| `networkx` | `ladybug` | 1,166× | [651×, 1,609×] | 0.0390 | 🟢 better |
| `networkx` | `ladybug_bulk` | 1,693× | [934×, 2,316×] | 0.0390 | 🟢 better |
| `ladybug_view` | `rdflib` | 3.7× | [2.6×, 5.1×] | 0.0390 | 🟢 better |
| `ladybug_view` | `neo4j` | 4.1× | [2.5×, 6.2×] | 0.0390 | 🟢 better |
| `ladybug_view` | `ladybug` | 180× | [120×, 262×] | 0.0390 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 261× | [176×, 386×] | 0.0390 | 🟢 better |
| `rdflib` | `neo4j` | 1.10× | [0.88×, 1.44×] | 0.5707 | 🟡 too close to call |
| `rdflib` | `ladybug` | 49× | [41×, 60×] | 0.0390 | 🟢 better |
| `rdflib` | `ladybug_bulk` | 71× | [60×, 87×] | 0.0390 | 🟢 better |
| `neo4j` | `ladybug` | 44× | [39×, 50×] | 0.0390 | 🟢 better |
| `neo4j` | `ladybug_bulk` | 64× | [56×, 72×] | 0.0390 | 🟢 better |
| `ladybug` | `ladybug_bulk` | 1.45× | [1.40×, 1.51×] | 0.0390 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 0.001 | – | 🟢 ÷310 | 🟢 ÷378 | 🟢 ÷381 | 🟢 ÷582 | 🟢 ÷5,196 |
| 2 | `ladybug_view` | 0.31 | 🔴 ×310 | – | 🟢 ÷1.22 | 🟢 ÷1.23 | 🟢 ÷1.88 | 🟢 ÷17 |
| 3 | `ladybug_bulk` | 0.378 | 🔴 ×378 | 🔴 ×1.22 | – | ⚪ ÷1.01 | 🟢 ÷1.54 | 🟢 ÷14 |
| 4 | `ladybug` | 0.381 | 🔴 ×381 | 🔴 ×1.23 | ⚪ ×1.01 | – | 🟢 ÷1.53 | 🟢 ÷14 |
| 5 | `rdflib` | 0.582 | 🔴 ×582 | 🔴 ×1.88 | 🔴 ×1.54 | 🔴 ×1.53 | – | 🟢 ÷8.9 |
| 6 | `neo4j` | 5.2 | 🔴 ×5,196 | 🔴 ×17 | 🔴 ×14 | 🔴 ×14 | 🔴 ×8.9 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 310× | [303×, 317×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_bulk` | 378× | [372×, 385×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug` | 381× | [370×, 393×] | 0.0015 | 🟢 better |
| `networkx` | `rdflib` | 582× | [570×, 596×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 5,196× | [4,602×, 5,923×] | 0.0015 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.22× | [1.19×, 1.25×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_view` | `ladybug` | 1.23× | [1.19×, 1.27×] | 0.0015 | 🟢 better |
| `ladybug_view` | `rdflib` | 1.88× | [1.82×, 1.94×] | 0.0015 | 🟢 better |
| `ladybug_view` | `neo4j` | 17× | [15×, 19×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.01× | [0.98×, 1.04×] | 0.6261 | ⚪ no real difference |
| `ladybug_bulk` | `rdflib` | 1.54× | [1.50×, 1.59×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 14× | [12×, 16×] | 0.0015 | 🟢 better |
| `ladybug` | `rdflib` | 1.53× | [1.47×, 1.58×] | 0.0015 | 🟢 better |
| `ladybug` | `neo4j` | 14× | [12×, 15×] | 0.0015 | 🟢 better |
| `rdflib` | `neo4j` | 8.9× | [7.9×, 10×] | 0.0015 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `networkx` | 0.0014 | – | 🟢 ÷626 | 🟢 ÷1,106 | 🟢 ÷1,211 | 🟢 ÷1,350 | 🟢 ÷3,697 |
| 2 | `rdflib` | 0.878 | 🔴 ×626 | – | 🟢 ÷1.77 | 🟢 ÷1.93 | 🟢 ÷2.2 | 🟢 ÷5.9 |
| 3 | `ladybug_view` | 1.55 | 🔴 ×1,106 | 🔴 ×1.77 | – | 🟢 ÷1.09 | 🟢 ÷1.22 | 🟢 ÷3.3 |
| 4 | `ladybug_bulk` | 1.7 | 🔴 ×1,211 | 🔴 ×1.93 | 🔴 ×1.09 | – | 🟢 ÷1.11 | 🟢 ÷3.1 |
| 5 | `ladybug` | 1.89 | 🔴 ×1,350 | 🔴 ×2.2 | 🔴 ×1.22 | 🔴 ×1.11 | – | 🟢 ÷2.7 |
| 6 | `neo4j` | 5.18 | 🔴 ×3,697 | 🔴 ×5.9 | 🔴 ×3.3 | 🔴 ×3.1 | 🔴 ×2.7 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `rdflib` | 626× | [615×, 638×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_view` | 1,106× | [1,086×, 1,126×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_bulk` | 1,211× | [1,181×, 1,245×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug` | 1,350× | [1,282×, 1,423×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 3,697× | [3,409×, 4,059×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug_view` | 1.77× | [1.73×, 1.80×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug_bulk` | 1.93× | [1.89×, 1.99×] | 0.0015 | 🟢 better |
| `rdflib` | `ladybug` | 2.2× | [2.0×, 2.3×] | 0.0015 | 🟢 better |
| `rdflib` | `neo4j` | 5.9× | [5.4×, 6.5×] | 0.0015 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.09× | [1.07×, 1.12×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_view` | `ladybug` | 1.22× | [1.16×, 1.29×] | 0.0015 | 🟢 better |
| `ladybug_view` | `neo4j` | 3.3× | [3.1×, 3.7×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.11× | [1.05×, 1.18×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_bulk` | `neo4j` | 3.1× | [2.8×, 3.3×] | 0.0015 | 🟢 better |
| `ladybug` | `neo4j` | 2.7× | [2.5×, 3.0×] | 0.0015 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `networkx` | 0.0089 | – | 🟢 ÷150 | 🟢 ÷163 | 🟢 ÷167 | 🟢 ÷541 |
| 2 | `ladybug_view` | 1.33 | 🔴 ×150 | – | 🟢 ÷1.09 | 🟢 ÷1.11 | 🟢 ÷3.6 |
| 3 | `ladybug_bulk` | 1.45 | 🔴 ×163 | 🔴 ×1.09 | – | 🟢 ÷1.02 | 🟢 ÷3.3 |
| 4 | `ladybug` | 1.48 | 🔴 ×167 | 🔴 ×1.11 | 🔴 ×1.02 | – | 🟢 ÷3.2 |
| 5 | `neo4j` | 4.82 | 🔴 ×541 | 🔴 ×3.6 | 🔴 ×3.3 | 🔴 ×3.2 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 150× | [139×, 162×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug_bulk` | 163× | [150×, 176×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug` | 167× | [154×, 180×] | 0.0010 | 🟢 better |
| `networkx` | `neo4j` | 541× | [491×, 596×] | 0.0010 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.09× | [1.07×, 1.10×] | 0.0010 | 🟢 better, but inside the margin |
| `ladybug_view` | `ladybug` | 1.11× | [1.09×, 1.13×] | 0.0010 | 🟢 better, but inside the margin |
| `ladybug_view` | `neo4j` | 3.6× | [3.4×, 3.8×] | 0.0010 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.02× | [1.01×, 1.04×] | 0.0124 | 🟢 better, but inside the margin |
| `ladybug_bulk` | `neo4j` | 3.3× | [3.1×, 3.5×] | 0.0010 | 🟢 better |
| `ladybug` | `neo4j` | 3.2× | [3.1×, 3.5×] | 0.0010 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 | vs 6 |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `ladybug_bulk` | 1.41 | – | 🟢 ÷1.06 | 🟢 ÷1.34 | 🟢 ÷1.56 | 🟢 ÷4.2 | 🟢 ÷99 |
| 2 | `networkx` | 1.49 | 🔴 ×1.06 | – | 🟢 ÷1.26 | 🟢 ÷1.47 | 🟢 ÷3.9 | 🟢 ÷94 |
| 3 | `ladybug_view` | 1.88 | 🔴 ×1.34 | 🔴 ×1.26 | – | 🟢 ÷1.17 | 🟢 ÷3.1 | 🟢 ÷74 |
| 4 | `ladybug` | 2.2 | 🔴 ×1.56 | 🔴 ×1.47 | 🔴 ×1.17 | – | 🟢 ÷2.7 | 🟢 ÷64 |
| 5 | `neo4j` | 5.87 | 🔴 ×4.2 | 🔴 ×3.9 | 🔴 ×3.1 | 🔴 ×2.7 | – | 🟢 ÷24 |
| 6 | `rdflib` | 140 | 🔴 ×99 | 🔴 ×94 | 🔴 ×74 | 🔴 ×64 | 🔴 ×24 | – |

<details><summary>The tests behind it: 15 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `ladybug_bulk` | `networkx` | 1.06× | [1.05×, 1.07×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_bulk` | `ladybug_view` | 1.34× | [1.31×, 1.36×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `ladybug` | 1.56× | [1.52×, 1.61×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 4.2× | [4.1×, 4.3×] | 0.0015 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 99× | [92×, 108×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug_view` | 1.26× | [1.24×, 1.27×] | 0.0015 | 🟢 better |
| `networkx` | `ladybug` | 1.47× | [1.44×, 1.51×] | 0.0015 | 🟢 better |
| `networkx` | `neo4j` | 3.9× | [3.8×, 4.0×] | 0.0015 | 🟢 better |
| `networkx` | `rdflib` | 94× | [87×, 101×] | 0.0015 | 🟢 better |
| `ladybug_view` | `ladybug` | 1.17× | [1.15×, 1.20×] | 0.0015 | 🟢 better, but inside the margin |
| `ladybug_view` | `neo4j` | 3.1× | [3.0×, 3.2×] | 0.0015 | 🟢 better |
| `ladybug_view` | `rdflib` | 74× | [69×, 81×] | 0.0015 | 🟢 better |
| `ladybug` | `neo4j` | 2.7× | [2.6×, 2.8×] | 0.0015 | 🟢 better |
| `ladybug` | `rdflib` | 64× | [59×, 69×] | 0.0015 | 🟢 better |
| `neo4j` | `rdflib` | 24× | [22×, 26×] | 0.0015 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `networkx` | 452 | – | 🟢 ÷1.73 | 🟢 ÷2.8 | 🟢 ÷8.7 | 🟢 ÷10.0 |
| 2 | `ladybug_bulk` | 781 | 🔴 ×1.73 | – | 🟢 ÷1.63 | 🟢 ÷5.1 | 🟢 ÷5.8 |
| 3 | `ladybug_view` | 1,273 | 🔴 ×2.8 | 🔴 ×1.63 | – | 🟢 ÷3.1 | 🟢 ÷3.5 |
| 4 | `rdflib` | 3,952 | 🔴 ×8.7 | 🔴 ×5.1 | 🔴 ×3.1 | – | 🟢 ÷1.14 |
| 5 | `neo4j` | 4,506 | 🔴 ×10.0 | 🔴 ×5.8 | 🔴 ×3.5 | 🔴 ×1.14 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_bulk` | 1.73× | [1.54×, 1.90×] | 0.0260 | 🟢 better |
| `networkx` | `ladybug_view` | 2.8× | [2.5×, 3.2×] | 0.0260 | 🟢 better |
| `networkx` | `rdflib` | 8.7× | [7.9×, 9.6×] | 0.0260 | 🟢 better |
| `networkx` | `neo4j` | 10.0× | [8.8×, 11×] | 0.0260 | 🟢 better |
| `ladybug_bulk` | `ladybug_view` | 1.63× | [1.51×, 1.75×] | 0.0260 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 5.1× | [4.9×, 5.2×] | 0.0260 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 5.8× | [5.6×, 5.9×] | 0.0260 | 🟢 better |
| `ladybug_view` | `rdflib` | 3.1× | [2.9×, 3.3×] | 0.0260 | 🟢 better |
| `ladybug_view` | `neo4j` | 3.5× | [3.3×, 3.8×] | 0.0260 | 🟢 better |
| `rdflib` | `neo4j` | 1.14× | [1.09×, 1.19×] | 0.0260 | 🟢 better, but inside the margin |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `networkx` | 437 | – | 🟢 ÷2.9 | 🟢 ÷7.4 | 🟢 ÷8.6 | 🟢 ÷69 |
| 2 | `ladybug_view` | 1,252 | 🔴 ×2.9 | – | 🟢 ÷2.6 | 🟢 ÷3.0 | 🟢 ÷24 |
| 3 | `rdflib` | 3,238 | 🔴 ×7.4 | 🔴 ×2.6 | – | 🟢 ÷1.16 | 🟢 ÷9.3 |
| 4 | `neo4j` | 3,744 | 🔴 ×8.6 | 🔴 ×3.0 | 🔴 ×1.16 | – | 🟢 ÷8.0 |
| 5 | `ladybug_bulk` | 30,000 | 🔴 ×69 | 🔴 ×24 | 🔴 ×9.3 | 🔴 ×8.0 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 2.9× | [2.7×, 3.0×] | 0.0260 | 🟢 better |
| `networkx` | `rdflib` | 7.4× | [7.2×, 7.6×] | 0.0260 | 🟢 better |
| `networkx` | `neo4j` | 8.6× | [8.3×, 8.9×] | 0.0260 | 🟢 better |
| `networkx` | `ladybug_bulk` | 69× | [67×, 70×] | 0.0260 | 🟢 better |
| `ladybug_view` | `rdflib` | 2.6× | [2.4×, 2.8×] | 0.0260 | 🟢 better |
| `ladybug_view` | `neo4j` | 3.0× | [2.8×, 3.2×] | 0.0260 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 24× | [23×, 25×] | 0.0260 | 🟢 better |
| `rdflib` | `neo4j` | 1.16× | [1.11×, 1.21×] | 0.0260 | 🟢 better, but inside the margin |
| `rdflib` | `ladybug_bulk` | 9.3× | [9.0×, 9.6×] | 0.0260 | 🟢 better |
| `neo4j` | `ladybug_bulk` | 8.0× | [7.9×, 8.1×] | 0.0260 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `networkx` | 0.00102 | – | 🟢 ÷313 | 🟢 ÷373 | 🟢 ÷571 | 🟢 ÷1,657 |
| 2 | `ladybug_view` | 0.318 | 🔴 ×313 | – | 🟢 ÷1.19 | 🟢 ÷1.82 | 🟢 ÷5.3 |
| 3 | `ladybug_bulk` | 0.379 | 🔴 ×373 | 🔴 ×1.19 | – | 🟢 ÷1.53 | 🟢 ÷4.4 |
| 4 | `rdflib` | 0.58 | 🔴 ×571 | 🔴 ×1.82 | 🔴 ×1.53 | – | 🟢 ÷2.9 |
| 5 | `neo4j` | 1.68 | 🔴 ×1,657 | 🔴 ×5.3 | 🔴 ×4.4 | 🔴 ×2.9 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 313× | [305×, 321×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug_bulk` | 373× | [366×, 381×] | 0.0010 | 🟢 better |
| `networkx` | `rdflib` | 571× | [559×, 584×] | 0.0010 | 🟢 better |
| `networkx` | `neo4j` | 1,657× | [1,623×, 1,695×] | 0.0010 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.19× | [1.16×, 1.22×] | 0.0010 | 🟢 better, but inside the margin |
| `ladybug_view` | `rdflib` | 1.82× | [1.78×, 1.87×] | 0.0010 | 🟢 better |
| `ladybug_view` | `neo4j` | 5.3× | [5.1×, 5.5×] | 0.0010 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 1.53× | [1.49×, 1.57×] | 0.0010 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 4.4× | [4.4×, 4.5×] | 0.0010 | 🟢 better |
| `rdflib` | `neo4j` | 2.9× | [2.8×, 3.0×] | 0.0010 | 🟢 better |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `networkx` | 0.00278 | – | 🟢 ÷302 | 🟢 ÷754 | 🟢 ÷769 | 🟢 ÷2,100 |
| 2 | `rdflib` | 0.839 | 🔴 ×302 | – | 🟢 ÷2.5 | 🟢 ÷2.5 | 🟢 ÷7.0 |
| 3 | `ladybug_view` | 2.1 | 🔴 ×754 | 🔴 ×2.5 | – | ⚪ ÷1.02 | 🟢 ÷2.8 |
| 4 | `neo4j` | 2.14 | 🔴 ×769 | 🔴 ×2.5 | ⚪ ×1.02 | – | 🟢 ÷2.7 |
| 5 | `ladybug_bulk` | 5.84 | 🔴 ×2,100 | 🔴 ×7.0 | 🔴 ×2.8 | 🔴 ×2.7 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `rdflib` | 302× | [291×, 315×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug_view` | 754× | [726×, 788×] | 0.0010 | 🟢 better |
| `networkx` | `neo4j` | 769× | [733×, 813×] | 0.0010 | 🟢 better |
| `networkx` | `ladybug_bulk` | 2,100× | [2,023×, 2,190×] | 0.0010 | 🟢 better |
| `rdflib` | `ladybug_view` | 2.5× | [2.5×, 2.5×] | 0.0010 | 🟢 better |
| `rdflib` | `neo4j` | 2.5× | [2.5×, 2.6×] | 0.0010 | 🟢 better |
| `rdflib` | `ladybug_bulk` | 7.0× | [6.9×, 7.0×] | 0.0010 | 🟢 better |
| `ladybug_view` | `neo4j` | 1.02× | [0.99×, 1.06×] | 0.2618 | ⚪ no real difference |
| `ladybug_view` | `ladybug_bulk` | 2.8× | [2.7×, 2.8×] | 0.0010 | 🟢 better |
| `neo4j` | `ladybug_bulk` | 2.7× | [2.6×, 2.8×] | 0.0010 | 🟢 better |

</details>

**Decision (best).** networkx is ahead of every other technique after Holm correction.

## shortest_path_100k

100 requests from synthetic graph, 100,000 edges, seed 20261222, test split.

| Technique | Typical time, ms | 95% interval | Median time, ms | P95 time, ms | Failed | Failures | S in all |
|---|---|---|---|---|---|---|---|
| `networkx` (control) | 0.0171 | [0.015, 0.0195] | 0.0172 | 0.0431 | 0.0 | 0 | 0.0023 |
| `ladybug_view` | 1.8 | [1.74, 1.86] | 1.8 | 2.27 | 0.0 | 0 | 0.189 |
| `ladybug_bulk` | 1.89 | [1.83, 1.95] | 1.97 | 2.29 | 0.0 | 0 | 0.197 |
| `neo4j` | 2.23 | [2.15, 2.3] | 2.19 | 2.97 | 0.0 | 0 | 0.248 |

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 |
|---:|---|---:|---|---|---|---|
| 1 | `networkx` | 0.0171 | – | 🟢 ÷105 | 🟢 ÷111 | 🟢 ÷131 |
| 2 | `ladybug_view` | 1.8 | 🔴 ×105 | – | 🟢 ÷1.05 | 🟢 ÷1.24 |
| 3 | `ladybug_bulk` | 1.89 | 🔴 ×111 | 🔴 ×1.05 | – | 🟢 ÷1.18 |
| 4 | `neo4j` | 2.23 | 🔴 ×131 | 🔴 ×1.24 | 🔴 ×1.18 | – |

<details><summary>The tests behind it: 6 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `networkx` | `ladybug_view` | 105× | [94×, 118×] | 0.0006 | 🟢 better |
| `networkx` | `ladybug_bulk` | 111× | [99×, 124×] | 0.0006 | 🟢 better |
| `networkx` | `neo4j` | 131× | [114×, 149×] | 0.0006 | 🟢 better |
| `ladybug_view` | `ladybug_bulk` | 1.05× | [1.03×, 1.07×] | 0.0006 | 🟢 better, but inside the margin |
| `ladybug_view` | `neo4j` | 1.24× | [1.18×, 1.30×] | 0.0006 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 1.18× | [1.13×, 1.23×] | 0.0006 | 🟢 better, but inside the margin |

</details>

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

**Head to head,** best first. Read along a row: how that technique does against number 1, number 2 and so on, in time. ÷19 is a 19th of the time, ×19 is 19 times as long.

🟢 better · 🔴 worse · ⚪ no real difference (inside a ratio of ×1.26) · 🟡 too close to call

| # | Technique | Typical time, ms | vs 1 | vs 2 | vs 3 | vs 4 | vs 5 |
|---:|---|---:|---|---|---|---|---|
| 1 | `ladybug_bulk` | 6.28 | – | 🟢 ÷1.96 | 🟢 ÷4.4 | 🟢 ÷5.2 | 🟢 ÷223 |
| 2 | `ladybug_view` | 12.3 | 🔴 ×1.96 | – | 🟢 ÷2.3 | 🟢 ÷2.7 | 🟢 ÷114 |
| 3 | `networkx` | 27.7 | 🔴 ×4.4 | 🔴 ×2.3 | – | 🟢 ÷1.18 | 🟢 ÷51 |
| 4 | `neo4j` | 32.6 | 🔴 ×5.2 | 🔴 ×2.7 | 🔴 ×1.18 | – | 🟢 ÷43 |
| 5 | `rdflib` | 1,399 | 🔴 ×223 | 🔴 ×114 | 🔴 ×51 | 🔴 ×43 | – |

<details><summary>The tests behind it: 10 paired comparisons with their intervals and p-values</summary>

| Faster | Than | By | 95% interval | p after Holm | Verdict |
|---|---|---:|---|---:|---|
| `ladybug_bulk` | `ladybug_view` | 1.96× | [1.93×, 1.99×] | 0.0010 | 🟢 better |
| `ladybug_bulk` | `networkx` | 4.4× | [4.3×, 4.5×] | 0.0010 | 🟢 better |
| `ladybug_bulk` | `neo4j` | 5.2× | [5.1×, 5.3×] | 0.0010 | 🟢 better |
| `ladybug_bulk` | `rdflib` | 223× | [217×, 229×] | 0.0010 | 🟢 better |
| `ladybug_view` | `networkx` | 2.3× | [2.2×, 2.3×] | 0.0010 | 🟢 better |
| `ladybug_view` | `neo4j` | 2.7× | [2.6×, 2.7×] | 0.0010 | 🟢 better |
| `ladybug_view` | `rdflib` | 114× | [111×, 117×] | 0.0010 | 🟢 better |
| `networkx` | `neo4j` | 1.18× | [1.16×, 1.20×] | 0.0010 | 🟢 better, but inside the margin |
| `networkx` | `rdflib` | 51× | [49×, 52×] | 0.0010 | 🟢 better |
| `neo4j` | `rdflib` | 43× | [42×, 44×] | 0.0010 | 🟢 better |

</details>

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
