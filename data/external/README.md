<!-- nav -->

[🏠 Home](../../README.md) · [💡 Findings](../../catalog/generated/findings.md) · [🧩 Concepts & techniques](../../catalog/generated/landscape.md) · [📚 Sources](../../catalog/generated/sources.md) · [🗺️ Plan](../../catalog/generated/plan.md) · **[📖 Guide](../../docs/README.md)**

<!-- /nav -->

# 🌐 External Data Workspace

[Project overview](../../README.md) · [Benchmarks](../../docs/benchmarks.md) · [Reports](../../reports/README.md)

This directory is the local workspace for downloaded public datasets. The `experiment_datasets/` subtree is ignored by Git. The benchmarks that used these datasets were removed on 2026-12-16; [benchmarks.md](../../docs/benchmarks.md) says which datasets the new benchmarks will use.

Do not commit downloaded datasets, archives, warehouse exports, vendor data, private data, or raw enterprise data. Use the reproducible dataset scripts from the repository root:

```bash
python scripts/download_experiment_datasets.py
```

| Script | Role |
| --- | --- |
| [`download_experiment_datasets.py`](../../scripts/download_experiment_datasets.py) | Download and prepare declared public experiment inputs |

Before adding any dataset fixture to the repository, confirm every gate:

| Gate | Requirement |
| --- | --- |
| License | Redistribution and derivative-fixture use are explicitly allowed |
| Size | The reviewed fixture is small enough for ordinary Git workflows |
| Privacy | No secrets, PII, proprietary text, or private operational data |
| Provenance | Source URL, version, retrieval date, transformation, and license are documented |
| Reproducibility | A script or exact procedure can recreate the local input |

Downloaded data remains local unless a maintainer reviews and intentionally commits a redistributable fixture.

A reviewed, redistributable fixture is committed with a manifest, provenance, license, explicit limitations and reviewed gold judgments when applicable. Benchmark results are written under [`reports/`](../../reports/README.md).

<!-- pager -->

---

← [📓 Notebooks](../../notebooks/README.md) · ↑ [📖 Guide](../../docs/README.md) · [📦 Processed Data Workspace](../processed/README.md) →

<!-- /pager -->
