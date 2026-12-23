"""What a graph says, without the pipeline's own records of how it was made.

A constructed graph also holds mentions, claims, documents and one node per assertion,
and each node carries ids, evidence and merge decisions. They answer "where does this
come from?". A question about the world must not see them: they outnumber the knowledge
several times over, and a language model shown such a schema asks about the records.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from typing import Any

from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode
from knowledge_graphs.domain.models import JsonDict

RECORD_LABELS = frozenset({
    "Fact", "Mention", "Claim", "Document", "DocumentVersion", "Evidence", "Candidate", "Source", "SourceSnapshot",
})
"""Nodes that record the making of the graph."""

RECORD_PROPERTIES = frozenset({
    "_array_index", "_json_path", "_json_property_paths", "_root_index", "_row_index", "_source_table", "_stable_row_id",
    "assertion_count", "assertion_support", "business_key", "candidate_id", "candidate_ids", "candidate_names",
    "candidate_provenance", "canonical_edge_id", "canonical_entity_id", "canonical_id", "canonical_name",
    "canonical_value", "claim_kind", "concept_scheme", "confidence", "content_digest", "coreference_anchor",
    "coreference_cluster_id", "created_at", "csvw_primary_key", "csvw_table_url", "document_id", "document_version", "domain_claim_id", "domain_document_id",
    "domain_evidence_ids", "domain_mention_id", "event_roles", "evidence_ids", "evidence_locations", "evidence_support",
    "evidence_texts", "external_identity_decision_reason", "external_identity_nil", "external_identity_review_required",
    "external_identity_status", "extractor_name", "gazetteer_term", "gliner_label", "gliner_model", "identity_key", "identity_key_status", "identity_layer", "identity_scope", "identity_status",
    "mention_ids", "merge_group_size", "merge_reason", "merged_from", "modality", "negated", "object_entity_id",
    "object_mention_id", "object_surface", "original_source", "original_target", "promotion_status", "property_conflicts",
    "property_sources", "provenance_metadata", "raw_value", "raw_values", "rdf_subject_iri", "relation_provenance",
    "resolution_confidence", "resolution_method", "resolution_status", "resolver", "resource_role", "review_required",
    "review_state", "schema_version", "semantic_entity_type", "semantic_relation_key", "source_column",
    "source_columns", "source_ids", "source_names", "source_occurrences", "source_paths", "source_row_id",
    "source_table", "source_value", "source_values", "subject_entity_id", "subject_mention_id", "subject_surface", "surface_form",
    "survivor_candidate_id", "survivorship_policy", "target_columns", "technique",
})
"""Properties the construction pipeline writes; every other property is the user's data."""

_GENERIC_LABELS = frozenset({"Entity", "Resource"})


def knowledge_view(graph: PropertyGraph) -> PropertyGraph:
    """The entities, their own properties and the relations between them.

    A literal that a graph keeps as a node becomes a property of the node that points to
    it. A node gains a ``name`` when none of its properties spells one, or when what is left
    of it would be called something else.
    """

    literals = {node.node_id: node.properties.get("value") for node in graph.nodes if "Literal" in node.labels}
    kept = {node.node_id for node in graph.nodes if not RECORD_LABELS.intersection(node.labels)} - set(literals)
    values: dict[str, dict[str, list[Any]]] = defaultdict(lambda: defaultdict(list))
    edges = []
    for edge in graph.edges:
        if edge.source_id not in kept:
            continue
        if edge.target_id in literals:
            values[edge.source_id][local_name(edge.type)].append(literals[edge.target_id])
        elif edge.target_id in kept:
            edges.append(PropertyEdge(edge_id=edge.edge_id, source_id=edge.source_id, target_id=edge.target_id,
                                      type=edge.type, properties=_own_properties(edge.properties)))
    nodes = []
    for node in graph.nodes:
        if node.node_id not in kept:
            continue
        found = {key: items[0] if len(items) == 1 else items for key, items in values[node.node_id].items()}
        properties = {**found, **_own_properties(node.properties)}
        seen = PropertyNode(node_id=node.node_id, labels=entity_types(node), properties=properties)
        name = readable_name(node)
        if name not in properties.values() or readable_name(seen) != name:
            seen.properties["name"] = name
        nodes.append(seen)
    return PropertyGraph(nodes=nodes, edges=edges)


def entity_types(node: PropertyNode) -> list[str]:
    """A node's labels without those every node has; ``["Entity"]`` when nothing more is known."""

    return [label for label in node.labels if label not in _GENERIC_LABELS] or ["Entity"]


def readable_name(node: PropertyNode) -> str:
    """What a person would call the node.

    Its ``name`` in any letter case; else a first and last name; else its ``title`` or ``label``
    (after the names, because a person's title is their job); else the name construction
    settled on; else its type and key, such as ``Invoice 90``.
    """

    own = {re.sub(r"[\W_]+", "", key).casefold(): value.strip()
           for key, value in _own_properties(node.properties).items() if isinstance(value, str)}
    if own.get("firstname") and own.get("lastname"):
        own.setdefault("name", f"{own['firstname']} {own['lastname']}")
    for key in ("name", "title", "label"):
        if own.get(key):
            return own[key]
    for key in ("canonical_name", "name"):
        settled = str(node.properties.get(key) or "").strip()
        if settled and not settled.startswith("["):
            return settled
    key = str(node.properties.get("business_key") or "")
    if key.startswith("["):
        return f"{entity_types(node)[0]} {' '.join(map(str, json.loads(key)))}"
    return local_name(str(node.properties.get("iri") or node.node_id))


def local_name(term: str) -> str:
    """The last part of an IRI; any other text as it is."""

    return re.split(r"[#/]", term.rstrip("#/"))[-1] if "://" in term else term.rpartition(":")[2] if term.startswith("urn:") else term


def _own_properties(properties: JsonDict) -> JsonDict:
    """The user's properties: not the pipeline's, nor the ``name`` and ``code`` it derives itself.

    A ``start`` and an ``end`` are where a name stands in its text only if the evidence points
    there too; a contract has a start and an end of its own.
    """

    derived = set()
    places = [(place.get("start"), place.get("end")) for place in properties.get("evidence_locations") or () if place.get("kind") == "span"]
    if (properties.get("start"), properties.get("end")) in places:
        derived |= {"start", "end"}
    if "name" not in properties.get("property_sources", {"name": ""}):
        derived.add("name")
    if "concept_scheme" in properties:
        derived.add("code")
    return {key: value for key, value in properties.items()
            if key not in RECORD_PROPERTIES and key not in derived and value not in (None, "", [], {})}


__all__ = ["RECORD_LABELS", "RECORD_PROPERTIES", "entity_types", "knowledge_view", "local_name", "readable_name"]
