<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · **[📖 Guide](../docs/README.md)**

<!-- /nav -->

# 🧾 Examples

One script, three sample inputs, example terms and rules, and sets of questions, claims and conversations with known answers. Everything here runs the real models on your machine; [getting-started.md](../docs/getting-started.md) lists what to install and pull first.

[Project overview](../README.md) · [Getting started](../docs/getting-started.md) · [Construction](../docs/construction.md) · [Generated output](../data/processed/README.md)

| File | What it is |
|---|---|
| [`quickstart.py`](quickstart.py) | builds and evaluates draft graphs from the CSV and the text sample, then exports the CSV graph to RDF, Cypher and NetworkX |
| [`data_to_kg/sample.csv`](data_to_kg/sample.csv) | six people with a manager foreign key and a shared team column |
| [`data_to_kg/sample.json`](data_to_kg/sample.json) | nested service and owner records |
| [`data_to_kg/sample.txt`](data_to_kg/sample.txt) | four sentences about an incident, with a date, a team, an email address, a URL and a version |
| [`question_answering/chinook.yaml`](question_answering/chinook.yaml) | 62 questions about the Chinook sample database, each with the SQL that answers it; [questions.md](../docs/questions.md#-how-well-it-works) says how they are used |
| [`question_answering/business.yaml`](question_answering/business.yaml) | 30 business questions about the same database, each with its SQL; [governance.md](../docs/governance.md#-how-well-it-works) has the result |
| [`semantic_layer/music_shop.yaml`](semantic_layer/music_shop.yaml) | 16 business terms over the graph of that database, such as revenue and country |
| [`semantic_layer/policy.yaml`](semantic_layer/policy.yaml) | who may read what in it; [governance.md](../docs/governance.md#-decide-who-may-read-what) explains both files |
| [`fact_verification/chinook.yaml`](fact_verification/chinook.yaml) | 45 claims about the same database: supported, refuted and unknown |
| [`agent_memory/conversations.yaml`](agent_memory/conversations.yaml) | eleven things two people say over two years, and what was true on ten dates |

## 🚀 Quickstart

```bash
make quickstart
```

It prints one JSON summary. On an M4 Pro it takes about 14 seconds, most of it loading the text models. What to look for:

| Field | CSV | Text | Meaning |
|---|---|---|---|
| `property_nodes`, `property_edges` | 11, 5 | 41, 22 | the size of the property graph |
| `rdf_triples` | 224 | about 800 | the same graph as RDF |
| `executed_quality_families` | formation, structured, category, query, vector | the same plus ner, relation, coreference, linking | quality measured against the sealed suite in `configs/` |
| `missing_quality_families` | idempotence, operational | idempotence, operational | only a publishing run measures these, by replaying the build |
| `intended_use_passed` | true | true | every intended use (SQL-like, NoSQL, GraphRAG, vector, link prediction, recommendation, reasoning) ran on the graph and passed |
| `publication_passed` | false | false | a draft is never published; see below |

To publish, use the publishing workflow, which replays the build, reads the graph back from Neo4j and scores the held-out claims. [construction.md](../docs/construction.md#-draft-or-publishing) shows the code. On this machine the CSV graph passes every gate. The text graph passes every gate except the held-out claim set, where `qwen3:1.7b` states one claim the gold does not support.

## ⌨️ The same through the CLI

```bash
make product-smoke
```

This runs `kg-construct` on the CSV and the text sample and writes the property graph, RDF, evidence graph, Cypher, and the quality and intended-use reports to `data/processed/`.

| Input | Config | Evaluation suite |
|---|---|---|
| [`sample.csv`](data_to_kg/sample.csv) | [`data_to_kg_complete.example.yaml`](../configs/data_to_kg_complete.example.yaml) | [`graph_evaluation_suite.sample_csv.yaml`](../configs/graph_evaluation_suite.sample_csv.yaml) |
| [`sample.txt`](data_to_kg/sample.txt) | [`data_to_kg_complete.example.yaml`](../configs/data_to_kg_complete.example.yaml) | [`graph_evaluation_suite.sample_text.yaml`](../configs/graph_evaluation_suite.sample_text.yaml) |

## ⚙️ Configs

| Need | Config |
|---|---|
| Structured and model-backed construction, with PII redaction and quality thresholds | [`data_to_kg_complete.example.yaml`](../configs/data_to_kg_complete.example.yaml) |
| Choosing techniques and options per format | [`convert_configurable.example.yaml`](../configs/convert_configurable.example.yaml) |
| GLiNER mentions typed into relations by an LLM | [`gliner_llm_relation_typing.example.yaml`](../configs/gliner_llm_relation_typing.example.yaml) |
| An LLM proposing entity labels for GLiNER | [`llm_gliner_label_proposal.example.yaml`](../configs/llm_gliner_label_proposal.example.yaml) |
| Writing to graph stores with retries and dead letters | [`production_ingestion.example.yaml`](../configs/production_ingestion.example.yaml) |
| Integration profiles | [`integration_profiles.example.yaml`](../configs/integration_profiles.example.yaml) |
| Graph ML | [`graph_ml.example.yaml`](../configs/graph_ml.example.yaml) |

[construction.md](../docs/construction.md#️-configuration-reference) documents every config key. `python scripts/check_config_examples.py` loads every example config, so a stale key fails `make quality`.

<!-- pager -->

---

↑ [📖 Guide](../docs/README.md) · [📓 Notebooks](../notebooks/README.md) →

<!-- /pager -->
