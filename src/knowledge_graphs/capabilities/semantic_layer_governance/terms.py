"""Business terms over a graph: every request in those terms becomes one checked query."""

from __future__ import annotations

import ast
import re
from collections import defaultdict
from collections.abc import Iterable, Mapping
from contextlib import suppress
from dataclasses import dataclass, replace
from functools import cached_property
from pathlib import Path
from typing import Any

import yaml

from knowledge_graphs.capabilities.graph_data_model.knowledge_view import entity_types, local_name
from knowledge_graphs.capabilities.graph_query.knowledge import (
    NODE_KEY,
    Field,
    Link,
    QueryableGraph,
    plain_name,
    quoted,
)
from knowledge_graphs.capabilities.graph_query.port import QueryLimits
from knowledge_graphs.capabilities.provenance_versioning.lineage import origins
from knowledge_graphs.capabilities.semantic_layer_governance.policies import Decision, PolicyGuard
from knowledge_graphs.capabilities.semantic_layer_governance.port import (
    BusinessTerm,
    Condition,
    Request,
    ResolvedTerm,
    TermAnswer,
    TermError,
    conditions,
)
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.graph_objects import PropertyGraph
from knowledge_graphs.domain.policy import Policy, Principal, Rule, ruling

_TOTALS = {"sum": "sum", "average": "avg", "lowest": "min", "highest": "max"}
_PARTS = {"year": 4, "month": 7, "day": 10}
_SIGNS: Mapping[type[ast.operator], str] = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/"}


@dataclass(frozen=True, slots=True)
class _Way:
    """How to get from what is measured to a dimension: each link, and whether it is followed as it points."""

    steps: tuple[tuple[Link, bool], ...]

    @property
    def end(self) -> str:
        link, forward = self.steps[-1]
        return link.target if forward else link.source

    def pattern(self, alias: str) -> str:
        text = "(m)"
        for place, (link, forward) in enumerate(self.steps, start=1):
            name = alias if place == len(self.steps) else f"{alias}_{place}"
            arrow = f"-[:{quoted(link.name)}]->" if forward else f"<-[:{quoted(link.name)}]-"
            text += f"{arrow}({name}:{quoted(link.target if forward else link.source)})"
        return text


@variant(
    "semantic_layer_governance",
    "semantic_layer",
    name="business_semantic_layer",
    role="semantic_layer",
    kind="ontology",
    sources=[
        "s5b7ee875aed",  # Semantic Layers Reimagined: Building Knowledge Graphs for Next-Generation Business Intelligence (2023)
        "s37b78550130",  # Grounding AI Agents in Business Meaning: Semantic Layers, Ontologies, and MCP Elicitation in Practice (2026)
        "sec20eb7d5e9",  # Ontology vs Knowledge Graph vs Semantic Layer, Shown on One Subscription Business (2026)
    ],
)
class BusinessSemanticLayer:
    """Definitions of business terms, checked against the graph, and answers computed from them.

    A name means one thing: a second definition of a name or synonym is refused. A measure is
    split only along relationships that lead to at most one entity at each step, so nothing is
    counted twice and the parts add up to the whole; entities that lead nowhere are counted
    under ``None``. With a ``guard`` every request is checked first, term by term and for
    everything the terms read, so a term is no way around a rule about its data. The sources of
    an answer are read from ``built``, for when ``graph`` is a view that has lost them.
    """

    name = "business_semantic_layer"

    def __init__(self, graph: PropertyGraph, terms: Iterable[BusinessTerm] = (), *,
                 guard: PolicyGuard | None = None, limits: QueryLimits | None = None, built: PropertyGraph | None = None) -> None:
        self.graph = QueryableGraph.of(graph, limits=limits)
        self.guard = guard
        self.terms: dict[str, BusinessTerm] = {}
        self._names: dict[str, str] = {}
        self._built = built or graph
        self.register(terms)

    # ----------------------------------------------------------------- definitions
    def register(self, terms: Iterable[BusinessTerm]) -> None:
        """All of ``terms`` or none of them. Dimensions may be used by measures that are given with them."""

        before = dict(self.terms), dict(self._names)
        terms = list(terms)
        problems = []
        for term in terms:
            for name in (term.name, *term.synonyms):
                owner = self._names.setdefault(name.casefold(), term.name)
                if owner != term.name or name == term.name and term.name in self.terms:
                    problems.append(f"{name!r} already means {self.terms[owner].meaning!r}")
            self.terms.setdefault(term.name, term)
        if not problems:
            for term in terms:
                try:
                    self.resolve(term.name)
                except TermError as wrong:
                    problems.append(f"{term.name}: {wrong}")
        if problems:
            self.terms, self._names = before
            raise TermError("; ".join(problems))

    def resolve(self, term: str) -> ResolvedTerm:
        found = self._term(term)
        if found.kind == "measure":
            alone = Request(found.name)
            reads, (query, _) = self._read_by(alone), self._compile(alone)
        else:
            value, reads = self._value(found, "m"), self._reads(found, ())
            query = f"MATCH (m:{quoted(self._type(found.of))}) RETURN DISTINCT {value} ORDER BY {value}"
        return ResolvedTerm(found, query, reads, self._sources(reads))

    def policies(self, term: str) -> tuple[tuple[Policy, Rule], ...]:
        targets = (f"term:{self._term(term).name}", *self.resolve(term).reads)
        rules = [found for target in targets for found in (self.guard.rules_for(target) if self.guard else ())]
        return tuple({(policy.policy_id, rule.rule_id): (policy, rule) for policy, rule in rules}.values())

    def open_to(self, principal: Principal | None) -> list[BusinessTerm]:
        """The terms ``principal`` may ask for. Looking them up is not an action, so it leaves no record."""

        if self.guard is None:
            return list(self.terms.values())
        policies, who = self.guard.policies, principal or Principal("anonymous")
        return [term for term in self.terms.values() if all(
            ruling(policies, who, "read", target).effect == "permit" for target in (f"term:{term.name}", *self.resolve(term.name).reads))]

    def gaps(self) -> list[str]:
        """The terms nobody owns, and those whose data has no recorded source: a glossary, but not yet governed."""

        return [f"{name} has no {missing}" for name, term in self.terms.items()
                for missing, there in (("owner", term.owner), ("recorded source", self.resolve(name).sources)) if not there]

    def splits(self, measure: str) -> list[str]:
        """The dimensions that ``measure`` can be split or filtered by without counting anything twice."""

        start, found = self._type(self._term(measure, "measure").of), []
        for name, term in self.terms.items():
            if term.kind == "dimension":
                with suppress(TermError):
                    self._way(start, term)
                    found.append(name)
        return found

    def places(self) -> dict[str, list[str]]:
        """Where the values of each dimension are stored, as ``Type.property``, with the names of the dimensions."""

        found: dict[str, list[str]] = defaultdict(list)
        for term in self.terms.values():
            if term.kind == "dimension":
                for target in self._reads(term, ()):
                    if target.startswith("property:"):
                        found[target.removeprefix("property:")].append(term.name)
        return dict(found)

    # ----------------------------------------------------------------- answers
    def ask(self, request: Request | str, principal: Principal | None = None) -> TermAnswer:
        """The answer; :class:`TermError` when the request cannot be met, ``NotPermitted`` when a policy forbids it."""

        request = self._named(Request.parse(request) if isinstance(request, str) else request)
        reads = self._read_by(request)
        decision: Decision | None = None
        if self.guard is not None:
            named = dict.fromkeys((request.measure, *request.by, *(item.term for item in request.where)))
            decision = self.guard.require(principal or Principal("anonymous"), "read",
                                          (*(f"term:{name}" for name in named), *reads), {"request": str(request)})
        query, parameters = self._compile(request)  # only now: what it says of an unknown value names stored ones
        result = self.graph.engine.execute(query, parameters)
        entity = [not self.terms[name].value for name in request.by]
        rows = tuple((*(self.graph.names.get(value, value) if is_entity else value
                        for value, is_entity in zip(row, entity, strict=False)), _tidy(row[-1])) for row in result.rows)
        return TermAnswer(request, (*request.by, request.measure), rows, self.terms[request.measure].unit, query, parameters,
                          self._sources(reads), decision, result.truncated)

    def _named(self, request: Request) -> Request:
        """The request with every synonym replaced by the term it stands for."""

        measure = self._term(request.measure, "measure")
        by = tuple(dict.fromkeys(self._term(name, "dimension").name for name in request.by))
        where = tuple(replace(item, term=self._term(item.term, "dimension").name) for item in request.where)
        return replace(request, measure=measure.name, by=by, where=where)

    def _term(self, name: str, kind: str | None = None) -> BusinessTerm:
        term = self.terms.get(self._names.get(name.casefold(), ""))
        known = ", ".join(sorted(item.name for item in self.terms.values() if kind in (None, item.kind)))
        if term is None:
            raise TermError(f"{name!r} is not defined; there is {known or 'nothing yet'}")
        if kind is not None and term.kind != kind:
            raise TermError(f"{name!r} is a {term.kind}, and a {kind} is needed here: {known or 'none is defined'}")
        return term

    # ----------------------------------------------------------------- the query
    def _filters(self, request: Request) -> list[Condition]:
        own = conditions(self.terms[request.measure].where) if self.terms[request.measure].where else ()
        return [replace(item, term=self._term(item.term, "dimension").name) for item in (*own, *request.where)]

    def _read_by(self, request: Request) -> tuple[str, ...]:
        measure = self.terms[request.measure]
        reads = dict.fromkeys(self._reads(measure, ()))
        for name in (*(item.term for item in self._filters(request)), *request.by):
            term = self.terms[name]
            reads |= dict.fromkeys(self._reads(term, self._way(self._type(measure.of), term).steps))
        return tuple(reads)

    def _compile(self, request: Request) -> tuple[str, dict[str, Any]]:
        measure = self.terms[request.measure]
        kind = self._type(measure.of)
        filters = self._filters(request)
        filtered = list(dict.fromkeys(item.term for item in filters))
        aliases: dict[str, str] = {}
        required, optional = [f"MATCH (m:{quoted(kind)})"], list[str]()
        for name in dict.fromkeys([*filtered, *request.by]):
            term = self.terms[name]
            way = self._way(kind, term)
            aliases[name] = "m"
            if way.steps:
                aliases[name] = f"d{len(aliases)}"
                (required if name in filtered else optional).append(
                    f"{'MATCH' if name in filtered else 'OPTIONAL MATCH'} {way.pattern(aliases[name])}")
        parameters: dict[str, Any] = {}
        tests = []
        for number, item in enumerate(filters):
            test, parameters[f"v{number}"] = self._test(self.terms[item.term], aliases[item.term], item, f"$v{number}")
            tests.append(test)
        groups = [f"{self._value(self.terms[name], aliases[name])} AS g{place}" for place, name in enumerate(request.by)]
        total = "count(m)" if not measure.value else f"{_TOTALS[str(measure.total)]}({self._calculation(measure)})"
        by_time = bool(request.by) and self.terms[request.by[0]].part is not None and request.order is None
        direction = "" if request.order == "bottom" else " DESC"
        order = [f"g{place}" for place in range(len(groups))]
        order = order if by_time else [f"total{direction}", *order]
        lines = [*required, *([f"WHERE {' AND '.join(tests)}"] if tests else []), *optional,
                 f"RETURN {', '.join([*groups, f'{total} AS total'])}"]
        if groups:
            lines.append(f"ORDER BY {', '.join(order)}")
        if request.limit is not None:
            lines.append(f"LIMIT {request.limit}")
        return "\n".join(lines), parameters

    def _value(self, term: BusinessTerm, alias: str) -> str:
        if not term.value:
            return f"{alias}.{NODE_KEY}"
        name = f"{alias}.{quoted(self._field(term).name)}"
        return f"left({name}, {_PARTS[term.part]})" if term.part else name

    def _test(self, term: BusinessTerm, alias: str, item: Condition, parameter: str) -> tuple[str, Any]:
        """The comparison and its value, spelled as the graph stores it."""

        value = self._value(term, alias)
        if not term.value:
            called = [node_id for node_id, name in self.graph.names.items() if name.casefold() == item.value.casefold()]
            found = self.graph.engine.execute(
                f"MATCH (m:{quoted(self._type(term.of))}) WHERE m.{NODE_KEY} IN $ids RETURN m.{NODE_KEY}", {"ids": called})
            wanted = [row[0] for row in found.rows]
            if not wanted or item.sign not in ("=", "!="):
                raise TermError(f"no {term.name} is called {item.value!r}{self._near(item.value, term)}" if not wanted
                                else f"{term.name} can only be = or != a name")
            return f"{'NOT ' if item.sign == '!=' else ''}{value} IN {parameter}", wanted
        sign = "<>" if item.sign == "!=" else item.sign
        field = self._field(term)
        if field.kind in ("whole number", "number"):
            try:
                return f"{value} {sign} {parameter}", float(item.value)
            except ValueError:
                raise TermError(f"{term.name} is a number, not {item.value!r}") from None
        if field.kind == "true or false":
            if item.value.casefold() not in ("true", "false") or item.sign not in ("=", "!="):
                raise TermError(f"{term.name} is true or false")
            return f"{value} {sign} {parameter}", item.value.casefold() == "true"
        if term.part or item.sign not in ("=", "!="):
            return f"{value} {sign} {parameter}", item.value
        place = f"{self._type(term.of)}.{field.name}"
        stored = [text for text, places in self.graph.values.items() if text.casefold() == item.value.casefold() and place in places]
        if not stored:
            raise TermError(f"no {term.name} is {item.value!r}{self._near(item.value, term)}")
        return f"{'NOT ' if item.sign == '!=' else ''}{value} IN {parameter}", stored

    def _near(self, value: str, term: BusinessTerm) -> str:
        close = self.graph.closest(value, within=f"{self._type(term.of)}.{self._field(term).name}" if term.value else "")
        return f"; the closest are {close}" if close else ""

    def _calculation(self, term: BusinessTerm) -> str:
        """``term.value`` as Cypher. Only properties that hold numbers, plain numbers and + - * / are let through."""

        def written(part: ast.expr) -> str:
            if isinstance(part, ast.BinOp) and type(part.op) in _SIGNS:
                left, right = written(part.left), written(part.right)
                if isinstance(part.op, ast.Div):  # two whole numbers would divide to a whole number
                    left = f"CAST({left} AS DOUBLE)"
                return f"({left} {_SIGNS[type(part.op)]} {right})"
            if isinstance(part, ast.Constant) and isinstance(part.value, int | float) and not isinstance(part.value, bool):
                return repr(part.value)
            if isinstance(part, ast.Name):
                field = self._field(term, part.id)
                if field.kind not in ("whole number", "number"):
                    raise TermError(f"{term.of}.{field.name} holds {field.kind}, which cannot be calculated with")
                return f"m.{quoted(field.name)}"
            raise TermError(f"{term.value!r} may only have properties, numbers, + - * / and brackets")

        return written(_expression(term.value))

    # ----------------------------------------------------------------- names in the graph
    def _type(self, name: str) -> str:
        for kind in self.graph.schema.fields:
            if kind.casefold() == plain_name(name).casefold():
                return kind
        raise TermError(f"the graph has no type {name!r}; it has {', '.join(sorted(self.graph.schema.fields))}")

    def _field(self, term: BusinessTerm, name: str = "") -> Field:
        kind, name = self._type(term.of), name or term.value
        for field in self.graph.schema.fields[kind]:
            if field.name.casefold() == plain_name(name).casefold():
                if term.part and not all(re.match(r"\d{4}-\d\d-\d\d", example) for example in field.examples or ("",)):
                    raise TermError(f"{kind}.{field.name} does not hold dates written as 2024-05-31")
                if field.kind == "list":
                    raise TermError(f"{kind}.{field.name} holds lists, so one {kind} would count more than once")
                return field
        raise TermError(f"{kind} has no property {name!r}; it has {', '.join(item.name for item in self.graph.schema.fields[kind])}")

    def _way(self, start: str, term: BusinessTerm) -> _Way:
        """The one shortest way that never fans out; else an error that says what is in the way."""

        end = self._type(term.of)
        if not term.via and start == end:
            return _Way(())
        via = tuple(plain_name(name).casefold() for name in term.via)
        ways = self._ways(start, end, via, single=True)
        if len(ways) == 1:
            return ways[0]
        if ways:
            told = " or ".join("/".join(link.name for link, _ in way.steps) for way in ways)
            raise TermError(f"{start} leads to {term.name} in several ways ({told}); say which one with 'via'")
        for way in self._ways(start, end, via, single=False):
            link, forward = next((link, forward) for link, forward in way.steps if not (link.one_target if forward else link.one_source))
            one, other = (link.source, link.target) if forward else (link.target, link.source)
            raise TermError(f"by {term.name}, {start} would be counted more than once: one {one} can have several {other} ({link.name})")
        raise TermError(f"nothing in the graph leads from {start} to {term.name} ({end}"
                        f"{' via ' + ', '.join(term.via) if term.via else ''})")

    def _ways(self, start: str, end: str, via: tuple[str, ...], *, single: bool) -> list[_Way]:
        """The shortest ways that follow the links in ``via``, in that order, among any others."""

        frontier, seen = [(start, 0, _Way(()))], {(start, 0)}
        while frontier:
            beyond = []
            for kind, done, way in frontier:
                for link in self.graph.schema.links:
                    now = done + (done < len(via) and link.name.casefold() == via[done])
                    for forward, one, other, once in ((True, link.source, link.target, link.one_target),
                                                      (False, link.target, link.source, link.one_source)):
                        if one == kind and (once or not single) and (other, now) not in seen:
                            beyond.append((other, now, _Way((*way.steps, (link, forward)))))
            if found := [way for kind, done, way in beyond if (kind, done) == (end, len(via))]:
                return found
            frontier, seen = beyond, seen | {(kind, done) for kind, done, _ in beyond}
        return []

    def _reads(self, term: BusinessTerm, steps: tuple[tuple[Link, bool], ...]) -> tuple[str, ...]:
        """Everything a term looks at, as policies name it."""

        kind = self._type(term.of)
        found = [f"type:{name}" for link, _ in steps for name in (link.source, link.target)] + [f"type:{kind}"]
        found += [f"relationship:{link.name}" for link, _ in steps]
        if term.value:
            named = [part.id for part in ast.walk(_expression(term.value)) if isinstance(part, ast.Name)] if term.total else [term.value]
            names = [self._field(term, name).name for name in named]
        elif term.kind == "dimension":  # shown by name, which may be made of a first and a last name
            stored = {re.sub(r"[\W_]+", "", field.name).casefold(): field.name for field in self.graph.schema.fields[kind]}
            names = [stored[name] for name in ("name", "firstname", "lastname") if name in stored]
            names = names or [stored[name] for name in ("title", "label") if name in stored]
        else:
            names = []
        return tuple(dict.fromkeys([*found, *(f"property:{kind}.{name}" for name in names)]))

    # ----------------------------------------------------------------- lineage
    def _sources(self, reads: tuple[str, ...]) -> tuple[str, ...]:
        """The sources of the properties and relationships read, or of the types where nothing narrower is read."""

        narrow = [target for target in reads if not target.startswith("type:")]
        return tuple(sorted({source for target in narrow or reads for source in self._origins.get(target.casefold(), ())}))

    @cached_property
    def _origins(self) -> dict[str, set[str]]:
        found: dict[str, set[str]] = defaultdict(set)
        for node in self._built.nodes:
            kind = plain_name(entity_types(node)[0])
            found[f"type:{kind}".casefold()].update(origins(node.properties))
            for key in node.properties:
                found[f"property:{kind}.{plain_name(local_name(key))}".casefold()].update(origins(node.properties, key))
        for edge in self._built.edges:
            found[f"relationship:{plain_name(local_name(edge.type))}".casefold()].update(origins(edge.properties))
        return found


def _tidy(total: Any) -> Any:
    """Without what adding up binary fractions leaves behind: 105.93, not 105.92999999999999."""

    return round(total, 9) if isinstance(total, float) else total


def _expression(text: str) -> ast.expr:
    try:
        return ast.parse(text, mode="eval").body
    except SyntaxError:
        raise TermError(f"cannot read the calculation {text!r}") from None


def read_terms(path: str | Path) -> list[BusinessTerm]:
    """The definitions in a YAML file: a list under ``terms``."""

    return [BusinessTerm.model_validate(item) for item in yaml.safe_load(Path(path).read_text(encoding="utf-8"))["terms"]]


__all__ = ["BusinessSemanticLayer", "read_terms"]
