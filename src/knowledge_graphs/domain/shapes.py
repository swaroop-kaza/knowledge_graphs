"""SHACL shapes as data, and the one place they are written out.

Every shape in the library (the structured ontology's, a proposed graph schema's,
and the governed claim and resource gates') is described with :class:`NodeShape`
and :class:`PropertyShape` and rendered by :func:`shapes_turtle`;
:func:`shapes_graph` parses that rendering for pySHACL. A schema says which
constraints it needs; how a constraint is spelled in RDF is decided here only.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from rdflib import Graph, Literal, URIRef
from rdflib.namespace import SH, XSD

_LOCAL_NAME = re.compile(r"[\w][\w\-]*")


@dataclass(frozen=True)
class PropertyShape:
    """The constraints on one property path (``None`` and ``()`` mean "not constrained")."""

    path: URIRef
    datatype: URIRef | None = None
    value_class: URIRef | None = None
    any_of_classes: tuple[URIRef, ...] = ()
    """``sh:or`` over ``sh:class`` constraints: each value is an instance of one of these classes."""
    node_kind: URIRef | None = None
    node: URIRef | None = None
    in_values: tuple[Literal, ...] | None = None
    has_value: Literal | None = None
    min_length: int | None = None
    min_count: int | None = None
    max_count: int | None = None


@dataclass(frozen=True)
class NodeShape:
    """A node shape: its targets, node-level constraints and property shapes."""

    iri: URIRef
    target_class: URIRef | None = None
    target_subjects_of: URIRef | None = None
    target_objects_of: URIRef | None = None
    value_class: URIRef | None = None
    node: URIRef | None = None
    any_of_classes: tuple[URIRef, ...] = ()
    """``sh:or`` over ``sh:class`` constraints: the node is an instance of one of these classes."""
    properties: tuple[PropertyShape, ...] = ()


def shapes_turtle(shapes: Iterable[NodeShape], *, prefixes: Mapping[str, str]) -> str:
    """Turtle for ``shapes``, with ``sh:`` and ``xsd:`` and the given ``prefixes`` declared."""

    namespaces = {"sh": str(SH), "xsd": str(XSD), **prefixes}
    writer = _Writer(namespaces)
    lines = [f"@prefix {prefix}: <{namespace}> ." for prefix, namespace in namespaces.items()]
    lines.append("")
    for shape in shapes:
        statements = writer.node_statements(shape)
        lines.append(f"{writer.iri(shape.iri)} a sh:NodeShape" + (" ;" if statements else " ."))
        for index, statement in enumerate(statements):
            lines.append(f"  {statement}" + (" ." if index == len(statements) - 1 else " ;"))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def shapes_graph(shapes: Iterable[NodeShape], *, prefixes: Mapping[str, str]) -> Graph:
    """The shapes as an rdflib graph (the rendering of :func:`shapes_turtle`, parsed)."""

    graph = Graph()
    graph.parse(data=shapes_turtle(shapes, prefixes=prefixes), format="turtle")
    return graph


def required_one(path: URIRef, **constraints: Any) -> PropertyShape:
    """A property every focus node has exactly once (``sh:minCount 1 ; sh:maxCount 1``)."""

    return PropertyShape(path, min_count=1, max_count=1, **constraints)


def turtle_string(value: str) -> str:
    """A Turtle string literal (short form, escaped)."""

    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r")
    return f'"{escaped}"'


class _Writer:
    def __init__(self, namespaces: Mapping[str, str]) -> None:
        # Longest namespace first, so a namespace nested in another wins.
        self._namespaces = sorted(namespaces.items(), key=lambda item: -len(item[1]))

    def iri(self, value: URIRef) -> str:
        text = str(value)
        for prefix, namespace in self._namespaces:
            if text.startswith(namespace) and _LOCAL_NAME.fullmatch(text[len(namespace) :]):
                return f"{prefix}:{text[len(namespace):]}"
        return f"<{text}>"

    def literal(self, value: Literal) -> str:
        if value.datatype == XSD.boolean:
            return "true" if value.toPython() else "false"
        if value.datatype == XSD.integer:
            return str(int(value))
        text = turtle_string(str(value))
        if value.language:
            return f"{text}@{value.language}"
        return f"{text}^^{self.iri(value.datatype)}" if value.datatype is not None else text

    def node_statements(self, shape: NodeShape) -> list[str]:
        statements = [
            f"sh:{name} {self.iri(value)}"
            for name, value in (
                ("targetClass", shape.target_class),
                ("targetSubjectsOf", shape.target_subjects_of),
                ("targetObjectsOf", shape.target_objects_of),
                ("class", shape.value_class),
                ("node", shape.node),
            )
            if value is not None
        ]
        if shape.any_of_classes:
            statements.append(self.any_of(shape.any_of_classes))
        statements.extend(f"sh:property {self.property_block(item)}" for item in shape.properties)
        return statements

    def any_of(self, classes: tuple[URIRef, ...]) -> str:
        return f"sh:or ( {' '.join(f'[ sh:class {self.iri(value)} ]' for value in classes)} )"

    def property_block(self, shape: PropertyShape) -> str:
        parts = [f"sh:path {self.iri(shape.path)}"]
        for name, value in (
            ("datatype", shape.datatype),
            ("class", shape.value_class),
            ("nodeKind", shape.node_kind),
            ("node", shape.node),
        ):
            if value is not None:
                parts.append(f"sh:{name} {self.iri(value)}")
        if shape.any_of_classes:
            parts.append(self.any_of(shape.any_of_classes))
        if shape.in_values is not None:
            parts.append(f"sh:in ( {' '.join(self.literal(value) for value in shape.in_values)} )")
        if shape.has_value is not None:
            parts.append(f"sh:hasValue {self.literal(shape.has_value)}")
        if shape.min_length is not None:
            parts.append(f"sh:minLength {shape.min_length}")
        if shape.min_count is not None:
            parts.append(f"sh:minCount {shape.min_count}")
        if shape.max_count is not None:
            parts.append(f"sh:maxCount {shape.max_count}")
        return "[ " + " ; ".join(parts) + " ]"


__all__ = ["NodeShape", "PropertyShape", "required_one", "shapes_graph", "shapes_turtle", "turtle_string"]
