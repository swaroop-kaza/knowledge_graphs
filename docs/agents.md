<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · **[📖 Guide](README.md)**

<!-- /nav -->

# 🧠 Giving an agent a graph and a memory

This page connects an agent, such as an assistant in an editor or a chat program, to a graph: which tools it gets, what keeps them safe, and how it remembers what people told it.

**In one minute:**

- **One command:** `kg-mcp graph.json` serves a graph to any program that speaks the Model Context Protocol (MCP).
- **Safe by default:** the tools only read, every answer has a size limit, and every call is written down.
- **A memory with dates:** a new job or a new home ends the fact before it and keeps it, so the past can still be asked about, and anything can be forgotten for good.

![What happens when an agent calls a tool: the call is ruled on and written down, the tool sees only what the role may see, runs within limits, and returns an answer with ids to cite or an error that says how to do better](images/agent-access.svg)

- [Connect an agent](#-connect-an-agent)
- [The tools](#-the-tools)
- [What keeps it safe](#-what-keeps-it-safe)
- [Remember conversations](#-remember-conversations)
- [Facts with two times](#-facts-with-two-times)
- [How well the memory works](#-how-well-the-memory-works)
- [Limits](#-limits)

[Notebook 13](../notebooks/13_governed_answers_agents_and_memory.ipynb) runs everything on this page inside one process.

## 🔌 Connect an agent

Build a graph, then name the command in the settings of the agent's program. The program starts it itself:

```bash
kg-construct --input examples/data_to_kg/sample.csv --source-type csv --output data/processed/people.json
```

```json
{"mcpServers": {"people": {"command": "/path/to/.venv/bin/kg-mcp", "args": ["/path/to/data/processed/people.json", "--log", "/path/to/calls.jsonl"]}}}
```

| Option | Effect |
|---|---|
| `--terms FILE` | adds the business terms in the file, with the tools `list_terms` and `ask_terms` ([governance.md](governance.md#-define-the-terms)) |
| `--policy FILE` | the rules in force, instead of "read everything"; may be repeated ([governance.md](governance.md#-decide-who-may-read-what)) |
| `--name`, `--role` | who the calls are logged as, and the role the rules know it by (`agent` unless given) |
| `--single-valued RELATION` | a relation of which a thing has only one, so that `verify_claim` can refute; may be repeated |
| `--memory FILE` | remembers conversations in this file and adds the tool `recall`; `--memory-model` names the Ollama model that reads them |
| `--remember` | lets the agent add to that memory itself, with the tool `remember` |
| `--log FILE` | keeps the log of calls and decisions in this file |

From Python, `GraphToolbox(graph, …)` holds the same tools, `.describe()` lists them and `.call(name, arguments)` runs one.

## 🧰 The tools

| Tool | What the agent gets |
|---|---|
| `describe_graph` | the types with their properties and examples, and the relationships between them |
| `find_entities` | entities by name, also when it is spelled differently |
| `get_entity` | everything the graph says about one entity |
| `find_path` | the shortest chain of facts between two entities |
| `query_graph` | the rows of a read-only Cypher query |
| `search` | the facts and passages closest in meaning to a question, with ids to cite |
| `verify_claim` | whether the graph supports or refutes a statement, or does not settle it |
| `list_terms`, `ask_terms` | the business terms, and a figure by its official definition; only with terms |
| `recall`, `remember` | what earlier conversations said, and a way to add to it; only with a memory |

An error is written for a model to act on: it names the closest match, the arguments there are, or what to ask instead.

## 🔒 What keeps it safe

| Risk | What is done |
|---|---|
| The agent changes the graph | no tool can. Queries go through an engine that refuses to write, call a procedure or reach another server |
| It reads what it should not | the graph is cut down to its role before any tool sees it, and a tool the rules do not permit is not listed |
| It gives away a hidden value by counting or sorting | the value is not in the copy it queries |
| Source texts hold what the graph hides | they are left out as soon as the rules hide any part of the graph |
| An answer floods the agent's context | `ToolLimits` bounds rows, characters and seconds; an answer that was cut says so |
| Nobody knows what it did | each call and its outcome is in the log, with the rule that allowed it |
| Text in the graph tells the agent what to do | the server tells the agent to treat it as data. That is advice to a model and not a barrier, so give the agent no other tool you would not trust such a text with |

- **Who may start it has its rights:** the server opens no port and has no login. It runs as the user whose program started it.
- **Turn on `--remember` with care:** what one conversation plants in the memory, a later one will read.

## 💾 Remember conversations

```python
from knowledge_graphs.capabilities.agent_memory.memory import TemporalAgentMemory
from knowledge_graphs.llm import LLM

memory = TemporalAgentMemory.with_llm(LLM("ollama", "qwen3:8b"), path="data/processed/memory.json")
memory.add_episode("I work at Northwind and I live in Porto.", time="2023-01-09", actor="Ada")
memory.add_episode("I moved to Lisbon last month.", time="2023-06-05", actor="Ada")
memory.search("Where does Ada live?", as_of="2023-03-01").facts   # Ada lives in Porto (since 2023-01-09 until 2023-05-01)
memory.forget(about="Northwind")
```

| Someone says | What the memory makes of it |
|---|---|
| "I live in Porto" | a fact about whoever said it, true from the day it was said |
| "I work there since 2019", "from May to July", "last month" | the same with the stated time, counted from the day it was said |
| "I moved to Lisbon" | the old home ends when the new one begins; both are kept |
| "I left Northwind", "I no longer work there" | the fact ends. Whether a past tense ends or begins something is one yes-or-no question to the model, unless the sentence is plain |
| the same thing again | another source for the fact, not a second fact |
| "ACME Ltd" after "Acme" | the same company; give another `resolver=` to be more or less generous |
| something no relation fits | no fact, but the episode is kept and found by `search` |

- **Every fact names the episodes it came from,** and `search` returns those too, so a model can read the words themselves.
- **What can be remembered** is set by `relations=`: each relation with the types it may join. A fact that joins others is not believed. The default covers work, home, likes, belongings and acquaintances.
- **`forget` erases:** the episode, its text and all that followed from it. What another episode also said stays. Only the number of episodes and the date are kept.
- **One file:** it holds what was said in plain text, so keep it as safe as the conversations themselves.

## ⏳ Facts with two times

The memory rests on `bitemporal_fact_store`, which is useful by itself wherever facts change. It keeps when a fact **held** and when it was **recorded**, and deletes neither.

| Question | Call |
|---|---|
| Where did Ruth live in March? | `store.as_of("2024-03")` |
| Where did we believe in March that she lived? | `store.as_of("2024-03", known="2024-03")` |
| How has it changed? | `store.history("Ruth", "lives_in")` |
| What did the whole graph look like then? | `store.graph("2024-03", names=…)`, for any retriever or query engine |

For a relation in `single_valued`, a later value ends the one before it, one that arrives late is given the time before what is already known, and another value for the very same start is a correction.

## 📏 How well the memory works

One development check: [eleven statements](../examples/agent_memory/conversations.yaml) by two people over two years, and 20 questions of the kind "where did Ben work on that date?". It is **not a benchmark**: the statements are few and plain, and the memory was improved on them by the author of both.

| Model that reads the statements | Right | Missing | Wrong |
|---|---|---|---|
| `qwen3:8b` | 20 of 20 | 0 | 0 |
| `qwen3:1.7b` | 17 of 20 | 3 | 0 |

- **How it compares** with sending the whole conversation to the model is question [T1](benchmarks.md#t1-token-optimisation-context-graphs) of the benchmark plan, and is not measured yet.
- **Run it yourself:** `python scripts/check_agent_memory.py --model qwen3:8b`

## 🚧 Limits

- **English:** the words for time and for the past are English.
- **Names are found by their capitals.** "I like chess" gives no fact, and the episode is still found by meaning. With `mentions=None` the model looks for the names itself, which found fewer of them in the check above.
- **One name is one thing.** Two people called Ben are one person to the memory.
- **Sentences are read alone,** so "He moved there in May" gives no fact.
- **It loads into this process** and searches every episode, which is meant for the conversations of one agent, not of a company.

<!-- pager -->

---

← [🏛️ Governing what a graph answers](governance.md) · ↑ [📖 Guide](README.md) · [⌨️ Commands](commands.md) →

<!-- /pager -->
