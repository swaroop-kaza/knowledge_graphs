<!-- nav -->

[🏠 Home](../../../../README.md) · **[💡 Findings](../../../../catalog/generated/findings.md)** · [🧩 Concepts & techniques](../../../../catalog/generated/landscape.md) · [📚 Sources](../../../../catalog/generated/sources.md) · [🗺️ Plan](../../../../catalog/generated/plan.md) · [📖 Guide](../../../../docs/README.md)

<!-- /nav -->

# Conclusion: s1_stores v1

## load_10k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 10,000 edges, seed 20261222, test split, 10 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 23.6 [13.2, 53.6]
- `rdflib`: Typical time, ms 447 [409, 505]
- `ladybug_view`: Typical time, ms 117 [81.3, 172]
- `ladybug`: Typical time, ms 23,976 [22,569, 25,326]
- `ladybug_bulk`: Typical time, ms 142 [138, 146]
- `neo4j`: Typical time, ms 577 [487, 717]

## load_again_10k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 10,000 edges, seed 20261222, test split, 10 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 17.7 [13, 32.1]
- `rdflib`: Typical time, ms 425 [343, 499]
- `ladybug_view`: Typical time, ms 115 [77.7, 171]
- `ladybug`: Typical time, ms 20,660 [19,832, 21,454]
- `ladybug_bulk`: Typical time, ms 30,000 [30,000, 30,000]
- `neo4j`: Typical time, ms 467 [418, 533]

## look_up_10k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 10,000 edges, seed 20261222, test split, 100 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 0.001 [0.001, 0.001]
- `rdflib`: Typical time, ms 0.582 [0.57, 0.596]
- `ladybug_view`: Typical time, ms 0.31 [0.303, 0.317]
- `ladybug`: Typical time, ms 0.381 [0.37, 0.393]
- `ladybug_bulk`: Typical time, ms 0.378 [0.372, 0.385]
- `neo4j`: Typical time, ms 5.2 [4.6, 5.92]

## two_steps_10k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 10,000 edges, seed 20261222, test split, 100 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 0.0014 [0.00138, 0.00142]
- `rdflib`: Typical time, ms 0.878 [0.865, 0.891]
- `ladybug_view`: Typical time, ms 1.55 [1.53, 1.57]
- `ladybug`: Typical time, ms 1.89 [1.8, 1.99]
- `ladybug_bulk`: Typical time, ms 1.7 [1.66, 1.74]
- `neo4j`: Typical time, ms 5.18 [4.78, 5.69]

## shortest_path_10k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 10,000 edges, seed 20261222, test split, 100 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 0.0089 [0.00817, 0.00971]
- `ladybug_view`: Typical time, ms 1.33 [1.31, 1.36]
- `ladybug`: Typical time, ms 1.48 [1.45, 1.52]
- `ladybug_bulk`: Typical time, ms 1.45 [1.42, 1.47]
- `neo4j`: Typical time, ms 4.82 [4.55, 5.11]

## most_linked_10k

**Claim.** ladybug_bulk is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 10,000 edges, seed 20261222, test split, 100 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 1.49 [1.49, 1.5]
- `rdflib`: Typical time, ms 140 [131, 151]
- `ladybug_view`: Typical time, ms 1.88 [1.86, 1.9]
- `ladybug`: Typical time, ms 2.2 [2.15, 2.25]
- `ladybug_bulk`: Typical time, ms 1.41 [1.39, 1.43]
- `neo4j`: Typical time, ms 5.87 [5.73, 6.04]

## load_100k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 100,000 edges, seed 20261222, test split, 10 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 452 [413, 511]
- `rdflib`: Typical time, ms 3,952 [3,833, 4,084]
- `ladybug_view`: Typical time, ms 1,273 [1,198, 1,351]
- `ladybug_bulk`: Typical time, ms 781 [766, 797]
- `neo4j`: Typical time, ms 4,506 [4,418, 4,611]

## load_again_100k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 100,000 edges, seed 20261222, test split, 10 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 437 [426, 446]
- `rdflib`: Typical time, ms 3,238 [3,116, 3,347]
- `ladybug_view`: Typical time, ms 1,252 [1,178, 1,331]
- `ladybug_bulk`: Typical time, ms 30,000 [30,000, 30,000]
- `neo4j`: Typical time, ms 3,744 [3,693, 3,801]

## look_up_100k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 100,000 edges, seed 20261222, test split, 100 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 0.00102 [0.001, 0.00103]
- `rdflib`: Typical time, ms 0.58 [0.57, 0.591]
- `ladybug_view`: Typical time, ms 0.318 [0.311, 0.325]
- `ladybug_bulk`: Typical time, ms 0.379 [0.373, 0.385]
- `neo4j`: Typical time, ms 1.68 [1.65, 1.72]

## two_steps_100k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 100,000 edges, seed 20261222, test split, 100 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 0.00278 [0.00267, 0.00288]
- `rdflib`: Typical time, ms 0.839 [0.834, 0.846]
- `ladybug_view`: Typical time, ms 2.1 [2.06, 2.13]
- `ladybug_bulk`: Typical time, ms 5.84 [5.78, 5.91]
- `neo4j`: Typical time, ms 2.14 [2.08, 2.2]

## shortest_path_100k

**Claim.** networkx is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 100,000 edges, seed 20261222, test split, 100 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 0.0171 [0.015, 0.0195]
- `ladybug_view`: Typical time, ms 1.8 [1.74, 1.86]
- `ladybug_bulk`: Typical time, ms 1.89 [1.83, 1.95]
- `neo4j`: Typical time, ms 2.23 [2.15, 2.3]

## most_linked_100k

**Claim.** ladybug_bulk is ahead of every other technique after Holm correction.

**Scope.** synthetic graph, 100,000 edges, seed 20261222, test split, 100 requests; the models and revisions in `run.json`; Apple M4 Pro.

**Evidence.**

- `networkx`: Typical time, ms 27.7 [27.3, 28]
- `rdflib`: Typical time, ms 1,399 [1,366, 1,432]
- `ladybug_view`: Typical time, ms 12.3 [12.2, 12.4]
- `ladybug_bulk`: Typical time, ms 6.28 [6.19, 6.37]
- `neo4j`: Typical time, ms 32.6 [32.2, 33.1]

The paired differences, their intervals and the Holm-adjusted p-values are in `report.md`.

## Limits

- One generated graph with random links and one kind of node and link. Real graphs have many kinds and other shapes.
- One request at a time from one process. Neo4j is a server made for many users at once, and that strength is not measured.
- Neo4j runs in Docker with its default memory and is reached over the network interface; the others run inside the Python process.
- The adapters write what the pipeline writes, with evidence and constraints, so a loading time is the adapter's and not the database's best.
- Loading is repeated ten times per size on the test split, enough to show a difference only when nearly every repetition agrees, and three times on the development split, where none can be shown.
- NetworkX and rdflib keep everything in memory and lose it when the process ends, unless the graph is saved.

**What would overturn it.** A test run of a newer spec version (other data, other text, tuned settings) that reaches a different decision.

<!-- pager -->

---

↑ [🏁 Benchmark runs: s1_stores](../README.md)

<!-- /pager -->
