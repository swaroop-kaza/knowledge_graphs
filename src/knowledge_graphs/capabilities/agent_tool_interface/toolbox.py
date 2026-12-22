"""The tools themselves: look around a graph, query it, search it, check claims against it, and remember."""

from __future__ import annotations

import json
import logging
import time
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from contextlib import suppress
from dataclasses import dataclass
from datetime import datetime
from functools import partial
from typing import Any, get_args, get_origin

from knowledge_graphs.capabilities.agent_memory.port import Memory
from knowledge_graphs.capabilities.agent_tool_interface.port import ToolDescription, ToolResult
from knowledge_graphs.capabilities.entity_resolution.neural_matching import EmbeddingModelProtocol
from knowledge_graphs.capabilities.fact_verification.lookup import FactLookupVerifier
from knowledge_graphs.capabilities.fact_verification.port import Claim
from knowledge_graphs.capabilities.graph_data_model.knowledge_view import knowledge_view
from knowledge_graphs.capabilities.graph_query.knowledge import QueryableGraph
from knowledge_graphs.capabilities.graph_query.port import QueryLimits
from knowledge_graphs.capabilities.graphrag.index import KnowledgeIndex
from knowledge_graphs.capabilities.graphrag.port import Context, Fact, Passage
from knowledge_graphs.capabilities.graphrag.retrievers import HybridRetriever
from knowledge_graphs.capabilities.privacy_federation.access import RoleGraphView
from knowledge_graphs.capabilities.provenance_versioning.lineage import source_label
from knowledge_graphs.capabilities.semantic_layer_governance.audit import AuditLog
from knowledge_graphs.capabilities.semantic_layer_governance.policies import PolicyGuard
from knowledge_graphs.capabilities.semantic_layer_governance.port import BusinessTerm, TermError
from knowledge_graphs.capabilities.semantic_layer_governance.terms import BusinessSemanticLayer
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.graph_objects import PropertyGraph
from knowledge_graphs.domain.models import JsonDict
from knowledge_graphs.domain.policy import Policy, Principal, Rule, ruling

log = logging.getLogger(__name__)

READ_ONLY = Policy(
    policy_id="read-only", version="1", title="Read everything, change nothing",
    rules=(Rule(rule_id="read", effect="permit", actions=("read",), targets=("*",)),))
"""The policy in force when none is given."""

REMEMBER = Policy(
    policy_id="remember", version="1", title="Add to the memory",
    rules=(Rule(rule_id="remember", effect="permit", actions=("write",), targets=("tool:remember",)),))
"""To add to :data:`READ_ONLY` for an agent that may keep notes. Nothing lets an agent change the graph."""

_JSON_TYPES = {str: "string", int: "integer"}


@dataclass(frozen=True, slots=True)
class ToolLimits:
    """How much one call may take and give. ``characters`` bounds the answer as JSON, about four to a token."""

    rows: int = 50
    characters: int = 12_000
    text: int = 1_000
    argument_characters: int = 10_000
    timeout_seconds: float = 10.0
    path_steps: int = 6


@dataclass(frozen=True, slots=True)
class _Tool:
    run: Callable[..., JsonDict]
    description: str
    parameters: Mapping[str, tuple[Any, str]]  # name: type (``str | None`` if optional), what it is
    writes: bool = False

    @property
    def action(self) -> str:
        return "write" if self.writes else "read"


@variant(
    "agent_tool_interface",
    "mcp_server",
    name="graph_toolbox",
    role="agent_tools",
    kind="deterministic",
    sources=[
        "s272aa43cc30",  # TogoMCP: Natural Language Querying of Life-Science Knowledge Graphs via MCP (2026)
        "s9d1fbee8a75",  # Agentic SPARQL: Evaluating SPARQL-MCP-powered Intelligent Agents (2026)
    ],
)
class GraphToolbox:
    """Tools over one graph for one agent, within the policies in force.

    The graph is cut down to what ``principal`` may read before any tool sees it. Every call is
    checked and written to the log first, then its outcome; a tool the agent may not use is not even
    listed. Without ``policies`` it may read everything and change nothing.

    ``passages`` are source texts, which cannot be cut down property by property. So they are left
    out as soon as a policy hides any part of the graph. A ``memory`` is not cut down either: give each agent its own.
    """

    name = "graph_toolbox"

    def __init__(
        self,
        graph: PropertyGraph,
        *,
        principal: Principal | None = None,
        policies: Iterable[Policy] = (READ_ONLY,),
        log: AuditLog | None = None,
        terms: Iterable[BusinessTerm] = (),
        passages: Iterable[Passage] = (),
        memory: Memory | None = None,
        single_valued: Iterable[str] = (),
        encoder: EmbeddingModelProtocol | None = None,
        limits: ToolLimits | None = None,
    ) -> None:
        self.principal = principal or Principal("agent", ("agent",))
        self.guard = PolicyGuard(policies, log=log)
        self.limits = limits or ToolLimits()
        self.memory = memory
        view = RoleGraphView(self.guard.policies).view(graph, self.principal)
        self.hides = _size(view) != _size(knowledge_view(graph))
        self.index = KnowledgeIndex(view, () if self.hides else passages, encoder=encoder)
        queries = QueryLimits(max_rows=self.limits.rows, timeout_seconds=self.limits.timeout_seconds)
        self.queryable = QueryableGraph.of(view, limits=queries)
        self.layer = self._layer(view, terms, guard=self.guard, limits=queries, built=graph)
        self.verifier = FactLookupVerifier(self.index, single_valued=single_valued)
        self._tools = {name: tool for name, tool in self._all().items()
                       if ruling(self.guard.policies, self.principal, tool.action, f"tool:{name}").effect == "permit"}

    # ----------------------------------------------------------------- the port
    def describe(self) -> tuple[ToolDescription, ...]:
        return tuple(ToolDescription(name, tool.description, _schema(tool), tool.writes) for name, tool in self._tools.items())

    def call(self, tool: str, arguments: Mapping[str, Any] | None = None) -> ToolResult:
        given = dict(arguments or {})
        size = len(json.dumps(given, default=str))
        if size > self.limits.argument_characters:
            given = {"characters": size}
        known = self._all().get(tool)
        decision = self.guard.check(self.principal, known.action if known else "read", [f"tool:{tool}"], given)
        started = time.perf_counter()
        if known is None:
            result = ToolResult(tool, error=f"there is no tool {tool!r}; there is {', '.join(self._tools)}")
        elif decision.effect == "prohibit":
            result = ToolResult(tool, error=decision.reason)
        elif size > self.limits.argument_characters:
            result = ToolResult(tool, error=f"the arguments may have {self.limits.argument_characters} characters, not {size}")
        else:
            result = self._run(tool, known, given)
        self.guard.log.append("call", {
            "tool": tool, "principal": self.principal.name, "decision_id": decision.decision_id, "error": result.error,
            "truncated": result.truncated, "characters": len(json.dumps(result.content, default=str)),
            "seconds": round(time.perf_counter() - started, 3)})
        return result

    def _run(self, name: str, tool: _Tool, given: dict[str, Any]) -> ToolResult:
        if problem := _problem(tool, given):
            return ToolResult(name, error=problem)
        try:
            content = tool.run(**given)
        except (ValueError, PermissionError) as wrong:  # a query, a term or a name that cannot be used; the text says why
            return ToolResult(name, error=str(wrong))
        except Exception as fault:
            log.exception("tool %s failed", name)
            return ToolResult(name, error=f"the tool failed ({type(fault).__name__}); this is a fault of the tool, not of the call")
        return _bounded(name, content, self.limits)

    # ----------------------------------------------------------------- the tools
    def _all(self) -> dict[str, _Tool]:
        entity = (str, "the name of an entity, or its id")
        tools = {
            "describe_graph": _Tool(self._describe_graph, "What is in the graph: the types of entities with their properties, and the "
                                    "relationships between them. Call this first, and before writing a query.", {}),
            "find_entities": _Tool(self._find_entities, "Find entities by name, also when it is not spelled as stored. Gives their ids.", {
                "name": (str, "a name or a part of one"), "type": (str | None, "only entities of this type")}),
            "get_entity": _Tool(self._get_entity, "Everything the graph says about one entity: its values and its relations.", {"entity": entity}),
            "find_path": _Tool(self._find_path, "How two entities are connected: the shortest chain of facts between them.", {
                "start": entity, "end": entity}),
            "query_graph": _Tool(self._query_graph, "Run one read-only Cypher query, to count, compare or list. Names must be those of "
                                 f"describe_graph. At most {self.limits.rows} rows come back.", {"query": (str, "the Cypher query")}),
            "search": _Tool(self._search, "Search by meaning: the facts and source passages closest to a question, each with an id to cite.", {
                "question": (str, "what you want to know, as a sentence")}),
            "verify_claim": _Tool(self._verify_claim, "Check a statement before you make it. The answer is supported, refuted or unknown; "
                                  "unknown means that the graph does not settle it.", {
                "subject": (str, "what the statement is about"), "relation": (str, "a property or relationship, such as 'has artist'"),
                "object": (str, "the value or entity it states")}),
        }
        if self.layer is not None:
            tools["list_terms"] = _Tool(partial(self._list_terms, self.layer), "The business terms: what each measure and dimension means.", {})
            tools["ask_terms"] = _Tool(partial(self._ask_terms, self.layer), "Get a business figure by its official definition. Prefer this to a query of your "
                                       "own for any measure in list_terms.", {
                "request": (str, "a line such as: revenue by genre where country = 'USA' top 5")})
        if self.memory is not None:
            tools["recall"] = _Tool(partial(self._recall, self.memory), "What earlier conversations said that bears on a question.", {
                "question": (str, "what you want to remember"), "as_of": (str | None, "a date such as 2024-05-01, to ask what held then")})
            tools["remember"] = _Tool(partial(self._remember, self.memory), "Keep something the user said for later conversations. Write whole sentences with names.", {
                "text": (str, "what to remember")}, writes=True)
        return tools

    def _describe_graph(self) -> JsonDict:
        schema = self.queryable.schema
        return {
            "types": {name: {"count": schema.counts[name],
                             "properties": [f"{field.name} ({field.kind}), such as {', '.join(field.examples)}" for field in fields]}
                      for name, fields in schema.fields.items()},
            "relationships": [f"({link.source})-[:{link.name}]->({link.target}), {link.count} of them" for link in schema.links]}

    def _find_entities(self, name: str, type: str | None = None) -> JsonDict:
        from rapidfuzz import fuzz, process, utils

        names = self._of_type(type)
        exact = [entity for entity in self.index.called(name) if entity in names]
        close = process.extract(name, names, scorer=fuzz.WRatio, processor=utils.default_process, limit=self.limits.rows, score_cutoff=70)
        found = dict.fromkeys([*exact, *(entity for _, _, entity in close)])
        return {"entities": [self._named(entity) for entity in found]}

    def _get_entity(self, entity: str) -> JsonDict:
        found = self._entities(entity)
        if len(found) > 1:
            return {"note": f"{len(found)} entities are called {entity!r}; ask again with an id", "entities": [self._named(item) for item in found]}
        relations: dict[str, list[str]] = defaultdict(list)
        values: dict[str, list[str]] = defaultdict(list)
        for fact in (self.index.facts[item] for item in self.index.facts_of[found[0]]):
            if fact.object_id is None:
                values[fact.predicate].append(fact.object)
            elif fact.subject_id == found[0]:
                relations[f"{fact.predicate} (this) -> "].append(f"{fact.object} [{fact.object_id}]")
            else:
                relations[f"{fact.predicate} (this) <- "].append(f"{fact.subject} [{fact.subject_id}]")
        return {**self._named(found[0]), "values": {key: items[0] if len(items) == 1 else items for key, items in values.items()},
                "relations": {key.strip(): items for key, items in relations.items()}}

    def _find_path(self, start: str, end: str) -> JsonDict:
        starts, ends = self._entities(start), set(self._entities(end))
        came: dict[str, tuple[str, Fact] | None] = dict.fromkeys(starts)
        frontier = starts
        for _ in range(self.limits.path_steps):
            if reached := next((entity for entity in frontier if entity in ends), None):
                break
            beyond = []
            for entity in frontier:
                for fact in (self.index.facts[item] for item in self.index.facts_of[entity]):
                    other = fact.object_id if fact.subject_id == entity else fact.subject_id
                    if other is not None and other not in came:
                        came[other] = (entity, fact)
                        beyond.append(other)
            frontier = beyond
        else:
            reached = next((entity for entity in frontier if entity in ends), None)
        if reached is None:
            return {"facts": [], "note": f"nothing connects them within {self.limits.path_steps} steps"}
        chain: list[Fact] = []
        while (step := came[reached]) is not None:
            reached = step[0]
            chain.insert(0, step[1])
        return {"facts": [_fact(fact) for fact in chain]}

    def _query_graph(self, query: str) -> JsonDict:
        engine, schema = self.queryable.engine, self.queryable.schema
        if problems := schema.problems(query, engine.language):
            raise ValueError("; ".join(problems))
        found = engine.execute(query)
        unknown = self.queryable.unknown_values(query)
        return {"columns": list(found.columns), "rows": [list(row) for row in found.rows], "more": found.truncated,
                **({"note": "; ".join(unknown)} if unknown else {})}

    def _search(self, question: str) -> JsonDict:
        return _found(HybridRetriever(self.index).retrieve(question))

    def _verify_claim(self, subject: str, relation: str, object: str) -> JsonDict:
        verdict = self.verifier.verify(Claim(subject, relation, object))
        return {"verdict": verdict.outcome, "reason": verdict.reason, "evidence": list(verdict.evidence)}

    def _list_terms(self, layer: BusinessSemanticLayer) -> JsonDict:
        return {"terms": [{"name": term.name, "kind": term.kind, "meaning": term.meaning, **({"unit": term.unit} if term.unit else {}),
                           **({"goes_with": layer.splits(term.name)} if term.kind == "measure" else {})}
                          for term in layer.open_to(self.principal)]}

    def _ask_terms(self, layer: BusinessSemanticLayer, request: str) -> JsonDict:
        found = layer.ask(request, self.principal)
        return {"request": str(found.request), "rows": [list(row) for row in found.rows], "unit": found.unit, "sources": sorted(set(map(source_label, found.sources))),
                "more": found.truncated}

    def _recall(self, memory: Memory, question: str, as_of: str | None = None) -> JsonDict:
        return _found(memory.search(question, as_of=as_of))

    def _remember(self, memory: Memory, text: str) -> JsonDict:
        added = memory.add_episode(text, actor=self.principal.name)
        return {"episode": added.episode.episode_id, "facts": len(added.facts)}

    # ----------------------------------------------------------------- parts
    def _layer(self, view: PropertyGraph, terms: Iterable[BusinessTerm], **options: Any) -> BusinessSemanticLayer | None:
        """The terms this agent's part of the graph can answer. A term over hidden data is left out as if it did not exist."""

        waiting = list(terms)
        if not waiting:
            return None
        if not self.hides:
            return BusinessSemanticLayer(view, waiting, **options)
        layer = BusinessSemanticLayer(view, **options)
        fitted = True
        while fitted:  # a term may rest on one that comes after it
            fitted = False
            for term in list(waiting):
                with suppress(TermError):
                    layer.register([term])
                    waiting.remove(term)
                    fitted = True
        return layer

    def _entities(self, name: str) -> list[str]:
        if name in self.index.names:
            return [name]
        if found := list(self.index.called(name)):
            return found
        close = [f"{item['name']} [{item['id']}]" for item in self._find_entities(name)["entities"][:3]]
        raise ValueError(f"no entity is called {name!r}" + (f"; the closest are {', '.join(close)}" if close else ""))

    def _of_type(self, wanted: str | None) -> dict[str, str]:
        if wanted is None:
            return dict(self.index.names)
        types = {label.casefold(): label for labels in self.index.types.values() for label in labels}
        if wanted.casefold() not in types:
            raise ValueError(f"there is no type {wanted!r}; there is {', '.join(sorted(types.values()))}")
        return {entity: name for entity, name in self.index.names.items() if types[wanted.casefold()] in self.index.types[entity]}

    def _named(self, entity: str) -> JsonDict:
        return {"id": entity, "name": self.index.names[entity], "type": ", ".join(sorted(self.index.types[entity]))}


def _size(graph: PropertyGraph) -> tuple[int, ...]:
    return (len(graph.nodes), len(graph.edges), sum(len(item.properties) for item in (*graph.nodes, *graph.edges)))


def _found(context: Context) -> JsonDict:
    return {"facts": [_fact(fact) for fact in context.facts],
            "passages": [{"id": item.passage_id, "text": item.text, "source": item.source_id} for item in context.passages]}


def _fact(fact: Fact) -> JsonDict:
    return {"id": fact.fact_id, "fact": fact.sentence()}


def _schema(tool: _Tool) -> JsonDict:
    return {"type": "object", "additionalProperties": False,
            "properties": {name: {"type": _JSON_TYPES[_plain(kind)], "description": meaning} for name, (kind, meaning) in tool.parameters.items()},
            "required": [name for name, (kind, _) in tool.parameters.items() if not get_origin(kind)]}


def _plain(kind: Any) -> type:
    return get_args(kind)[0] if get_origin(kind) else kind


def _problem(tool: _Tool, given: Mapping[str, Any]) -> str:
    """What is wrong with the arguments, or an empty text."""

    wanted = ", ".join(tool.parameters) or "none"
    if unknown := sorted(set(given) - set(tool.parameters)):
        return f"unknown argument {', '.join(unknown)}; the arguments are: {wanted}"
    for name, (kind, meaning) in tool.parameters.items():
        value = given.get(name)
        if value is None and get_origin(kind):
            continue
        if not isinstance(value, _plain(kind)) or not str(value).strip():
            return f"{name} is needed: {meaning}"
    return ""


def _bounded(tool: str, content: JsonDict, limits: ToolLimits) -> ToolResult:
    """The content as plain JSON values, with long texts cut and the longest lists shortened until it fits."""

    left_out = 0

    def plain(value: Any) -> Any:
        nonlocal left_out
        if isinstance(value, Mapping):
            return {str(key): plain(item) for key, item in value.items()}
        if isinstance(value, Sequence) and not isinstance(value, str):
            left_out += max(0, len(value) - limits.rows)
            return [plain(item) for item in value[: limits.rows]]
        if isinstance(value, str) and len(value) > limits.text:
            left_out += 1
            return f"{value[:limits.text]}…"
        return value.isoformat() if isinstance(value, datetime) else value

    def lists(value: Any) -> Iterable[list[Any]]:
        if isinstance(value, list):
            yield value
        for item in value.values() if isinstance(value, dict) else value if isinstance(value, list) else ():
            yield from lists(item)

    found = {key: value for key, value in plain(content).items() if key != "more"}
    while len(json.dumps(found, default=str)) > limits.characters:
        longest = max(lists(found), key=lambda items: len(json.dumps(items, default=str)) if len(items) > 1 else 0, default=[])
        if len(longest) < 2:
            return ToolResult(tool, {"note": "the answer is too long to show; ask for less"}, truncated=True)
        keep = len(longest) // 2
        left_out += len(longest) - keep
        del longest[keep:]
    more = bool(content.get("more"))
    if more or left_out:
        note = "there are more rows; ask for a count, a filter or a smaller part" if more and not left_out else f"{left_out} items were left out or cut"
        found["note"] = "; ".join(filter(None, (str(found.get("note", "")), note)))
    return ToolResult(tool, found, truncated=more or left_out > 0)


__all__ = ["READ_ONLY", "REMEMBER", "GraphToolbox", "ToolLimits"]
