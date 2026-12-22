"""Contract tier: an agent gets bounded answers and no way to write, and every call is on record."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import anyio
import pytest
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

from knowledge_graphs.capabilities.agent_memory.port import Episode, Remembered
from knowledge_graphs.capabilities.agent_tool_interface.port import GraphTools
from knowledge_graphs.capabilities.agent_tool_interface.server import GraphMcpServer
from knowledge_graphs.capabilities.agent_tool_interface.toolbox import (
    READ_ONLY,
    REMEMBER,
    GraphToolbox,
    ToolLimits,
)
from knowledge_graphs.capabilities.graphrag.port import Context, Fact, Passage
from knowledge_graphs.capabilities.provenance_versioning.bitemporal import as_time
from knowledge_graphs.capabilities.semantic_layer_governance.audit import AuditLog
from knowledge_graphs.capabilities.semantic_layer_governance.port import TermError
from knowledge_graphs.core import discover
from knowledge_graphs.domain.graph_objects import PropertyGraph
from knowledge_graphs.domain.policy import Policy, Principal, Rule
from tests.capabilities.test_fact_verification_contract import studio
from tests.capabilities.test_graphrag_contract import WordCounts
from tests.capabilities.test_semantic_layer_contract import AGENT, OPEN, PRIVATE, TERMS, shop, term

NOTES = [Passage("p1", "Queen recorded Jazz in Montreux.", "d1")]


def toolbox(graph: PropertyGraph | None = None, **options: Any) -> GraphToolbox:
    return GraphToolbox(graph or studio(), **{"encoder": WordCounts(), "passages": NOTES, "single_valued": ["has artist"], **options})


class Notebook:
    """A memory that keeps what it is told."""

    name = "notebook"

    def __init__(self) -> None:
        self.told: list[tuple[str, str]] = []

    def add_episode(self, text: str, *, time: Any = None, actor: str = "user") -> Remembered:
        self.told.append((actor, text))
        return Remembered(Episode("e1", text, as_time("2026"), actor), ())

    def search(self, query: str, *, as_of: Any = None) -> Context:
        return Context(query, self.name, facts=(Fact("f1", "a", "Ada", "likes", f"tea {as_time(as_of)}"),))

    def forget(self, *, about: str = "", before: Any = None) -> int:
        return 0


# --------------------------------------------------------------------------- what the tools give
@pytest.mark.parametrize(("tool", "given", "holds"), [
    ("describe_graph", {}, ["\"Album\": {\"count\": 2", "(Album)-[:has_artist]->(Artist), 2 of them", "seconds (whole number), such as 182"]),
    ("find_entities", {"name": "mustafa"}, ['"id": "t1", "name": "Mustapha", "type": "Track"']),
    ("find_entities", {"name": "Jazz", "type": "album"}, ['[{"id": "b1", "name": "Jazz", "type": "Album"}]']),
    ("get_entity", {"entity": "Queen"}, ['"has artist (this) <-": ["Jazz [b1]"]', '"played in (this) ->": ["AC/DC [a2]"]']),
    ("get_entity", {"entity": "b1"}, ['"price": "8.45"', '"code": "J-1"', '"has artist (this) ->": ["Queen [a1]"]']),
    ("get_entity", {"entity": "Jazz"}, ["3 entities are called 'Jazz'; ask again with an id", '"id": "t4"']),
    ("find_path", {"start": "Mustapha", "end": "AC/DC"},
     ["Mustapha on album Jazz", "Jazz has artist Queen", "Queen played in AC/DC"]),
    ("find_path", {"start": "Queen", "end": "Queen"}, ['"facts": []']),
    ("find_path", {"start": "Queen", "end": "Opera"}, ["nothing connects them within 6 steps"]),
    ("query_graph", {"query": "MATCH (t:Track)-[:on_album]->(a:Album) RETURN a.name, count(t) ORDER BY a.name"},
     ['"rows": [["Jazz", 1], ["Powerage", 1]]']),
    ("query_graph", {"query": "MATCH (a:Artist) WHERE a.name = 'Quen' RETURN count(a)"}, ["the graph has no value 'Quen'", "'Queen'"]),
    ("search", {"question": "Where did Queen record?"}, ["Queen recorded Jazz in Montreux.", '"id": "p1"', "Jazz has artist Queen"]),
    ("verify_claim", {"subject": "Jazz", "relation": "has artist", "object": "AC/DC"}, ['"verdict": "refuted"', "Jazz has artist Queen"]),
    ("verify_claim", {"subject": "Queen", "relation": "toured", "object": "Peru"}, ['"verdict": "unknown"']),
])
def test_each_tool_answers_from_the_graph(tool: str, given: dict[str, Any], holds: list[str]) -> None:
    result = toolbox().call(tool, given)
    text = json.dumps(result.content)
    assert not result.error and not result.truncated
    for part in holds:
        assert part in text, text


def test_business_terms_and_memory_come_with_their_own_tools() -> None:
    plain = {tool.name for tool in toolbox().describe()}
    assert not plain & {"list_terms", "ask_terms", "recall", "remember"}
    held = toolbox(shop(), terms=TERMS, memory=Notebook())
    assert {tool.name for tool in held.describe()} - plain == {"list_terms", "ask_terms", "recall"}
    listed = {item["name"]: item for item in held.call("list_terms").content["terms"]}
    assert listed["orders"]["goes_with"] == ["client", "year", "paid", "home town"] and listed["takings"]["unit"] == "EUR"
    answer = held.call("ask_terms", {"request": "revenue by product top 1"}).content
    assert answer["rows"] == [["Ink", 16.0]] and answer["sources"] == ["shop.db#Line", "shop.db#Product"], "no folder, no server"
    assert "'profit' is not defined" in held.call("ask_terms", {"request": "profit"}).error
    assert "tea 2024-01-01" in str(held.call("recall", {"question": "What does Ada like?", "as_of": "2024"}).content)
    assert "Invalid isoformat" in held.call("recall", {"question": "What does Ada like?", "as_of": "long ago"}).error


# --------------------------------------------------------------------------- what an agent cannot do
@pytest.mark.parametrize("query", [
    "CREATE (a:Artist {name: 'Me'})", "MATCH (a:Artist) SET a.name = 'Me'", "MATCH (a:Artist) DETACH DELETE a", "DROP TABLE Artist",
    "MATCH (a:Artist) RETURN a; MATCH (a:Artist) DELETE a", "COPY Artist FROM '/etc/passwd'", "INSTALL httpfs", "CALL current_setting('threads') RETURN *",
])
def test_a_query_that_is_not_a_read_is_refused_and_changes_nothing(query: str) -> None:
    held = toolbox()
    result = held.call("query_graph", {"query": query})
    assert result.error and not result.content
    assert held.call("query_graph", {"query": "MATCH (a:Artist) RETURN count(a)"}).content["rows"] == [[2]]


def test_writing_needs_a_policy_that_permits_it() -> None:
    memory = Notebook()
    refused = toolbox(memory=memory).call("remember", {"text": "Ada likes tea."})
    assert "agent may not write tool:remember: no rule permits it" in refused.error and not memory.told
    trusted = toolbox(memory=memory, policies=[READ_ONLY, REMEMBER])
    assert [tool.name for tool in trusted.describe() if tool.writes] == ["remember"]
    assert trusted.call("remember", {"text": "Ada likes tea."}).content == {"episode": "e1", "facts": 0} and memory.told == [("agent", "Ada likes tea.")]


@pytest.mark.parametrize(("tool", "given", "told"), [
    ("drop_graph", {}, "there is no tool 'drop_graph'; there is describe_graph, find_entities"),
    ("find_path", {"start": "Queen"}, "end is needed: the name of an entity, or its id"),
    ("find_path", {"start": "Queen", "end": "  "}, "end is needed"),
    ("get_entity", {"entity": 7}, "entity is needed"),
    ("get_entity", {"entity": "Queen", "depth": 3}, "unknown argument depth; the arguments are: entity"),
    ("get_entity", {"entity": "Quen"}, "no entity is called 'Quen'; the closest are Queen [a1]"),
    ("find_entities", {"name": "Jazz", "type": "Song"}, "there is no type 'Song'; there is Album, Artist, Genre, Track"),
    ("query_graph", {"query": "MATCH (s:Song) RETURN s"}, "there is no type 'Song'"),
    ("query_graph", {"query": "MATCH (t:Track RETURN t"}, "Parser exception"),
    ("search", {"question": "why? " * 3000}, "the arguments may have 10000 characters, not 15"),
])
def test_a_call_that_cannot_be_carried_out_says_why_and_never_raises(tool: str, given: dict[str, Any], told: str) -> None:
    result = toolbox().call(tool, given)
    assert told in result.error and not result.content


def test_a_fault_in_a_tool_tells_the_agent_nothing_of_the_inside(caplog: pytest.LogCaptureFixture) -> None:
    class Broken(Notebook):
        def search(self, query: str, *, as_of: Any = None) -> Context:
            raise RuntimeError("password=hunter2 at /srv/secret")

    result = toolbox(memory=Broken()).call("recall", {"question": "What?"})
    assert result.error == "the tool failed (RuntimeError); this is a fault of the tool, not of the call" and "hunter2" in caplog.text


# --------------------------------------------------------------------------- bounds
@pytest.mark.parametrize("limits", [ToolLimits(rows=3), ToolLimits(characters=300), ToolLimits(characters=60), ToolLimits(text=5)])
def test_no_answer_is_larger_than_its_bounds_and_says_what_is_missing(limits: ToolLimits) -> None:
    held = toolbox(limits=limits)
    for tool, given in (("describe_graph", {}), ("find_entities", {"name": "a"}), ("get_entity", {"entity": "Queen"}),
                        ("query_graph", {"query": "MATCH (t:Track) RETURN t.name, t.seconds, t.writers"}), ("search", {"question": "Queen"})):
        result = held.call(tool, given)
        note = len(str(result.content.get("note", "")))
        assert len(json.dumps(result.content)) <= limits.characters + note + 20 and not result.error
        assert not result.truncated or result.content["note"]
    many = held.call("query_graph", {"query": "MATCH (a:Track), (b:Track) RETURN a.name, b.name, a.writers"})
    assert many.truncated and len(many.content.get("rows", [])) <= limits.rows


# --------------------------------------------------------------------------- what a role may see
def test_the_agent_works_on_the_part_of_the_graph_its_role_may_read() -> None:
    policy = Policy(policy_id="shop", version="3", rules=(OPEN, PRIVATE, Rule(rule_id="mail", effect="prohibit", targets=("property:Client.email",))))
    held = toolbox(shop(), principal=AGENT, policies=[policy], terms=TERMS)
    everything = json.dumps([held.call(tool, given).content for tool, given in (
        ("describe_graph", {}), ("get_entity", {"entity": "c1"}), ("find_entities", {"name": "Ruiz"}), ("list_terms", {}),
        ("search", {"question": "Which client is called Ana Ruiz?"}), ("query_graph", {"query": "MATCH (c:Client) RETURN c"}))])
    assert "Ruiz" not in everything and "ruiz" not in everything and "Ana" in everything
    assert "no property 'lastName'" in held.call("query_graph", {"query": "MATCH (c:Client) WHERE c.lastName = 'Ruiz' RETURN count(c)"}).error
    assert "Montreux" not in everything, "a text cannot be cut down by property, so none is shown once something is hidden"
    with pytest.raises(TermError):
        toolbox(shop(), terms=[term("colour", "dimension", "Product", "colour")])


# --------------------------------------------------------------------------- the record
def test_every_call_is_on_record_with_its_decision_and_outcome(tmp_path: Path) -> None:
    held = toolbox(log=AuditLog(tmp_path / "calls.jsonl"), principal=Principal("Mia's agent", ("agent",)), memory=Notebook())
    for tool, given in (("get_entity", {"entity": "Queen"}), ("get_entity", {}), ("nothing", {}), ("remember", {"text": "write to ada@home.example"})):
        held.call(tool, given)
    kept = AuditLog(tmp_path / "calls.jsonl")
    decisions, calls = ([record["body"] for record in kept.records(kind)] for kind in ("decision", "call"))
    assert [(item["effect"], item["rulings"][0]["target"]) for item in decisions] == [
        ("permit", "tool:get_entity"), ("permit", "tool:get_entity"), ("permit", "tool:nothing"), ("prohibit", "tool:remember")]
    assert [(item["tool"], item["principal"], bool(item["error"])) for item in calls] == [
        ("get_entity", "Mia's agent", False), ("get_entity", "Mia's agent", True), ("nothing", "Mia's agent", True), ("remember", "Mia's agent", True)]
    assert len({item["decision_id"] for item in calls}) == 4 and calls[0]["characters"] > 50
    assert "ada@home.example" not in (tmp_path / "calls.jsonl").read_text(encoding="utf-8")


# --------------------------------------------------------------------------- over the protocol
def test_a_client_finds_and_calls_the_same_tools_over_the_protocol() -> None:
    held = toolbox()

    async def talk() -> None:
        async with Client(GraphMcpServer(held).server) as client:
            listed = (await client.list_tools()).tools
            assert [(tool.name, tool.input_schema) for tool in listed] == [(tool.name, tool.parameters) for tool in held.describe()]
            assert all(tool.annotations and tool.annotations.read_only_hint for tool in listed)
            found = await client.call_tool("get_entity", {"entity": "a1"})
            assert found.structured_content == {**held.call("get_entity", {"entity": "a1"}).content, "truncated": False} and not found.is_error
            assert json.loads(found.content[0].text) == found.structured_content
            refused = await client.call_tool("query_graph", {"query": "CREATE (a:Artist {name: 'Me'})"})
            assert refused.is_error and refused.structured_content["error"]

    anyio.run(talk)


def test_the_command_serves_a_graph_file_to_another_process(tmp_path: Path) -> None:
    (tmp_path / "graph.json").write_text(shop().to_json(), encoding="utf-8")
    (tmp_path / "terms.yaml").write_text("terms:\n  - {name: orders, kind: measure, meaning: how many, of: Order}\n", encoding="utf-8")
    arguments = ["-m", "knowledge_graphs.cli.serve_mcp", str(tmp_path / "graph.json"), "--terms", str(tmp_path / "terms.yaml"),
                 "--log", str(tmp_path / "calls.jsonl"), "--name", "tester", "--single-valued", "from_client",
                 "--memory", str(tmp_path / "memory.json"), "--remember"]

    async def talk() -> None:
        server = StdioServerParameters(command=sys.executable, args=arguments, env={"PYTHONPATH": "src"})
        async with Client(stdio_client(server)) as client:
            assert {"recall", "remember"} <= {tool.name for tool in (await client.list_tools()).tools}
            assert (await client.call_tool("ask_terms", {"request": "orders"})).structured_content["rows"] == [[3]]

    anyio.run(talk)
    assert [record["body"]["principal"] for record in AuditLog(tmp_path / "calls.jsonl").records("call")] == ["tester"]


def test_the_command_says_what_is_wrong_with_a_file(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    from knowledge_graphs.cli.serve_mcp import main

    assert main([str(tmp_path / "missing.json")]) == 1


def test_the_tools_are_registered_behind_their_port() -> None:
    assert [spec.name for spec in discover().by_role("agent_tools")] == [toolbox().name] and isinstance(toolbox(), GraphTools)
