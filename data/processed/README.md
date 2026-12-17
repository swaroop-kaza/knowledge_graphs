<!-- nav -->

[🏠 Home](../../README.md) · [💡 Findings](../../catalog/generated/findings.md) · [🧩 Concepts & techniques](../../catalog/generated/landscape.md) · [📚 Sources](../../catalog/generated/sources.md) · [🗺️ Plan](../../catalog/generated/plan.md) · **[📖 Guide](../../docs/README.md)**

<!-- /nav -->

# 📦 Processed Data Workspace

[Getting started](../../docs/getting-started.md) · [Testing](../../docs/testing.md) · [Reports](../../reports/README.md)

This directory is reserved for generated local outputs. Git ignores everything here except this README.

| Output class | Typical files | Authority |
| --- | --- | --- |
| Graph projections | Property graph JSON, RDF JSON, evidence graph JSON, and Cypher | Inspectable draft output |
| Evaluation | Quality and intended-use JSON reports | Computed metrics; only the publishing workflow's gate decides publication |
| Operations | Dead-letter queues, manifests, and local graph-store workspaces | Local runtime state |

Regenerate the normal sample outputs from the checked-in [examples](../../examples/README.md) and [configurations](../../configs/):

```bash
make product-smoke
```

These files are reproducible from the source code, examples, and configs, so they are not kept as canonical repo artifacts.

> **Treat generated evidence as source data.** Property, evidence, dead-letter, and report outputs may retain source text, identifiers, or extracted personal data. Do not commit or share them without checking them for personal data and the source data's license.

<!-- pager -->

---

← [🌐 External Data Workspace](../external/README.md) · ↑ [📖 Guide](../../docs/README.md) · [📑 Reports](../../reports/README.md) →

<!-- /pager -->
