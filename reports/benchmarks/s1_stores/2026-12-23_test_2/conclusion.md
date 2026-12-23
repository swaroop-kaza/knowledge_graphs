<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# Conclusion: s1_stores v2

## load_10k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 10,000 edges, seed 20261222, test split, 10 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 23.2 [13, 52.9]
- `rdflib`: Typical time, ms 439 [402, 497]
- `ladybug_view`: Typical time, ms 116 [79.5, 170]
- `ladybug`: Typical time, ms 244 [242, 247]
- `ladybug_bulk`: Typical time, ms 137 [135, 140]
- `neo4j`: Typical time, ms 549 [462, 687]

## load_again_10k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 10,000 edges, seed 20261222, test split, 10 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 18.7 [13.5, 33.7]
- `rdflib`: Typical time, ms 388 [314, 460]
- `ladybug_view`: Typical time, ms 125 [85.4, 185]
- `ladybug`: Typical time, ms 284 [277, 292]
- `ladybug_bulk`: Typical time, ms 202 [196, 210]
- `neo4j`: Typical time, ms 378 [342, 435]

## look_up_10k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 10,000 edges, seed 20261222, test split, 100 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 0.001 [0.001, 0.001]
- `rdflib`: Typical time, ms 0.548 [0.54, 0.558]
- `ladybug_view`: Typical time, ms 0.325 [0.316, 0.334]
- `ladybug`: Typical time, ms 0.369 [0.358, 0.38]
- `ladybug_bulk`: Typical time, ms 0.385 [0.378, 0.392]
- `neo4j`: Typical time, ms 3.3 [3.19, 3.42]

## two_steps_10k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 10,000 edges, seed 20261222, test split, 100 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 0.00139 [0.00136, 0.00141]
- `rdflib`: Typical time, ms 0.788 [0.785, 0.791]
- `ladybug_view`: Typical time, ms 1.59 [1.57, 1.61]
- `ladybug`: Typical time, ms 1.6 [1.56, 1.63]
- `ladybug_bulk`: Typical time, ms 1.67 [1.65, 1.7]
- `neo4j`: Typical time, ms 4.67 [4.54, 4.81]

## shortest_path_10k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 10,000 edges, seed 20261222, test split, 100 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 0.00884 [0.00812, 0.00963]
- `ladybug_view`: Typical time, ms 1.4 [1.37, 1.44]
- `ladybug`: Typical time, ms 1.45 [1.41, 1.48]
- `ladybug_bulk`: Typical time, ms 1.44 [1.42, 1.47]
- `neo4j`: Typical time, ms 4.28 [4.14, 4.43]

## most_linked_10k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 10,000 edges, seed 20261222, test split, 100 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 1.47 [1.47, 1.48]
- `rdflib`: Typical time, ms 136 [127, 147]
- `ladybug_view`: Typical time, ms 2.01 [1.98, 2.03]
- `ladybug`: Typical time, ms 2 [1.97, 2.04]
- `ladybug_bulk`: Typical time, ms 2.03 [2.02, 2.04]
- `neo4j`: Typical time, ms 7.82 [7.64, 8.01]

## load_100k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 100,000 edges, seed 20261222, test split, 10 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 445 [407, 504]
- `rdflib`: Typical time, ms 3,987 [3,875, 4,096]
- `ladybug_view`: Typical time, ms 1,297 [1,226, 1,371]
- `ladybug`: Typical time, ms 2,657 [2,646, 2,668]
- `ladybug_bulk`: Typical time, ms 745 [739, 753]
- `neo4j`: Typical time, ms 4,574 [4,504, 4,654]

## load_again_100k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 100,000 edges, seed 20261222, test split, 10 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 358 [245, 504]
- `rdflib`: Typical time, ms 3,354 [3,212, 3,512]
- `ladybug_view`: Typical time, ms 1,272 [1,199, 1,349]
- `ladybug`: Typical time, ms 3,190 [3,154, 3,222]
- `ladybug_bulk`: Typical time, ms 1,960 [1,953, 1,967]
- `neo4j`: Typical time, ms 3,752 [3,698, 3,809]

## look_up_100k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 100,000 edges, seed 20261222, test split, 100 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 0.00135 [0.00126, 0.00145]
- `rdflib`: Typical time, ms 0.583 [0.572, 0.597]
- `ladybug_view`: Typical time, ms 0.317 [0.309, 0.325]
- `ladybug`: Typical time, ms 0.403 [0.391, 0.415]
- `ladybug_bulk`: Typical time, ms 0.364 [0.354, 0.374]
- `neo4j`: Typical time, ms 1.86 [1.83, 1.89]

## two_steps_100k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 100,000 edges, seed 20261222, test split, 100 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 0.00255 [0.00246, 0.00263]
- `rdflib`: Typical time, ms 0.822 [0.817, 0.828]
- `ladybug_view`: Typical time, ms 2.2 [2.17, 2.24]
- `ladybug`: Typical time, ms 2.44 [2.4, 2.48]
- `ladybug_bulk`: Typical time, ms 2.24 [2.2, 2.28]
- `neo4j`: Typical time, ms 2.07 [2.01, 2.13]

## shortest_path_100k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 100,000 edges, seed 20261222, test split, 100 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 0.0157 [0.0138, 0.0178]
- `ladybug_view`: Typical time, ms 1.79 [1.74, 1.84]
- `ladybug`: Typical time, ms 1.95 [1.88, 2.02]
- `ladybug_bulk`: Typical time, ms 1.85 [1.79, 1.9]
- `neo4j`: Typical time, ms 3.38 [3.07, 3.76]

## most_linked_100k

**Claim.** ladybug_bulk is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 100,000 edges, seed 20261222, test split, 100 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 26.8 [26.5, 27.1]
- `rdflib`: Typical time, ms 1,388 [1,353, 1,424]
- `ladybug_view`: Typical time, ms 12.7 [12.6, 12.7]
- `ladybug`: Typical time, ms 12.7 [12.6, 12.8]
- `ladybug_bulk`: Typical time, ms 12.5 [12.4, 12.6]
- `neo4j`: Typical time, ms 37.6 [36.6, 38.8]

The paired differences, their intervals and the Holm-adjusted p-values are in `report.md`.

## Limits

- One generated graph with random links and one kind of node and link. Real graphs have many kinds and other shapes.
- One request at a time from one process. Neo4j is a server made for many users at once, and that strength is not measured.
- Neo4j runs in Docker with its default memory and is reached over the network interface; the others run inside the Python process.
- The adapters write what the pipeline writes, with evidence and constraints, so a loading time is the adapter's and not the database's best.
- Loading is repeated ten times per size on the test split, enough to show a difference only when nearly every repetition agrees, and three times on the development split, where none can be shown.
- The questions are asked after the graph has been loaded a second time. Ladybug lays out a merged graph differently from a freshly copied one, which made one question faster and another slower in its bulk-loaded store.
- NetworkX and rdflib keep everything in memory and lose it when the process ends, unless the graph is saved.

**What would overturn it.** A test run of a newer spec version (other data, other text, tuned settings) that reaches a different decision.

<!-- pager -->

---

↑ [🏁 Benchmark runs: s1_stores](../README.md)

<!-- /pager -->
