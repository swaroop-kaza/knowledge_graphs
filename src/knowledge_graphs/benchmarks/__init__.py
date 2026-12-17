"""The benchmark harness: one runner for every benchmark in docs/benchmarks.md.

A benchmark is a committed spec (``benchmarks/<id>/spec.yaml``); the runner only
orchestrates. Techniques come from the registry, datasets from
``benchmark_datasets``, scores from ``evaluation_metrics`` and intervals and
tests from ``evaluation_metrics.statistics``. Nothing here loads a model or
computes a score itself, which ``tests/test_benchmark_harness.py`` checks.

    python -m knowledge_graphs.benchmarks run c2_entities --dry-run
    python -m knowledge_graphs.benchmarks run c2_entities --split dev
"""
