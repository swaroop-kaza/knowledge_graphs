<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · **[📖 Guide](README.md)**

<!-- /nav -->

# 🏛️ Governing what a graph answers

This page is about the layer between a graph and the people or programs that ask it: what the words of the business mean, who may read what, and what is on record afterwards.

**In one minute:**

- **One meaning per word:** *revenue* is defined once, checked against the graph, and computed the same way for everyone who asks.
- **Rules are data:** a policy is a versioned file; the same rules bind the terms, the graph itself and the tools of an agent.
- **Everything is on record:** who asked what, which rule of which version decided, and when, in a log that shows tampering.

![How a business question is answered under a policy: ask in defined terms, read the request, ask the policies, write and run one query, and answer with the definition, the query, the sources and the id of the decision](images/governed-answer.svg)

- [Define the terms](#-define-the-terms)
- [Ask in terms](#-ask-in-terms)
- [Ask in plain words](#-ask-in-plain-words)
- [Decide who may read what](#-decide-who-may-read-what)
- [Read the log](#-read-the-log)
- [Publish a catalogue](#-publish-a-catalogue)
- [How well it works](#-how-well-it-works)
- [Limits](#-limits)

[Notebook 13](../notebooks/13_governed_answers_agents_and_memory.ipynb) runs everything on this page on a small shop.

## 📖 Define the terms

A term is a **measure** (a total over the entities of one type) or a **dimension** (what a measure is split or filtered by). [`music_shop.yaml`](../examples/semantic_layer/music_shop.yaml) defines 16 of them over the Chinook sample database.

```yaml
terms:
  - name: revenue
    kind: measure
    meaning: What customers paid for tracks, added up line by line
    of: InvoiceLine
    value: UnitPrice * Quantity
    total: sum
    unit: USD
    synonyms: [sales, turnover]
    owner: Finance
  - name: support agent
    kind: dimension
    meaning: The employee who looks after the customer
    of: Employee
    via: [support_rep]
```

| Field | For | What it says |
|---|---|---|
| `name`, `synonyms` | both | what people call it; a name or synonym that already means something else is refused |
| `meaning` | both | the definition in a sentence; a language model reads it too |
| `of` | both | the type of entity that is counted, added up or split by |
| `value` | both | a property; for a measure also a calculation with `+ - * /` over properties that hold numbers |
| `total` | measure | `sum`, `average`, `lowest` or `highest` of the value; without a value, entities are counted |
| `where` | measure | a filter that always applies, such as `country = 'USA'` |
| `unit` | measure | shown with every answer |
| `part` | dimension | `year`, `month` or `day` of a date |
| `via` | dimension | relationships the way there has to follow, for when there are several ways |
| `owner` | both | who answers for the definition; `gaps()` lists the terms without one |

A definition is checked when it is loaded, and the message says what would fit:

- **The type and the property exist,** and a value that is added up holds numbers.
- **There is one way** from what is measured to the dimension. If there are several of the same length, `via` has to choose.
- **Nothing is counted twice:** a split is refused when one entity could fall into several parts, such as albums by the city of their buyers.

## 🧮 Ask in terms

```python
from knowledge_graphs.capabilities.semantic_layer_governance.terms import BusinessSemanticLayer, read_terms

layer = BusinessSemanticLayer(graph, read_terms("examples/semantic_layer/music_shop.yaml"))
answer = layer.ask("revenue by genre where country = 'USA' top 5")
answer.rows, answer.unit, answer.query, answer.sources
```

- **The form of a request:** a measure, then `by` dimensions, `where` conditions, and `top` or `bottom` with a number.
- **A value the graph does not hold** is an error with the closest ones, not an answer of zero.
- **What leads nowhere is still counted,** under `None`, so the parts always add up to the whole.
- **`layer.splits("revenue")`** lists the dimensions a measure can be split by.

## 💬 Ask in plain words

`semantic_layer_answerer` lets a language model turn a question into such a request. The model picks terms; it never writes the query, so it cannot join the wrong things or add up the wrong column.

```python
from knowledge_graphs.capabilities.semantic_layer_governance.questions import SemanticLayerAnswerer
from knowledge_graphs.llm import LLM

answer = SemanticLayerAnswerer(layer, LLM("ollama", "qwen3:8b")).answer("Which genre earned the most in Canada?")
answer.status, answer.text, answer.attempts[-1].query, answer.reason
```

| Doubt | What happens |
|---|---|
| A term, a value or a split does not exist | goes back to the model with what would fit |
| The question names a value that the request ignores | goes back once; if the model insists, the answer carries the doubt in `reason` |
| A name could stand for two things, and the question does not say which | the same |
| The question asks for the least and the request for the top, or it asks for all and the request for a few | the same |
| No term covers the question | `unanswerable` |

## 🔐 Decide who may read what

```yaml
policy_id: music-shop-data
version: "1"
rules:
  - rule_id: read-the-shop
    effect: permit
    actions: [read]
    targets: ["*"]
  - rule_id: customers-are-private
    effect: prohibit
    actions: [read]
    targets: [property:Customer.LastName, property:Customer.Email]
    roles: [agent, analyst]
    why: who a customer is concerns only the support team
```

| Field | What it says |
|---|---|
| `policy_id`, `version`, `owner` | which rules these are. Rules never change under the same version: `PolicyGuard` refuses a file whose version is on record with other rules |
| `effect` | `permit` or `prohibit`. A prohibition beats every permission |
| `actions` | `read`, `write` or `*` |
| `targets` | `type:Customer`, `property:Customer.Email`, `relationship:has_customer`, `term:revenue`, `tool:query_graph`; `*` stands for any text |
| `roles` | whom the rule is about; everyone when left out |
| `duties` | what whoever is permitted must then do; it is passed on with the decision, not enforced |
| `why` | shown to whoever is refused |
| `default` | what holds where no rule does: `prohibit`, unless the policy says otherwise |

The whole file is [`policy.yaml`](../examples/semantic_layer/policy.yaml). The same rules hold in three places:

| Where | What it does with them |
|---|---|
| `policy_guard` | rules on one action and writes the decision down first. Given to the layer as `guard=`, it checks every term and everything the term reads, so a term is no way around a rule about its data |
| `role_graph_view` | makes a copy of the graph without what a role may not read. What is not in the copy cannot be counted, sorted by or guessed from a query |
| `graph_toolbox` | does both for an agent ([agents.md](agents.md)) |

```python
from knowledge_graphs.capabilities.semantic_layer_governance.audit import AuditLog
from knowledge_graphs.capabilities.semantic_layer_governance.policies import PolicyGuard
from knowledge_graphs.domain.policy import Policy, Principal

guard = PolicyGuard([Policy.from_yaml("examples/semantic_layer/policy.yaml")], log=AuditLog("data/processed/decisions.jsonl"))
governed = BusinessSemanticLayer(graph, layer.terms.values(), guard=guard)
governed.ask("revenue by country", Principal("Kim", ("analyst",)))
```

## 📜 Read the log

An `AuditLog` is a file with one JSON record per line. Each record holds:

- **who:** the name and the roles;
- **what:** the action, everything it touches, and the inputs with personal data redacted;
- **why:** for each target the policy, its version and the rule that settled it;
- **when:** the time, and the digest of the record before.

`log.problems()` names every record that was changed, removed or moved. Whoever can rewrite the whole file can also seal it anew, so keep `log.seal`, the last digest, somewhere else.

## 📇 Publish a catalogue

`DcatCatalogue().write(layer, "Music shop")` gives Turtle in the vocabularies that data catalogues exchange: the graph and its sources as DCAT datasets, the terms as SKOS concepts, where they come from in PROV, and the policies in ODRL. It holds names, definitions and rules, and none of the data. Folders and server names are left out of the names of sources.

## 📏 How well it works

One development check on the Chinook graph: 30 business questions, with gold answers from SQL. It is **not a benchmark**: one small database, and terms, questions and code by the same author, who also improved the code on these questions.

| `qwen3:8b` answers | Right | No answer | Wrong, with a warning | Wrong, unnoticed |
|---|---|---|---|---|
| through the terms | 26 of 30 | 1 | 1 | 2 |
| by writing Cypher itself (`text_to_query_answerer`) | 20 of 30 | 9 | 0 | 1 |

- **Whether a semantic layer helps in general** is question [Q2](benchmarks.md#q2-the-semantic-layer) of the benchmark plan, and is not measured yet.
- **Run it yourself:** `python scripts/check_question_answering.py --questions business.yaml --terms --model qwen3:8b`, and without `--terms` for the second row.

## 🚧 Limits

- **Only what is defined can be asked.** For anything else use `text_to_query_answerer` ([questions.md](questions.md#-let-a-model-write-the-query)).
- **A principal is a claim, not a login.** Nothing here checks that Kim is Kim; that is the job of whatever calls the library.
- **The rules bind whoever goes through them.** Someone who holds the graph file or the database password can read everything in it.
- **Node ids stay as they are** in a role's copy, so do not build them from private values.

<!-- pager -->

---

← [💬 Asking a graph questions](questions.md) · ↑ [📖 Guide](README.md) · [🧠 Giving an agent a graph and a memory](agents.md) →

<!-- /pager -->
