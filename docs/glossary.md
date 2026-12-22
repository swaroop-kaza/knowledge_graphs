<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · **[🧩 Concepts & techniques](../catalog/generated/landscape.md)** · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · [📖 Guide](README.md)

<!-- /nav -->

# 🔤 Glossary

The words this repository uses, in plain language, in alphabetical order. Each entry says where the idea matters most. The knowledge-graph concepts themselves (triple, ontology, property graph and RDF, entity resolution and linking, SHACL, GraphRAG and others) are defined once, in the `concepts:` list of [`catalog/taxonomy.yaml`](../catalog/taxonomy.yaml), which the atlas shows on its Concepts & techniques page.

| Term | Meaning | More |
|---|---|---|
| **Atlas** | the repository's one website, in `atlas/`: the research findings beside the measured results, every capability and implemented technique, a searchable source list, the plan and this documentation | [overview.md](overview.md#-part-1-research-catalog-and-atlas) |
| **Audit log** | the file in which every checked action and every call of an agent is written down, each record sealed with the one before it | [governance.md](governance.md#-read-the-log) |
| **Benchmark IDs** | the ten benchmark questions, named by area: C1 and C2 construction, E1 entities across sources, M1 models, Q1 and Q2 question answering, T1 tokens, G1 governance, S1 stores, L1 graph learning | [benchmarks.md](benchmarks.md#-the-questions) |
| **B³ F1** | a score for how well duplicates were grouped: for each record, how much of its predicted group is correct and how much of its true group was found | [benchmarks.md](benchmarks.md#e1-the-same-entity-across-sources) |
| **Bitemporal** | with two times per fact: when it held, and when it was recorded | [agents.md](agents.md#-facts-with-two-times) |
| **Business term** | a word of the business defined once over a graph: a *measure* such as revenue, or a *dimension* such as country to split it by | [governance.md](governance.md#-define-the-terms) |
| **Capability** | one job in knowledge-graph work, such as entity extraction or entity resolution; the taxonomy has 52, and each one with an implementation has one folder under `capabilities/` and one interface | [implementation-pattern.md](implementation-pattern.md#-the-model) |
| **Catalog** | the files in `catalog/`: the taxonomy, the findings, and what `make research` generates from the research | [research-intake.md](research-intake.md) |
| **Claim** | a statement taken from text, with a subject, a predicate and an object ("Turing worked at Bletchley Park"), plus its evidence and qualifiers such as a date | [construction.md](construction.md#-the-steps-of-a-run) |
| **Construction** | turning source data into a graph; a construction run is one pass of the workflow over some files | [construction.md](construction.md) |
| **Context graph** | a small part of a graph chosen for one question, sent to a language model instead of the whole graph or document to save tokens | [benchmarks.md](benchmarks.md#t1-token-optimisation-context-graphs) |
| **Contract suite** | the tests written once per capability; every technique of that capability must pass them | [testing.md](testing.md#-the-tiers) |
| **Dead letter** | a graph-store write that failed and was kept in a file so it can be retried with `kg-replay-deadletters` | [commands.md](commands.md#️-build-graphs) |
| **Decision** | the record of one checked action: who, what, when, and the rule and policy version that settled it | [governance.md](governance.md#-read-the-log) |
| **Draft** | a graph built by `construct_kg` or `kg-construct`; you always get it with every measurement, but it is never published | [construction.md](construction.md#-draft-or-publishing) |
| **Entity** | a thing in the graph: a person, a system, an incident, a team | |
| **Episode** | one thing somebody said to an agent, kept with its date and speaker; the facts of the agent's memory name the episodes they came from | [agents.md](agents.md#-remember-conversations) |
| **Evaluation suite** | a YAML file of correct answers for one input: the nodes and relationships the graph should have, and questions each intended use should answer | [construction.md](construction.md#-evaluation-suites) |
| **Evidence** | where a fact came from: the source and the exact character span (or row and column) | [overview.md](overview.md#-the-ideas-that-hold-it-together) |
| **Evidence graph** | a third graph built next to the property and RDF graphs, recording which source each fact came from, using the PROV-O vocabulary | [construction.md](construction.md#-the-steps-of-a-run) |
| **Extractor** | a technique that finds entities, relationships or claims in text | [techniques.md](techniques.md) |
| **Facet** | a tag on a research source: its domain (medicine, finance), modality, genre or paradigm; facets become configuration, never separate code | [implementation-pattern.md](implementation-pattern.md#-the-model) |
| **fixture_sha256** | the digest an evaluation suite stores of its own content, so an edited suite is noticed; after an intended edit you copy the new digest from the error message | [construction.md](construction.md#-evaluation-suites) |
| **Gold** | the correct answers a result is scored against | |
| **Held-out claims** | a packaged set of texts with their correct claims, never used while building; the publishing workflow scores the text extraction on it | [construction.md](construction.md#-the-publication-gate) |
| **Idempotence** | building the same input twice gives the same graph; the publishing workflow proves it by building twice | [construction.md](construction.md#-draft-or-publishing) |
| **Intended use** | one of seven ways a graph will be used (SQL-like lookups, traversal, GraphRAG, vector search, link prediction, recommendation, reasoning); each is tested with questions from the evaluation suite | [construction.md](construction.md#-evaluation-suites) |
| **Ladybug** | an embedded graph database that runs inside the Python process, with no server to start | [techniques.md](techniques.md) |
| **Layer** | one of the nine groups of capabilities: model and represent, construct, integrate and curate, store and query, reason and learn, retrieve and generate, apply, evaluate, operate and govern | [techniques.md](techniques.md) |
| **Loader** | a technique that reads one file format into source records | [techniques.md](techniques.md) |
| **Mapper** | a technique that turns structured data (tables, JSON, XML) into entities and relationships by rules | [construction.md](construction.md#️-formats-and-techniques) |
| **MCP** | the Model Context Protocol, by which an agent's program finds and calls tools; `kg-mcp` serves a graph over it | [agents.md](agents.md#-connect-an-agent) |
| **Mention** | a span of text that names an entity ("Alan Turing" in a sentence) | |
| **Mention ensemble** | the text runtime's step that combines the mentions found by several detectors and votes on their types | [construction.md](construction.md#-the-steps-of-a-run) |
| **Model family** | a group of models prompted the same way (Qwen3, Llama 3, Claude, Gemma); each has a YAML file of its quirks and recommended settings | [llm-providers.md](llm-providers.md#model-families-shipped) |
| **n10s** | neosemantics, the Neo4j plugin that imports RDF; `compose.yaml` installs it | [getting-started.md](getting-started.md#-3-start-the-services) |
| **NONE** | the answer a single-answer prompt gives when nothing applies; it becomes `None` in Python | [llm-providers.md](llm-providers.md#-single-answer-prompts) |
| **Over-merge** | wrongly merging two different things into one entity; the identity benchmark (E1) only accepts a resolver whose over-merge rate stays below 1% | [benchmarks.md](benchmarks.md#e1-the-same-entity-across-sources) |
| **PII redaction** | replacing personal data (emails, phone numbers, ID numbers, IP addresses, keys) before anything is extracted; on by default | [construction.md](construction.md#️-configuration-reference) |
| **Policy** | a versioned set of rules that permit or prohibit actions on types, properties, relationships, terms and tools | [governance.md](governance.md#-decide-who-may-read-what) |
| **Port** | the one Python interface (`port.py`) every technique of a capability implements | [implementation-pattern.md](implementation-pattern.md#-the-model) |
| **Provider** | the service or library that runs a language model: Ollama, MLX, OpenAI, Anthropic and others; each has a YAML file of its parameter names | [llm-providers.md](llm-providers.md#providers-shipped) |
| **Publication gate** | the five checks a graph must pass before the publishing workflow returns it: validation, quality, intended use, held-out claims and graph-bound evaluation | [construction.md](construction.md#-the-publication-gate) |
| **Publishing workflow** | the strict way to build a graph: it builds twice, writes to Neo4j and reads back, scores held-out claims, and returns the graph only if every check passes | [construction.md](construction.md#-draft-or-publishing) |
| **Quality family** | one group of quality measurements (formation, structure, categories, NER, relations, coreference, linking, query, vector, idempotence, operational) | [construction.md](construction.md#-the-steps-of-a-run) |
| **Real tier** | the tests in `tests/real/` that run the actual models and services, with no stand-ins | [testing.md](testing.md) |
| **Registry** | the single list of implemented techniques; `@variant(...)` adds one, and refuses a name already taken or a class registered twice | [implementation-pattern.md](implementation-pattern.md#-rules) |
| **Resolver** | a technique that performs entity resolution | [techniques.md](techniques.md) |
| **Runtime profile** | how text is processed: `deterministic` (rules only) or `model_backed` (GLiNER, spaCy, BERT, the language model and others together) | [construction.md](construction.md#️-formats-and-techniques) |
| **Semantic layer** | the definitions between a graph and those who ask it, so that a word means the same in every answer | [governance.md](governance.md) |
| **Single-answer prompt** | a prompt that asks a language model for exactly one value (a label, a span, a yes or no, a number), never JSON | [llm-providers.md](llm-providers.md#-single-answer-prompts) |
| **Source** | in the research: one paper, repository, post, model or patent. In the library: one input file or record, held as a `SourceRecord` with a content-based `source_id` | [construction.md](construction.md#-identity-how-ids-are-made) |
| **Stand-in** | a small replacement for a model, used only in the fast tests | [testing.md](testing.md#-where-stand-ins-are-allowed) |
| **Taxonomy** | `catalog/taxonomy.yaml`: the map of layers, capabilities, techniques and facets that sorts the research and the code | [research-intake.md](research-intake.md) |
| **Technique** | one method for a capability's job, such as GLiNER for entity extraction | [techniques.md](techniques.md) |
| **Variant** | the registered implementation of a technique, a Python class decorated with `@variant` | [implementation-pattern.md](implementation-pattern.md#-layout-per-capability) |
| **Verdict** | what a graph says of a claim: *supported*, *refuted*, or *unknown* when it does not settle it | [questions.md](questions.md#-check-what-a-text-says) |
| **Watermark** | the last record time a sync committed; incremental sync skips older rows | [construction.md](construction.md#️-configuration-reference) |

<!-- pager -->

---

↑ [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [🛠️ Techniques](techniques.md) →

<!-- /pager -->
