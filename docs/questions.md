<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · **[📖 Guide](README.md)**

<!-- /nav -->

# 💬 Asking a graph questions

This page goes from a built graph to answers: how to query it by hand, how to find the part that bears on a question, how to let a language model answer, and what the answer rests on.

- [Pick a method](#-pick-a-method)
- [The knowledge view](#-the-knowledge-view)
- [Ask with a query](#-ask-with-a-query)
- [Let a model write the query](#-let-a-model-write-the-query)
- [Find what bears on a question](#-find-what-bears-on-a-question)
- [Let a model read what was found](#-let-a-model-read-what-was-found)
- [Check what a text says](#-check-what-a-text-says)
- [Look things up in Wikidata, offline](#-look-things-up-in-wikidata-offline)
- [How well it works](#-how-well-it-works)

**In one minute:**

- **Every answer shows its grounds:** the query that gave it, or the ids of the facts and passages it was read from.
- **No answer is an answer:** `unanswerable` means the graph does not hold what was asked; `failed` means no usable answer was produced, which says nothing about the graph.
- **Nothing can change the graph:** every query goes through an engine that only reads.

## 🧭 Pick a method

| You want to | Use | It needs |
|---|---|---|
| ask something you can write as a query | a query engine, or `QueryableGraph` | nothing |
| count, compare, sort or list in plain words | `text_to_query_answerer` | a language model |
| get a business figure by its agreed definition | `semantic_layer_answerer` ([governance.md](governance.md)) | defined terms and a language model |
| know whether a statement is true | `fact_lookup_verifier`, or `grounded_text_verifier` for whole sentences | nothing, or a language model |
| get something that is written down in a fact or a text | `retrieval_answerer` | a language model and an embedding model |
| give your own model or agent the right facts | a retriever and `write_context` | an embedding model |
| know which real-world thing a name means | `wikidata_slice` | a slice, fetched once |

[Notebook 12](../notebooks/12_graph_retrieval_and_question_answering.ipynb) goes from a small database to answers, [notebook 13](../notebooks/13_governed_answers_agents_and_memory.ipynb) has the terms and the checking of statements, and [notebook 08](../notebooks/08_relation_extraction_and_entity_linking.ipynb) looks names up in Wikidata.

## 👓 The knowledge view

- **A built graph holds more than knowledge:** mentions, claims, documents, evidence and merge decisions, so that every fact can be traced.
- **`knowledge_view(graph)`** keeps the entities, your own properties and the relationships between them, and gives every entity a readable name. Everything on this page starts from it.
- **The built graph stays as it is:** the view is a copy.

## 🔎 Ask with a query

`QueryableGraph.of(graph, "cypher")` loads the view into an engine in this process; `"sparql"` does the same for SPARQL.

```python
from knowledge_graphs.capabilities.graph_query.knowledge import QueryableGraph

music = QueryableGraph.of(graph)
query = "MATCH (a:Album)-[:has_artist]->(r:Artist {Name: 'Queen'}) RETURN a.Title"
music.schema.problems(query, "cypher")   # names the graph does not have; [] when all is well
music.unknown_values(query)              # texts that are not stored where the query looks for them
music.engine.execute(query).rows
```

| | Cypher | SPARQL |
|---|---|---|
| An entity type `Album` | a label, `(a:Album)` | a class, `?a a kg:Album`, with `PREFIX kg: <urn:kg:schema:>` |
| A property `Title` | `a.Title` | `?a kg:Title ?title` |
| A relationship | `(a)-[:has_artist]->(r)` | `?a kg:has_artist ?r` |
| Properties of a relationship | `r.since` | left out, because a triple cannot hold them |
| Letter case of names | does not matter | matters |

A node with several labels counts as its first one. To query a graph that is stored in Neo4j or Ladybug, use `neo4j_cypher_engine` or `ladybug_cypher_engine`, which read the stored layout.

## 🤖 Let a model write the query

![How a question becomes a query and an answer: read the question, let a model write a query, check its names, check its values, run it read-only, and answer with its grounds; what is wrong goes back to the model](images/question-to-answer.svg)

```python
from knowledge_graphs.capabilities.kgqa.text_to_query import TextToQueryAnswerer
from knowledge_graphs.llm import LLM

answer = TextToQueryAnswerer(music, LLM("ollama", "qwen3:8b")).answer("How many albums did Queen make?")
answer.status, answer.text, answer.query, answer.reason
```

A wrong query rarely fails. It finds nothing, or counts nothing and answers 0, which reads like a fact. So these are checked before and after it runs:

| Check | What happens |
|---|---|
| A relationship is written backwards | it is turned round, where it joins the two types in one direction only |
| A type, property or relationship does not exist | goes back to the model with the closest names and what does join the two types |
| A text is not stored, or is stored under another property | goes back with the closest values and where they are |
| Two parts of the query share no variable | goes back: every row of one would be paired with every row of the other |
| The query would write, call a procedure or reach another server | refused, and goes back |
| The query finds nothing or counts 0 | asked once more; if the model stands by it, the answer carries the doubt in `reason` |
| The query looks for a text the question does not mention, or ignores one it names | the same |

- **Read `reason` as well as `status`:** an answer with a reason is one the checks had doubts about.
- **What no check can see:** a query that is valid and answers another question, such as tracks *composed by* someone for tracks *of* someone.

## 🧲 Find what bears on a question

A `KnowledgeIndex` holds the facts of the view and passages of text. Every retriever selects from it and writes nothing itself, and all return the same `Context`, so they can be swapped.

| Retriever | How it chooses | Good for |
|---|---|---|
| `passage_retriever` | passages closest in meaning; never looks at the graph | the control the others have to beat |
| `hybrid_retriever` | joins the rankings by meaning, by words and by the graph | questions of unknown kind |
| `neighbourhood_retriever` | facts within two steps of the entities the question names, closest in meaning first | questions about a named thing |
| `pagerank_retriever` | a random walk from those entities, after HippoRAG | facts several steps away |
| `community_retriever` | summaries of groups of closely linked entities, after GraphRAG | questions about the whole |

- **Cut documents first:** `sentence_chunker` makes passages that end at a sentence and remember their place in the document.
- **`write_context`** numbers what was found, stops at a token limit, and says what each number stands for. It writes facts as sentences, triples, a table or JSON.
- **Summaries are checked:** a community summary that holds a name or number its facts do not have is replaced by the facts themselves.
- **Which one to use:** measured on 600 questions that need more than one text, with a graph built from those texts by `gliner_relation_extractor` and `llama3.1:8b` reading 500 tokens ([Q1](improvement-plan.md#the-test-run-of-q1-version-2-2026-12-24)):

| Retriever | Against the closest passages, in points of answer F1 |
|---|---|
| `pagerank_retriever` | 🟢 5.1 better, the only one that helps |
| `neighbourhood_retriever` | ⚪ no real difference |
| `hybrid_retriever` with the graph | ⚪ no real difference |
| `hybrid_retriever` without a graph | 🟡 3.3 behind, too close to call |
| `community_retriever` | not measured: it is made for questions about a whole collection |

- **The facts matter more than the search:** with a graph of the right facts, `neighbourhood_retriever` was 29.7 points better. Questions that one text answers have not been measured.

## 📚 Let a model read what was found

```python
from knowledge_graphs.capabilities.graphrag.index import KnowledgeIndex
from knowledge_graphs.capabilities.graphrag.retrievers import NeighbourhoodRetriever
from knowledge_graphs.capabilities.kgqa.retrieval import RetrievalAnswerer

retriever = NeighbourhoodRetriever(KnowledgeIndex(graph, passages))
answer = RetrievalAnswerer(retriever, LLM("ollama", "qwen3:8b")).answer("Which artist made the album Facelift?")
answer.text, answer.evidence
```

- **Each part of the answer is looked up** in the text the model was given. A part that is not there makes the answer `failed`.
- **It cannot count:** it sees at most the facts retrieved. For "how many" and "which has the most", use `text_to_query_answerer`.

## 🔬 Check what a text says

Every claim gets one of three verdicts. *Unknown* means that the graph does not settle it, which says nothing against the claim: most of what is true is in no graph.

```python
from knowledge_graphs.capabilities.fact_verification.grounding import GroundedTextVerifier
from knowledge_graphs.capabilities.fact_verification.lookup import FactLookupVerifier
from knowledge_graphs.capabilities.fact_verification.port import Claim

lookup = FactLookupVerifier(KnowledgeIndex(graph), single_valued=["has artist"], phrases={"has artist": ["is by"]})
lookup.verify(Claim("Facelift", "is by", "Queen"))        # refuted: the graph states another artist
report = GroundedTextVerifier(lookup, LLM("ollama", "qwen3:8b")).check("Facelift is by Alice In Chains. Jazz is by Queen, and so is The Wall.")
[verdict.outcome for verdict in report.verdicts]
```

| | `fact_lookup_verifier` | `grounded_text_verifier` |
|---|---|---|
| Reads | a subject, a relation and an object | sentences |
| *Supported* | the graph states the fact | the model says so, and the graph states a fact for every name and number in the sentence |
| *Refuted* | the graph states another value for a relation of which a thing has one | the model says so, and a lookup finds such another value |
| Otherwise | *unknown* | *unknown* |

- **Say which relations have one value** (`single_valued`), or nothing can be refuted: a second genre does not contradict the first, a second birth date does. In a graph built from tables, every foreign key is such a relation.
- **`complete`** names relations the graph knows everything about. For those, a missing fact refutes a claim.
- **What it is for:** checking a model's own answer before anyone sees it.

## 🌐 Look things up in Wikidata, offline

- **`wikidata_slice`** answers from a file: names and aliases, descriptions, types and statements of a fixed set of entities. The same question always gets the same answer, and no name leaves the machine.
- **As a linker's source:** `WikidataLinker(reference=…)` links against the slice where it would otherwise call the live service.
- **Fetch it once** with [`fetch_wikidata_slice.py`](../scripts/fetch_wikidata_slice.py). The copy stays in `data/external/` and is not in Git.
- **What the copy holds:** version 1 has 500 entities, fetched for 149 names; its card in [`benchmarks/reference_graphs.yaml`](../benchmarks/reference_graphs.yaml) pins the file.
- **How close it is to the live search:** of the 144 names that Wikidata's search knew, both put the same entity first for 131, and the copy had the live search's first choice among its first five for 142. The copy was made from those same searches, so other names will do worse.
- **The limit:** it knows only the entities it was fetched for. A name it does not find may well be in Wikidata.

## 📏 How well it works

One development check so far, on a graph built from the [Chinook](benchmarks.md#️-the-datasets) sample database: 62 questions, with gold answers from SQL run on the database itself. It is **not a benchmark**: one small database, and questions written by the author of the code.

| `text_to_query_answerer` | Right | No answer | Wrong, with a warning | Wrong, unnoticed |
|---|---|---|---|---|
| `qwen3:8b`, Cypher | 57 of 62 | 5 | 0 | 0 |
| `qwen3:8b`, SPARQL | 56 of 62 | 2 | 3 | 1 |
| `qwen3:1.7b`, Cypher | 35 of 62 | 18 | 1 | 8 |

- **42 of the 62 questions shaped the code.** The other 20 were written afterwards; asked once, `qwen3:8b` got 17 right in Cypher and 16 in SPARQL. The SPARQL misses then led to more fixes, so the table counts 18 for it. One gold answer was wrong at first and is corrected; both runs had missed that question either way.
- **The model matters more than the checks:** the small one writes valid queries that answer another question.
- **Run it yourself:** `python scripts/check_question_answering.py --model qwen3:8b --language cypher`

A second check has 45 claims about the same database, a third each supported, refuted and unknown, with verdicts read off the database by the author of the verifiers:

| Verifier | Right | Left open | Settled wrongly |
|---|---|---|---|
| `fact_lookup_verifier` | 45 of 45 | 0 | 0 |
| `grounded_text_verifier`, `qwen3:8b` | 40 of 45 | 5 | 0 |
| `grounded_text_verifier`, `qwen3:1.7b` | 28 of 45 | 17 | 0 |

- **These claims shaped the code as well.** The first row mostly shows that the wordings were declared.
- **Run it yourself:** `python scripts/check_fact_verification.py --model qwen3:8b`

[governance.md](governance.md#-how-well-it-works) has the check of the business terms, and [agents.md](agents.md#-how-well-the-memory-works) that of the memory.

<!-- pager -->

---

← [🏗️ What happens in a construction run](construction.md) · ↑ [📖 Guide](README.md) · [🏛️ Governing what a graph answers](governance.md) →

<!-- /pager -->
