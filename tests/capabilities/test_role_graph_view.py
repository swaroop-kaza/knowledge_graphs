"""Contract tier: what a role may not read is not in its copy of the graph, so no question can bring it out."""

from __future__ import annotations

from pathlib import Path

from knowledge_graphs.capabilities.construction_pipeline.api import construct_kg
from knowledge_graphs.capabilities.graph_query.knowledge import QueryableGraph
from knowledge_graphs.capabilities.privacy_federation.access import RoleGraphView
from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode
from knowledge_graphs.domain.policy import Policy, Principal, Rule

NURSE, AGENT = Principal("Noa", ("nurse",)), Principal("bot", ("agent",))
POLICY = Policy(policy_id="ward", version="1", rules=(
    Rule(rule_id="read", effect="permit", actions=("read",), targets=("*",)),
    Rule(rule_id="who", effect="prohibit", targets=("property:Patient.*Name", "relationship:visited_by", "property:has_illness.note"), roles=("agent",)),
    Rule(rule_id="cases", effect="prohibit", targets=("type:Sealed",), roles=("agent",)),
))


def ward() -> PropertyGraph:
    nodes = [
        PropertyNode(node_id="p1", labels=["Entity", "Patient"], properties={"firstName": "Ada", "lastName": "Byron", "ward": "A"}),
        PropertyNode(node_id="p2", labels=["Entity", "Patient", "Sealed"], properties={"firstName": "Max", "lastName": "Born", "ward": "A"}),
        PropertyNode(node_id="i1", labels=["Entity", "Illness"], properties={"name": "Flu"}),
        PropertyNode(node_id="v1", labels=["Entity", "Visitor"], properties={"name": "Annabella"}),
    ]
    edges = [PropertyEdge(edge_id="e1", source_id="p1", target_id="i1", type="has_illness", properties={"since": 2024, "note": "told Byron"}),
             PropertyEdge(edge_id="e2", source_id="p2", target_id="i1", type="has_illness"),
             PropertyEdge(edge_id="e3", source_id="p1", target_id="v1", type="visited_by")]
    return PropertyGraph(nodes=nodes, edges=edges)


def test_hidden_types_properties_and_relationships_are_not_in_the_copy() -> None:
    whole, part = (RoleGraphView([POLICY]).view(ward(), who) for who in (NURSE, AGENT))
    assert (len(whole.nodes), len(whole.edges)) == (4, 3)
    text = part.to_json()
    for secret in ("Ada", "Byron", "Max", "Born", "p2", "visited_by"):
        assert secret not in text, secret
    (patient,) = [node for node in part.nodes if "Patient" in node.labels]
    assert patient.properties == {"ward": "A", "name": "Patient p1"}
    assert [(edge.type, edge.properties) for edge in part.edges] == [("has_illness", {"since": 2024})]


def test_a_count_tells_nothing_about_what_is_hidden() -> None:
    asked = QueryableGraph.of(RoleGraphView([POLICY]).view(ward(), AGENT))
    assert asked.engine.execute("MATCH (p:Patient)-[:has_illness]->(i:Illness) RETURN count(p)").rows == ((1,),)
    assert asked.schema.problems("MATCH (p:Patient) WHERE p.lastName = 'Byron' RETURN count(p)", "cypher")
    assert "Byron" not in asked.values and "Annabella" in asked.values


def test_without_a_permission_the_copy_is_empty() -> None:
    assert not RoleGraphView([]).view(ward(), NURSE).nodes


def test_the_rows_a_built_graph_quotes_as_evidence_do_not_slip_through(tmp_path: Path) -> None:
    (tmp_path / "staff.csv").write_text("staff_id,name,salary\n1,Ada,91234\n2,Max,81234\n", encoding="utf-8")
    graph = construct_kg(tmp_path / "staff.csv", source_type="csv").property_graph
    assert "91234" in graph.to_json()
    closed = Policy(policy_id="pay", version="1", rules=(
        Rule(rule_id="read", effect="permit", targets=("*",)), Rule(rule_id="pay", effect="prohibit", targets=("property:*.salary",))))
    text = RoleGraphView([closed]).view(graph, AGENT).to_json()
    assert "91234" not in text and "Ada" in text
