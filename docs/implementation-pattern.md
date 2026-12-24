<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · **[🗺️ Plan](../catalog/generated/plan.md)** · [📖 Guide](README.md)

<!-- /nav -->

# 🧱 Adding a technique: the implementation pattern

- **The research** describes thousands of methods, but most are variations on about fifty jobs.
- **Each method is implemented in one place:** the folder of the job it does.
- **Each method is tested** with the suite that job already has.

## 🧩 The model

![How research becomes code: a source describes a technique, a technique is a way of doing a capability, a capability exposes one port; each technique is one variant implementing the port, tested by the capability's contract suite; facets tag sources and never become code](images/implementation-model.svg)

| Term | Where it is defined | What it is |
|---|---|---|
| **Capability** | `catalog/taxonomy.yaml → capabilities` | one job, such as `kg_embedding`; its entry also records `why`, `how`, `implement`, `test`, `pitfalls` and `depends_on` |
| **Port** | `capabilities/<capability>/port.py` | the capability's one Python `Protocol`; every variant implements it |
| **Technique** | `capabilities[].techniques` | one method for that job, such as `rotational` (RotatE, QuatE, HAKE); it belongs to one capability |
| **Variant** | `capabilities/<capability>/<technique>.py` | the technique's implementation, registered with `@variant` |
| **Facet** | `catalog/taxonomy.yaml → domains`, `modalities`, `genres`, `paradigms` | a domain, modality, genre or paradigm; it tags sources and drives configuration, and never gets its own module |

For example, a biomedical GraphRAG paper becomes a recipe (a plan, an ontology and a dataset) that composes the generic capabilities, not a `biomedical_graphrag.py`.

## 📐 Rules

| # | Rule | What it means |
|---|---|---|
| 1 | **One capability, one port** | every variant of a capability implements the same port |
| 2 | **One method, one variant** | `Registry.register` raises `DuplicateImplementation` when a variant name is already taken, or when one class is registered under a second name. A technique can have several variants only when they are genuinely different methods (`rule_based_matching` has an exact-key, a normalized-string, an alias-table and a RapidFuzz resolver). A change that only alters a setting is a parameter of the existing variant, never a new one |
| 3 | **Wrap, don't rewrite** | when a maintained library exists (PyKEEN, pySHACL, GLiNER, sentence-transformers…), the variant is an `adapter` around it, and the library goes in `requires=` |
| 4 | **Domains are configuration** | see facets above |
| 5 | **Compose, don't duplicate** | GraphRAG, agent memory and the semantic layer are built from lower capabilities, never as parallel stacks; their `depends_on` entries say which |
| 6 | **Shared contracts** | there is one graph model (`graph_data_model`) and one metric library (`evaluation_metrics`), and every other capability uses them |
| 7 | **Tests come from the port** | a capability's contract suite is written once; each new variant adds its inputs and inherits every invariant. [testing.md](testing.md) describes every test tier and the only places a stand-in for a model is allowed |
| 8 | **One owner per shared concern** | code that several capabilities need lives in one place, and everything else calls it (the table below) |

The one owner of each shared concern:

| Concern | The one owner | Rule |
|---|---|---|
| A technique | its registered variant | the registry refuses a second variant with the same name; to change a technique, extend it |
| Local model files | `runtime/model_contracts.py` | every loader finds its files through `local_snapshot` or `local_model_path`, so nothing downloads at run time; each model family (GLiNER, REBEL, a token classifier, a sentence encoder) is loaded in one place. Search models on Apple's graphics chip come from there [with a check](improvement-plan.md#the-library-notices-a-full-graphics-chip-2026-12-24) |
| Calling a language model | `knowledge_graphs.llm.LLM` | one client for every provider; prompts are YAML |
| HTTP | `common/http.py` | no direct `urllib` or `requests` elsewhere |
| Neo4j | `runtime/neo4j.py` | drivers, sessions and retries come from there |
| Text sent to Ladybug | `runtime/ladybug.py` | parameters pass through `exact_text_parameters`; without it, text that holds JSON is stored changed |
| Questions to a graph | the engines in `graph_query` | they only read, and every one answers with a `ResultSet`; a query written by a model or an agent goes through them |
| What a graph says, without the records of its making | `knowledge_view` in `graph_data_model/knowledge_view.py` | retrieval, question answering and anything shown to a model start from it, never from the built graph |
| Who may do what | `domain/policy.py` | rules are data, and `ruling` is the only place that decides; the semantic layer, a role's view and the agent tools all ask it |
| Records of decisions and calls | `AuditLog` in `semantic_layer_governance/audit.py` | one sealed log; nothing keeps its own |
| Facts that change over time | `BitemporalFactStore` in `provenance_versioning/bitemporal.py` | whatever needs *as of* a date keeps its facts there; the agent memory does |
| The sources behind a node, an edge or a property | `origins` in `provenance_versioning/lineage.py` | read back from the graph's own evidence, never tracked a second time |
| Ids and digests | `domain/models.py` | `stable_id` and `canonical_sha256` |
| Confidence intervals and significance tests | `evaluation_metrics/statistics.py` | no other module computes them |
| Which records to compare, and turning matches into groups | `entity_resolution/pairs.py` | resolvers only score pairs. The choice of likely pairs, the rules that keep look-alikes apart (`JoiningRules`) and the grouping are the same for all of them |
| What a record's source says about it | `entity_resolution/sources.py` | the only place that decides whether a source lists each thing once |
| Shapes (SHACL) | `domain/shapes.py` | every builder describes its shapes with `NodeShape` and `PropertyShape`; only `shapes_turtle` writes Turtle |
| Graph rates | `evaluation_metrics/schema_quality.py` | `orphan_rate` and `duplicate_rate` are the only implementations |

`make quality` fails on a new copy of any of these (`scripts/check_duplication.py`).

## 📁 Layout per capability

```
src/knowledge_graphs/capabilities/<capability_id>/
    __init__.py          # docstring lists the capability's techniques; re-exports the port types
    port.py              # the Protocol + shared value types/helpers for this capability
    <technique>.py       # one module per implemented technique, registered with @variant
tests/capabilities/
    test_<capability_id>_contract.py   # runs against every registered variant of the capability
    test_<technique>.py                # golden values and pitfall regressions for one variant
```

Registration:

```python
@variant("evaluation_metrics", "ranking_metrics", backend="native",
         sources=["sd5bba07e592", "s1d85e0dd251", "s4a7403dcac9", "se927864ed1c", "seff8e1bf1d5"])
class RankingMetrics: ...
```

`sources` are catalog ids. Find them in the atlas *Sources* view or in `catalog/generated/sources.jsonl.gz`.

## 🔀 From each kind of source to code

| Source | Becomes | Implemented as | Tested by |
|---|---|---|---|
| Paper | A technique variant, an evaluation protocol, or a result to reproduce | A new or extended variant behind the port | Contract suite + golden fixture; optionally a benchmark reproducing the paper's numbers |
| Repository | An adapter around existing code | One adapter per library, pinned version | The same contract suite + a smoke test against the pinned version |
| Post / article / discussion / video | A recipe, a pitfall or a requirement | A plan or config file; pitfalls become regression tests | An end-to-end recipe test; one test per documented pitfall |
| Model | A model-backed variant | Checkpoint registered with id, revision and licence; loaded through the model gateway | A pinned-revision smoke test + the contract suite |
| Dataset | A benchmark or fixture loader (`benchmark_datasets`) | A versioned loader with checksum and canonical splits | Checksum, split-size and leakage tests |
| Patent / reference | Background | Nothing | — |

## ➕ Adding a variant

1. **Pick the capability.** `make next` prints the ready ones in build order, each with the techniques it still lacks (the atlas's *Plan* page shows the same order). A capability is *ready* once every capability it depends on is implemented. Search [techniques.md](techniques.md) first: if the technique is there, extend that variant instead.
2. **Write the port, if there is none.** Take the signature from the taxonomy's `port` field and the invariants from `test`, then write `tests/capabilities/test_<capability>_contract.py`.
3. **Implement the technique** in `<technique>.py`, decorated with `@variant` and citing its sources.
4. **Add the tests.** Add the variant's inputs to the contract suite, golden values, and one regression test per pitfall the sources document.
5. **Check and publish the status.** Run `make verify`, then `make research`, so the atlas and the backlog show the new status (*partial* or *implemented*).

The worked example covers every step:

| File | What it shows |
|---|---|
| [`ranking.py`](../src/knowledge_graphs/capabilities/evaluation_metrics/ranking.py) | the variant: filtered MRR and Hits@k |
| [`test_evaluation_metrics_contract.py`](../tests/capabilities/test_evaluation_metrics_contract.py) | the capability's contract suite |
| [`test_ranking_metrics.py`](../tests/capabilities/test_ranking_metrics.py) | the golden tests, and the tie-inflation pitfall from *A Re-evaluation of Knowledge Graph Completion Methods* (2019) |

<!-- pager -->

---

↑ [🗺️ Plan](../catalog/generated/plan.md) · [📥 Adding new research](research-intake.md) →

<!-- /pager -->
