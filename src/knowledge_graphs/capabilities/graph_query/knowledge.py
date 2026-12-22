"""A graph's knowledge, ready to be asked: the engine that answers, and the names a query may use.

The stores keep a graph exactly, bookkeeping and all, in a layout made for writing.
People and language models ask in the graph's own words ("Track", "has_album"), so this
loads the :func:`~knowledge_graphs.capabilities.graph_data_model.knowledge_view.knowledge_view` into
an engine in this process with one type per entity type and one property per value, and
describes exactly that. The same graph can be asked in Cypher or in SPARQL.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Container, Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from functools import cached_property
from typing import Any, Literal
from urllib.parse import quote, unquote

from knowledge_graphs.capabilities.graph_data_model.knowledge_view import (
    knowledge_view,
    local_name,
    readable_name,
)
from knowledge_graphs.capabilities.graph_query.cypher import LadybugCypherEngine
from knowledge_graphs.capabilities.graph_query.port import (
    QueryEngine,
    QueryLanguage,
    QueryLimits,
)
from knowledge_graphs.capabilities.graph_query.sparql import RdflibSparqlEngine, triple_patterns
from knowledge_graphs.common.text import longest_names, words
from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, RDFGraph, RDFTriple
from knowledge_graphs.domain.models import JsonDict

ValueKind = Literal["text", "whole number", "number", "true or false", "list"]

SCHEMA = "urn:kg:schema:"
_NODE = "urn:kg:node:"
NODE_KEY = "_node_id"  # no property is called that: a plain name never starts with "_" and a letter
_RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
_COLUMN: Mapping[ValueKind, str] = {
    "text": "STRING", "whole number": "INT64", "number": "DOUBLE", "true or false": "BOOL", "list": "STRING[]"}
_XSD: Mapping[ValueKind, str] = {
    "text": "string", "whole number": "integer", "number": "double", "true or false": "boolean", "list": "string"}
_RESERVED = frozenset({
    "ALL", "AND", "ANY", "AS", "ASC", "BY", "CALL", "CASE", "CONTAINS", "CREATE", "DELETE", "DESC", "DISTINCT", "ELSE",
    "END", "ENDS", "EXISTS", "FALSE", "GROUP", "IN", "IS", "LIMIT", "MATCH", "NOT", "NULL", "ON", "OPTIONAL", "OR",
    "ORDER", "RETURN", "SET", "SKIP", "STARTS", "TABLE", "THEN", "TRUE", "UNION", "UNWIND", "WHEN", "WHERE", "WITH", "XOR",
})


@dataclass(frozen=True, slots=True)
class Field:
    """A property of a type. ``examples`` are stored values, for a reader to see what they look like."""

    name: str
    kind: ValueKind
    examples: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Link:
    """A relationship type between two entity types, how many there are, and what each one says of itself.

    ``one_target``: no source has more than one, as a track has one album. ``one_source`` is
    the same the other way round. Both describe this data, not a rule it must follow.
    """

    name: str
    source: str
    target: str
    count: int
    fields: tuple[Field, ...] = ()
    one_target: bool = False
    one_source: bool = False

    def pattern(self, language: QueryLanguage, start: str, end: str) -> str:
        """The link as a query looks for it, with ``start`` and ``end`` as the names of its variables."""

        if language == "sparql":
            return f"?{start} a kg:{self.source} ; kg:{self.name} ?{end} . ?{end} a kg:{self.target}"
        return f"({start}:{quoted(self.source)})-[:{quoted(self.name)}]->({end}:{quoted(self.target)})"


@dataclass(frozen=True, slots=True)
class QuerySchema:
    """Every name a query may use. A name that is not here finds nothing."""

    fields: Mapping[str, tuple[Field, ...]]
    links: tuple[Link, ...]
    counts: Mapping[str, int] = field(default_factory=dict)

    def problems(self, query: str, language: QueryLanguage) -> list[str]:
        """What ``query`` names that the graph does not have, including links between types they do not join.

        Most engines answer such a query with no rows, which reads like a fact.
        """

        asked = self.reading(query, language)
        found = [f"there is no type {name!r}{_nearest(name, self.fields)}"
                 for name in dict.fromkeys(name for names in asked.types.values() for name in names)
                 if not asked.known(name, self.fields)]
        for source, name, target in asked.links:
            found += self._link_problem(asked, asked.types.get(source, ()), name, asked.types.get(target, ()))
        for variable, name in asked.used:
            owners = [known for item in asked.types.get(variable, ()) if (known := asked.known(item, self.fields))]
            names = [item.name for owner in owners or self.fields for item in self.fields[owner]]
            if not asked.known(name, names):
                where = f"{owners[0]} has no property" if owners else "no type has a property"
                found.append(f"{where} {name!r}{_nearest(name, names)}")
        return list(dict.fromkeys(found))

    def turned(self, query: str, language: QueryLanguage) -> str:
        """``query`` with the links written backwards turned round.

        That is safe where a relationship joins two types in one direction only: the
        other direction can find nothing, so the query can only have meant this one.
        """

        asked = self.reading(query, language)
        for source, name, target in reversed(asked.links):
            start, end = asked.types.get(source, ()), asked.types.get(target, ())
            if (start or end) and not self._joins(asked, start, name, end) and self._joins(asked, end, name, start):
                query = _turn(query, asked, (source, name, target))
        return query

    def reading(self, query: str, language: QueryLanguage) -> _Patterns:
        return _cypher_patterns(query) if language == "cypher" else _sparql_patterns(query, {link.name for link in self.links})

    def _joins(self, asked: _Patterns, start: Iterable[str], name: str, end: Iterable[str]) -> bool:
        return any(asked.known(name, [link.name]) and (not start or asked.known(link.source, start))
                   and (not end or asked.known(link.target, end)) for link in self.links)

    def _link_problem(self, asked: _Patterns, start: tuple[str, ...], name: str, end: tuple[str, ...]) -> list[str]:
        if self._joins(asked, start, name, end):
            return []
        named = [link for link in self.links if asked.known(name, [link.name])]
        if named:
            ways = ", ".join(sorted({f"from {link.source} to {link.target}" for link in named}))
            problem = f"{name} goes {ways}, not from {'/'.join(start) or 'anything'} to {'/'.join(end) or 'anything'}"
        else:
            problem = f"there is no relationship {name!r}{_nearest(name, [link.name for link in self.links])}"
        # an end without a type is taken to be the one the relationship has there
        one = {known for item in start if (known := asked.known(item, self.fields))} or {link.source for link in named}
        other = {known for item in end if (known := asked.known(item, self.fields))} or {link.target for link in named}
        if not (way := self._way(one, other)):
            return [problem]
        steps = " and ".join(link.pattern(asked.language, link.source.casefold(), link.target.casefold()) for link in way)
        return [f"{problem}; {'/'.join(sorted(one))} and {'/'.join(sorted(other))} are joined by {steps}"]

    def _way(self, start: set[str], end: set[str]) -> list[Link]:
        """The fewest links that join two types, whichever way each points; of equals, the commonest."""

        found: dict[str, list[Link]] = {name: [] for name in sorted(start)}
        waiting = list(found)
        for name in waiting:
            if name in end and found[name]:
                return found[name]
            for link in sorted(self.links, key=lambda item: -item.count):
                other = link.target if link.source == name else link.source if link.target == name else None
                if other is not None and other not in found:
                    found[other] = [*found[name], link]
                    waiting.append(other)
        return []


@dataclass(frozen=True)
class QueryableGraph:
    """An engine over one graph's knowledge, with what is needed to ask it well.

    ``names`` gives the readable name of each entity, and ``values`` where each stored text
    is found, as ``Type.property``.
    """

    engine: QueryEngine
    schema: QuerySchema
    names: Mapping[str, str]
    values: Mapping[str, tuple[str, ...]]

    @classmethod
    def of(cls, graph: PropertyGraph, language: QueryLanguage = "cypher", *, limits: QueryLimits | None = None) -> QueryableGraph:
        tables = _tables(graph)
        engine = _cypher_engine(tables, limits) if language == "cypher" else _sparql_engine(tables, limits)
        values: dict[str, dict[str, None]] = defaultdict(dict)
        for name, table in tables.types.items():
            for item in table.fields:
                if item.kind in ("text", "list"):
                    for row in table.rows.values():
                        for value in _listed(row.get(item.name)):
                            values[value][f"{name}.{item.name}"] = None
        schema = QuerySchema({name: table.fields for name, table in tables.types.items()}, tuple(tables.links),
                             {name: len(table.rows) for name, table in tables.types.items()})
        return cls(engine, schema, tables.names, {value: tuple(places) for value, places in values.items()})

    def stored_in(self, text: str) -> dict[str, tuple[str, ...]]:
        """The stored values whose words ``text`` contains, with where each is stored."""

        asked = [word.casefold() for word in words(text)]
        found = [value for _, name in longest_names(asked, self._by_words, max_words=8) for value in self._by_words[name]]
        return {value: self.values[value] for value in dict.fromkeys(found[:12])}

    def overlooked(self, question: str, query: str) -> list[str]:
        """The stored texts ``question`` names, spelled as they are stored, of which ``query`` uses not one word."""

        used = {word.casefold() for word in words(query)}
        first = words(question)[:1]
        return [value for value in self.stored_in(question)
                if value in question and value[:1].isupper() and words(value) != first
                and not used & {word.casefold() for word in words(value)}]

    @cached_property
    def _by_words(self) -> dict[tuple[str, ...], list[str]]:
        found: dict[tuple[str, ...], list[str]] = defaultdict(list)
        for value in self.values:
            if 0 < len(name := tuple(word.casefold() for word in words(value))) <= 8:
                found[name].append(value)
        return dict(found)

    def unknown_values(self, query: str) -> list[str]:
        """What is wrong with the texts ``query`` compares with, and the closest the graph stores.

        A comparison with a text that is not stored there is always false, and a count of
        it is 0: both look like answers. A text that starts with a digit may be a number or
        a date, which are compared by size, so those are not checked.
        """

        asked = self.schema.reading(query, self.engine.language)
        loose = _LOOSE_MATCH.search(query) is not None
        found = []
        for text in dict.fromkeys(text_literals(query)):
            if not re.match(r"\W*[^\W\d]", text) or self.engine.language == "sparql" and text.startswith(SCHEMA):
                continue
            if text in self.values:
                found += self._elsewhere(text, asked)
            elif not (loose and any(text.casefold() in value.casefold() for value in self.values)):
                close = self.closest(text)
                found.append(f"the graph has no value '{text}'{'; the closest are ' + close if close else ''}")
        return found

    def _elsewhere(self, text: str, asked: _Patterns) -> list[str]:
        """The properties ``text`` is compared with that never hold it."""

        found = []
        for variable, name, compared in asked.compared:
            places = {f"{kind}.{name}" for kind in asked.types.get(variable, ())}
            if compared == text and places and not any(asked.known(place, self.values[text]) for place in places):
                found.append(f"no {'/'.join(sorted(places))} is '{text}'; it is stored as {', '.join(self.values[text][:4])}")
        return found

    def closest(self, text: str, *, within: str = "") -> str:
        """The stored values spelled most like ``text``, each with where it is stored; ``within`` one ``Type.property``."""

        from rapidfuzz import fuzz, process, utils

        values = [value for value, places in self.values.items() if within in places] if within else list(self.values)
        close = process.extract(text, values, scorer=fuzz.WRatio, processor=utils.default_process, limit=3, score_cutoff=75)
        return ", ".join(f"'{value}' ({within or self.values[value][0]})" for value, *_ in close)

    def readable(self, value: Any) -> Any:
        """A returned entity as its name; every other value as it is."""

        if isinstance(value, Mapping) and "properties" in value:
            return self.names.get(str(value["properties"].get(NODE_KEY)), value)
        if isinstance(value, str) and value.startswith(_NODE):
            return self.names.get(unquote(value.removeprefix(_NODE)), value)
        return [self.readable(item) for item in value] if isinstance(value, list) else value


# --------------------------------------------------------------------------- the graph as typed tables
@dataclass(slots=True)
class _Table:
    fields: tuple[Field, ...]
    rows: dict[str, dict[str, Any]]


@dataclass(slots=True)
class _Tables:
    types: dict[str, _Table]
    links: dict[Link, list[tuple[str, str, dict[str, Any]]]]
    names: dict[str, str]


def _tables(graph: PropertyGraph) -> _Tables:
    """One table per entity type, which is a node's first label, and one per relationship type.

    Engines ignore the case of names, so ``Name`` and ``name`` are one property, spelled as it first came.
    """

    view = knowledge_view(graph)
    grouped: dict[str, dict[str, JsonDict]] = defaultdict(dict)
    type_of: dict[str, str] = {}
    spelling: dict[str, str] = {}
    for node in view.nodes:
        name = plain_name(node.labels[0])
        type_of[node.node_id] = spelling.setdefault(name.casefold(), name)
        grouped[type_of[node.node_id]][node.node_id] = node.properties
    types = {}
    for kind, nodes in sorted(grouped.items()):
        fields, rows = _typed(nodes.values())
        types[kind] = _Table(fields, dict(zip(nodes, rows, strict=True)))
    by_name: dict[str, list[PropertyEdge]] = defaultdict(list)
    for edge in view.edges:
        name = plain_name(local_name(edge.type))
        name = f"to_{name}" if name.casefold() in {kind.casefold() for kind in types} else name  # one name, one table
        by_name[spelling.setdefault(f"-{name.casefold()}", name)].append(edge)
    links: dict[Link, list[tuple[str, str, dict[str, Any]]]] = {}
    for name, edges in sorted(by_name.items()):
        # Ladybug's bulk load takes a property called "from" or "to" for an end of the relationship
        fields, rows = _typed([{f"{key}_" if key.casefold() in ("from", "to") else key: value
                                for key, value in edge.properties.items()} for edge in edges])
        ends: dict[tuple[str, str], list[tuple[str, str, dict[str, Any]]]] = defaultdict(list)
        for edge, row in zip(edges, rows, strict=True):
            ends[type_of[edge.source_id], type_of[edge.target_id]].append((edge.source_id, edge.target_id, row))
        links |= {Link(name, *key, len(found), fields, one_target=len({source for source, *_ in found}) == len(found),
                       one_source=len({target for _, target, _ in found}) == len(found)): found
                  for key, found in sorted(ends.items())}
    return _Tables(types, links, {node.node_id: readable_name(node) for node in view.nodes})


def _typed(properties: Iterable[JsonDict]) -> tuple[tuple[Field, ...], list[dict[str, Any]]]:
    """Rows with one kind of value per column, and the columns."""

    spelling: dict[str, str] = {}
    rows: list[dict[str, Any]] = []
    for item in properties:
        row: dict[str, Any] = {}
        rows.append(row)
        for key, value in item.items():
            name = key if key in ("from_", "to_") else plain_name(local_name(key))
            row.setdefault(spelling.setdefault(name.casefold(), name), value)
    kinds = {name: _kind([row[name] for row in rows if name in row]) for name in spelling.values()}
    rows = [{name: _as_kind(value, kinds[name]) for name, value in row.items()} for row in rows]
    return tuple(Field(name, kind, _examples(rows, name)) for name, kind in kinds.items()), rows


def plain_name(name: str) -> str:
    """A name both languages accept without quotes: ``due date (UTC)`` becomes ``due_date_UTC``."""

    plain = re.sub(r"\W+", "_", name).strip("_") or "value"
    return f"_{plain}" if plain[0].isdigit() else plain


def quoted(name: str) -> str:
    """``name`` as Cypher needs it: in backticks when it is one of the language's own words."""

    return f"`{name}`" if name.upper() in _RESERVED else name


def _kind(values: list[Any]) -> ValueKind:
    if any(isinstance(value, list | dict) for value in values):
        return "list"
    if all(isinstance(value, bool) for value in values):
        return "true or false"
    if any(isinstance(value, bool) or not isinstance(value, int | float) for value in values):
        return "text"
    return "whole number" if all(isinstance(value, int) and abs(value) < 2**63 for value in values) else "number"


def _as_kind(value: Any, kind: ValueKind) -> Any:
    if kind == "list":
        return [str(item) for item in (value if isinstance(value, list) else [value])]
    return str(value) if kind == "text" else float(value) if kind == "number" else value


def _examples(rows: Iterable[Mapping[str, Any]], name: str, *, limit: int = 3) -> tuple[str, ...]:
    """The commonest short values; for a property that never repeats, the first ones."""

    counted = Counter(value for row in rows for value in _listed(row.get(name)) if len(value) <= 40)
    return tuple(value for value, _ in counted.most_common(limit))


def _listed(value: Any) -> list[str]:
    return [str(item) for item in value] if isinstance(value, list) else [] if value is None else [str(value)]


# --------------------------------------------------------------------------- the engines
def _cypher_engine(tables: _Tables, limits: QueryLimits | None) -> LadybugCypherEngine:
    import ladybug
    import pyarrow as pa

    database = ladybug.Database(":memory:")
    connection = ladybug.Connection(database)
    kinds: Mapping[ValueKind, Any] = {"text": pa.string(), "whole number": pa.int64(), "number": pa.float64(),
                                      "true or false": pa.bool_(), "list": pa.list_(pa.string())}

    def columns(fields: tuple[Field, ...], rows: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
        found = list(rows)
        return {item.name: pa.array([row.get(item.name) for row in found], kinds[item.kind]) for item in fields}

    def declared(fields: tuple[Field, ...]) -> str:
        return "".join(f", `{item.name}` {_COLUMN[item.kind]}" for item in fields)

    for name, table in tables.types.items():
        connection.execute(f"CREATE NODE TABLE `{name}`({NODE_KEY} STRING PRIMARY KEY{declared(table.fields)})")
        rows = pa.table({NODE_KEY: pa.array(list(table.rows), pa.string()), **columns(table.fields, table.rows.values())})
        connection.execute(f"COPY `{name}` FROM $rows", {"rows": rows})
    for name in dict.fromkeys(link.name for link in tables.links):
        links = {link: found for link, found in tables.links.items() if link.name == name}
        ends = ", ".join(f"FROM `{link.source}` TO `{link.target}`" for link in links)
        connection.execute(f"CREATE REL TABLE `{name}`({ends}{declared(next(iter(links)).fields)})")
        for link, found in links.items():
            rows = pa.table({"_from": [source for source, *_ in found], "_to": [target for _, target, _ in found],
                             **columns(link.fields, (row for *_, row in found))})
            connection.execute(f"COPY `{name}` FROM $rows (from='{link.source}', to='{link.target}')", {"rows": rows})
    return LadybugCypherEngine(database, limits=limits)


def _sparql_engine(tables: _Tables, limits: QueryLimits | None) -> RdflibSparqlEngine:
    """What a relationship says of itself is left out: a triple cannot hold it."""

    triples = []
    for name, table in tables.types.items():
        kinds = {item.name: _XSD[item.kind] for item in table.fields}
        for node_id, row in table.rows.items():
            subject = _node_iri(node_id)
            triples.append(RDFTriple(subject=subject, predicate=_RDF_TYPE, object=SCHEMA + name, object_type="iri"))
            for key, value in row.items():
                datatype = None if kinds[key] == "string" else f"http://www.w3.org/2001/XMLSchema#{kinds[key]}"
                for text in _listed(value):
                    text = text.casefold() if kinds[key] == "boolean" else text
                    triples.append(RDFTriple(subject=subject, predicate=SCHEMA + key, object=text, datatype=datatype))
    for link, found in tables.links.items():
        triples += [RDFTriple(subject=_node_iri(source), predicate=SCHEMA + link.name, object=_node_iri(target),
                              object_type="iri") for source, target, _ in found]
    return RdflibSparqlEngine(RDFGraph(triples=triples), limits=limits)


def _node_iri(node_id: str) -> str:
    return _NODE + quote(node_id, safe="")


# --------------------------------------------------------------------------- the names a query uses
@dataclass(slots=True)
class _Patterns:
    """What a query looks for: each variable's types, the links between variables, and the
    properties it uses and compares with a text. ``arrows`` is where Cypher draws each link."""

    types: dict[str, tuple[str, ...]] = field(default_factory=lambda: defaultdict(tuple))
    links: list[tuple[str, str, str]] = field(default_factory=list)
    used: list[tuple[str, str]] = field(default_factory=list)
    compared: list[tuple[str, str, str]] = field(default_factory=list)
    arrows: dict[tuple[str, str, str], tuple[int, int]] = field(default_factory=dict)
    language: QueryLanguage = "cypher"

    def known(self, name: str, names: Iterable[str]) -> str | None:
        """The one of ``names`` that ``name`` is. The Cypher engine ignores the case of names; SPARQL does not."""

        if self.language == "sparql":
            return name if name in names else None
        return next((item for item in names if item.casefold() == name.casefold()), None)


TEXT_LITERAL = re.compile(r"'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"")
_LOOSE_MATCH = re.compile(
    r"\b(contains|starts\s+with|ends\s+with|strstarts|strends|regex|(to_?)?(lower|upper)|[lu]case)\b|=~", re.IGNORECASE)
_NODE_PATTERN = re.compile(r"\(\s*(\w*)\s*((?::\s*`?\w+`?\s*)*)(\{[^{}]*\})?\s*\)")
_LINK_PATTERN = re.compile(r"\s*(<?)-\s*(?:\[\s*\w*\s*(?::([^\]{*]+))?[^\]]*\])?\s*-(>?)\s*(?=\()")
_IN_BRACES = re.compile(r"`?(\w+)`?\s*:\s*(['\"]?)")
_OF_VARIABLE = re.compile(r"\b([^\W\d]\w*)\.`?([^\W\d]\w*)`?(?:\s*=\s*(['\"]))?")


def _cypher_patterns(query: str) -> _Patterns:
    found = _Patterns()
    literals = {match.start(): _unquoted(match[0]) for match in TEXT_LITERAL.finditer(query)}
    text = TEXT_LITERAL.sub(lambda match: match[0][0] + "_" * (len(match[0]) - 2) + match[0][0], query)
    nodes = {match.start(): match for match in _NODE_PATTERN.finditer(text)}
    keys = {start: match[1] or f"({start})" for start, match in nodes.items()}
    for start, match in nodes.items():
        found.types[keys[start]] += tuple(re.findall(r"\w+", match[2]))
        for part in _IN_BRACES.finditer(text, *match.span(3)) if match[3] else ():
            found.used.append((keys[start], part[1]))
            if part[2]:
                found.compared.append((keys[start], part[1], literals[part.start(2)]))
    for start, match in nodes.items():
        step = _LINK_PATTERN.match(text, match.end())
        if step is None or step.end() not in keys or not step[2]:
            continue
        ends = (keys[start], keys[step.end()]) if step[3] else (keys[step.end()], keys[start])
        for name in re.findall(r"\w+", step[2]):
            link = (ends[0], name, ends[1]) if bool(step[1]) != bool(step[3]) else ("", name, "")
            found.links.append(link)
            found.arrows[link] = step.span()
    for part in _OF_VARIABLE.finditer(text):
        if found.types.get(part[1]):
            found.used.append((part[1], part[2]))
            if part[3]:
                found.compared.append((part[1], part[2], literals[part.start(3)]))
    return found


def _sparql_patterns(query: str, links: Container[str]) -> _Patterns:
    found = _Patterns(language="sparql")
    triples = triple_patterns(query, {"kg": SCHEMA})
    for subject, predicate, value in triples:
        if predicate == _RDF_TYPE and value.startswith(SCHEMA):
            found.types[subject] += (local_name(value),)
    subjects = {subject for subject, *_ in triples}
    for subject, predicate, value in triples:
        if not predicate.startswith(SCHEMA):
            continue
        if value in subjects or local_name(predicate) in links:
            found.links.append((subject, local_name(predicate), value))
            continue
        found.used.append((subject, local_name(predicate)))
        found.compared += [(subject, local_name(predicate), text) for text in text_literals(value)]
    return found


def _turn(query: str, asked: _Patterns, link: tuple[str, str, str]) -> str:
    """The query with one link the other way round. SPARQL's ``^`` does so, where it is plain which link is meant."""

    if link in asked.arrows:
        start, end = asked.arrows[link]
        arrow = query[start:end].strip()
        other = f"<{arrow[:-1]}" if arrow.endswith(">") else f"{arrow[1:]}>"
        return query[:start] + other + query[end:]
    written = re.compile(rf"\bkg:{re.escape(link[1])}\b")
    return written.sub(f"^kg:{link[1]}", query) if len(written.findall(query)) == 1 else query


def _nearest(name: str, names: Any) -> str:
    """The names most like a wrong one, as the end of a sentence."""

    from rapidfuzz import fuzz, process

    close = [item for item, score, _ in process.extract(name, list(dict.fromkeys(names)), scorer=fuzz.WRatio, limit=3)
             if score >= 60]
    return f" (there is {', '.join(close)})" if close else ""


def text_literals(query: str) -> Iterator[str]:
    """The texts a query compares with, without their quotes."""

    for match in TEXT_LITERAL.finditer(query):
        yield _unquoted(match[0])


def _unquoted(literal: str) -> str:
    return re.sub(r"\\(.)", r"\1", literal[1:-1])


__all__ = ["NODE_KEY", "SCHEMA", "Field", "Link", "QuerySchema", "QueryableGraph", "plain_name", "quoted", "text_literals"]
