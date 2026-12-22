"""Schema and ontology-facing domain objects."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from rdflib import Namespace
from rdflib.namespace import XSD

from knowledge_graphs.domain.shapes import NodeShape, PropertyShape, shapes_turtle

JsonType = Literal["string", "number", "integer", "boolean", "object", "array", "date", "datetime"]
SchemaLifecycleStatus = Literal["proposed", "approved", "rejected", "promoted"]


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def local_name(name: str) -> str:
    """An IRI-safe local name: non-alphanumerics become '_'."""
    safe = "".join(character if character.isalnum() else "_" for character in name)
    return safe.strip("_") or "unnamed"


_XSD_LOCAL_NAMES: dict[str, str] = {
    "string": "string",
    "number": "decimal",
    "integer": "integer",
    "boolean": "boolean",
    "date": "date",
    "datetime": "dateTime",
    "object": "string",
    "array": "string",
}


def xsd_local_name(value_type: str) -> str:
    """The XSD datatype for a JSON value type (``number`` is ``decimal``); unknown types are ``string``.

    The one map from JSON value types to XSD, for SHACL, OWL, JSON-LD and literals.
    """

    return _XSD_LOCAL_NAMES.get(value_type, "string")


@dataclass(frozen=True, slots=True)
class VocabularyProperty:
    """A property as a vocabulary declares it; names are local names, and no names means "not constrained"."""

    name: str
    is_object: bool
    domains: tuple[str, ...]
    ranges: tuple[str, ...]
    description: str | None = None


def _all_or_none(uses: list[list[str]]) -> tuple[str, ...]:
    """The names of every use, each once, or none when one use leaves them open."""

    return tuple(dict.fromkeys(name for use in uses for name in use)) if all(uses) else ()


def _owl_any_of(names: list[str], kind: str) -> str:
    return names[0] if len(names) == 1 else f"[ a {kind} ; owl:unionOf ( {' '.join(names)} ) ]"


class PropertyDefinition(BaseModel):
    """Definition for a node or relationship property."""

    model_config = ConfigDict(extra="forbid")

    name: str
    value_type: JsonType = "string"
    required: bool = False
    nullable: bool = True
    unique: bool = False
    source_column: str | None = None
    null_rate: float = 0.0
    confidence: float = 1.0
    status: SchemaLifecycleStatus = "proposed"
    description: str | None = None


class NodeTypeDefinition(BaseModel):
    """Allowed node/entity type definition."""

    model_config = ConfigDict(extra="forbid")

    name: str
    properties: list[PropertyDefinition] = Field(default_factory=list)
    primary_keys: list[str] = Field(default_factory=list)
    source_table: str | None = None
    status: SchemaLifecycleStatus = "proposed"
    confidence: float = 1.0
    description: str | None = None

    @property
    def required_properties(self) -> set[str]:
        return {item.name for item in self.properties if item.required}


class RelationshipTypeDefinition(BaseModel):
    """Allowed relationship type with optional domain/range constraints."""

    model_config = ConfigDict(extra="forbid")

    name: str
    source_types: list[str] = Field(default_factory=list)
    target_types: list[str] = Field(default_factory=list)
    properties: list[PropertyDefinition] = Field(default_factory=list)
    source_columns: list[str] = Field(default_factory=list)
    target_columns: list[str] = Field(default_factory=list)
    status: SchemaLifecycleStatus = "proposed"
    confidence: float = 1.0
    description: str | None = None


class GraphSchema(BaseModel):
    """Versioned schema registry payload."""

    model_config = ConfigDict(extra="forbid")

    schema_id: str = "default"
    version: str = "v1"
    namespace: str = "urn:kg:schema:"
    status: SchemaLifecycleStatus = "proposed"
    node_types: list[NodeTypeDefinition] = Field(default_factory=list)
    relationship_types: list[RelationshipTypeDefinition] = Field(default_factory=list)
    metadata: dict[str, object] = Field(default_factory=dict)
    created_at: str = Field(default_factory=_now_iso)

    def with_status(self, status: SchemaLifecycleStatus) -> GraphSchema:
        """Return a copy of the schema with lifecycle status propagated."""

        return self.model_copy(
            update={
                "status": status,
                "node_types": [
                    node.model_copy(
                        update={
                            "status": status,
                            "properties": [
                                prop.model_copy(update={"status": status})
                                for prop in node.properties
                            ],
                        }
                    )
                    for node in self.node_types
                ],
                "relationship_types": [
                    relation.model_copy(
                        update={
                            "status": status,
                            "properties": [
                                prop.model_copy(update={"status": status})
                                for prop in relation.properties
                            ],
                        }
                    )
                    for relation in self.relationship_types
                ],
            }
        )

    def approve(self) -> GraphSchema:
        """Mark a proposed schema as approved by human or policy review."""

        return self.with_status("approved")

    def reject(self) -> GraphSchema:
        """Mark a proposed schema as rejected."""

        return self.with_status("rejected")

    def promote(self) -> GraphSchema:
        """Mark an approved schema as promoted into the active registry."""

        return self.with_status("promoted")

    def to_shacl_turtle(self) -> str:
        """Node and relationship constraints as SHACL Turtle."""

        kg = Namespace(self.namespace)
        shapes = []
        for node in self.node_types:
            properties = [
                PropertyShape(
                    kg[local_name(item.name)],
                    datatype=XSD[xsd_local_name(item.value_type)],
                    min_count=1 if item.required else None,
                    max_count=1,
                )
                for item in node.properties
            ]
            for name, targets in self._targets_from(node.name).items():
                classes = tuple(kg[target] for target in targets)
                properties.append(
                    PropertyShape(
                        kg[name],
                        value_class=classes[0] if len(classes) == 1 else None,
                        any_of_classes=classes if len(classes) > 1 else (),
                    )
                )
            shapes.append(
                NodeShape(
                    kg[f"{local_name(node.name)}Shape"],
                    target_class=kg[local_name(node.name)],
                    properties=tuple(properties),
                )
            )
        return shapes_turtle(shapes, prefixes={"kg": self.namespace})

    def vocabulary_properties(self) -> list[VocabularyProperty]:
        """Every property once, with all the classes and value types it is used with.

        Two node types may both have a ``name``. In RDF that is one property, and stating
        ``rdfs:domain`` once per use would say that whatever has a name is both types.
        """

        uses: dict[tuple[str, bool], list[tuple[list[str], list[str], str | None]]] = defaultdict(list)
        for node in self.node_types:
            for item in node.properties:
                uses[local_name(item.name), False].append(
                    ([local_name(node.name)], [xsd_local_name(item.value_type)], item.description))
        for relationship in self.relationship_types:
            uses[local_name(relationship.name), True].append(
                ([local_name(name) for name in relationship.source_types],
                 [local_name(name) for name in relationship.target_types], relationship.description))
        return [
            VocabularyProperty(
                name, is_object, _all_or_none([use[0] for use in entries]), _all_or_none([use[1] for use in entries]),
                next((use[2] for use in entries if use[2]), None))
            for (name, is_object), entries in uses.items()
        ]

    def _targets_from(self, node_type: str) -> dict[str, tuple[str, ...]]:
        """The classes each relationship of ``node_type`` may point to; none means any."""

        targets: dict[str, list[list[str]]] = defaultdict(list)
        for relationship in self.relationship_types:
            if node_type in relationship.source_types:
                targets[local_name(relationship.name)].append([local_name(name) for name in relationship.target_types])
        return {name: _all_or_none(entries) for name, entries in targets.items()}

    def to_owl_turtle(self) -> str:
        """An OWL vocabulary of the classes and properties.

        A property used with several classes gets their union as its domain or range, and
        one whose classes are unknown gets no domain or range, so that a reasoner never
        gives a node a type the schema does not.
        """

        lines = [
            "@prefix owl: <http://www.w3.org/2002/07/owl#> .",
            "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
            "@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .",
            f"@prefix kg: <{self.namespace}> .",
            "",
            "kg:Ontology a owl:Ontology .",
            "",
        ]
        for node in self.node_types:
            lines.append(f"kg:{local_name(node.name)} a owl:Class .")
        if self.node_types:
            lines.append("")
        for item in self.vocabulary_properties():
            statements = [f"kg:{item.name} a owl:{'ObjectProperty' if item.is_object else 'DatatypeProperty'}"]
            if item.domains:
                statements.append(f"rdfs:domain {_owl_any_of([f'kg:{name}' for name in item.domains], 'owl:Class')}")
            if item.ranges and item.is_object:
                statements.append(f"rdfs:range {_owl_any_of([f'kg:{name}' for name in item.ranges], 'owl:Class')}")
            elif item.ranges:
                statements.append(f"rdfs:range {_owl_any_of([f'xsd:{name}' for name in item.ranges], 'rdfs:Datatype')}")
            lines.extend([" ;\n  ".join(statements) + " .", ""])
        return "\n".join(lines).rstrip() + "\n"


class SchemaDiffReport(BaseModel):
    """Human-readable schema diff between two proposal runs."""

    model_config = ConfigDict(extra="forbid")

    added_node_types: list[str] = Field(default_factory=list)
    removed_node_types: list[str] = Field(default_factory=list)
    changed_node_types: list[str] = Field(default_factory=list)
    added_relationship_types: list[str] = Field(default_factory=list)
    removed_relationship_types: list[str] = Field(default_factory=list)
    changed_relationship_types: list[str] = Field(default_factory=list)

    @property
    def has_changes(self) -> bool:
        return any(
            [
                self.added_node_types,
                self.removed_node_types,
                self.changed_node_types,
                self.added_relationship_types,
                self.removed_relationship_types,
                self.changed_relationship_types,
            ]
        )


def diff_graph_schemas(previous: GraphSchema, current: GraphSchema) -> SchemaDiffReport:
    """Return a deterministic diff report for two graph schemas."""

    previous_nodes = {node.name: node for node in previous.node_types}
    current_nodes = {node.name: node for node in current.node_types}
    previous_relationships = {
        relationship.name: relationship
        for relationship in previous.relationship_types
    }
    current_relationships = {
        relationship.name: relationship
        for relationship in current.relationship_types
    }
    return SchemaDiffReport(
        added_node_types=sorted(set(current_nodes) - set(previous_nodes)),
        removed_node_types=sorted(set(previous_nodes) - set(current_nodes)),
        changed_node_types=sorted(
            name
            for name in set(previous_nodes) & set(current_nodes)
            if previous_nodes[name].model_dump(mode="json")
            != current_nodes[name].model_dump(mode="json")
        ),
        added_relationship_types=sorted(
            set(current_relationships) - set(previous_relationships)
        ),
        removed_relationship_types=sorted(
            set(previous_relationships) - set(current_relationships)
        ),
        changed_relationship_types=sorted(
            name
            for name in set(previous_relationships) & set(current_relationships)
            if previous_relationships[name].model_dump(mode="json")
            != current_relationships[name].model_dump(mode="json")
        ),
    )


class SchemaRegistry:
    """In-memory schema registry used by validators and extractors."""

    def __init__(self, schema: GraphSchema | None = None) -> None:
        self.schema = schema or GraphSchema()
        self._node_types = {item.name: item for item in self.schema.node_types}
        self._relationship_types = {item.name: item for item in self.schema.relationship_types}

    @classmethod
    def permissive(cls) -> SchemaRegistry:
        """Build a registry that allows any type."""

        return cls(GraphSchema(schema_id="permissive", version="v1"))

    @classmethod
    def from_allowed_types(
        cls,
        *,
        node_types: list[str],
        relationship_types: list[str],
        schema_id: str = "configured",
        version: str = "v1",
    ) -> SchemaRegistry:
        """Build a lightweight schema from allowed label lists."""

        return cls(
            GraphSchema(
                schema_id=schema_id,
                version=version,
                node_types=[NodeTypeDefinition(name=name) for name in node_types],
                relationship_types=[RelationshipTypeDefinition(name=name) for name in relationship_types],
            )
        )

    def validate_entity_type(self, entity_type: str) -> bool:
        """Return true when the entity type is allowed."""

        return not self._node_types or entity_type in self._node_types

    def validate_relationship_type(self, relationship_type: str) -> bool:
        """Return true when the relationship type is allowed."""

        return not self._relationship_types or relationship_type in self._relationship_types

    def validate_relationship(
        self,
        relationship_type: str,
        *,
        source_type: str | None = None,
        target_type: str | None = None,
    ) -> bool:
        """Validate relationship label and optional domain/range constraints."""

        definition = self._relationship_types.get(relationship_type)
        if definition is None:
            return not self._relationship_types
        if source_type and definition.source_types and source_type not in definition.source_types:
            return False
        return not (target_type and definition.target_types and target_type not in definition.target_types)

    def required_properties_for(self, entity_type: str) -> set[str]:
        """Return required properties for a node type."""

        definition = self._node_types.get(entity_type)
        return set() if definition is None else definition.required_properties


__all__ = [
    "GraphSchema",
    "JsonType",
    "NodeTypeDefinition",
    "PropertyDefinition",
    "RelationshipTypeDefinition",
    "SchemaDiffReport",
    "SchemaLifecycleStatus",
    "SchemaRegistry",
    "VocabularyProperty",
    "diff_graph_schemas",
]
