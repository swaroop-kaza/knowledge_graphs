"""Contract tier: every checked action leaves a record that says who, what, when, under which rule, and cannot be altered unseen."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from knowledge_graphs.capabilities.graph_query.knowledge import QueryableGraph
from knowledge_graphs.capabilities.provenance_versioning.manifests import RunManifest
from knowledge_graphs.capabilities.semantic_layer_governance.audit import AuditLog
from knowledge_graphs.capabilities.semantic_layer_governance.policies import (
    NotPermitted,
    PolicyGuard,
)
from knowledge_graphs.domain.models import SourceRecord, canonical_sha256
from knowledge_graphs.domain.policy import Policy, Principal, Rule, ruling

ANA, BOT = Principal("Ana", ("steward", "analyst")), Principal("bot", ("agent",))


def policy(version: str = "1", *rules: Rule, **more: Any) -> Policy:
    rules = rules or (
        Rule(rule_id="read", effect="permit", actions=("read",), targets=("type:*", "property:*"), duties=("cite the source",)),
        Rule(rule_id="mail", effect="prohibit", targets=("property:*.Email",), roles=("agent",), why="addresses are private"),
        Rule(rule_id="write", effect="permit", actions=("write",), targets=("type:Note",), roles=("steward",), duties=("tell the owner",)),
    )
    return Policy(policy_id="data", version=version, title="Data use", owner="Legal", rules=rules, **more)


@pytest.mark.parametrize(("who", "action", "target", "effect", "rule"), [
    (BOT, "read", "type:Customer", "permit", "read"),
    (BOT, "READ", "TYPE:customer", "permit", "read"),
    (BOT, "read", "property:Customer.email", "prohibit", "mail"),
    (ANA, "read", "property:Customer.Email", "permit", "read"),
    (ANA, "write", "type:Note", "permit", "write"),
    (BOT, "write", "type:Note", "prohibit", ""),
    (Principal("nobody"), "delete", "type:Customer", "prohibit", ""),
])
def test_a_prohibition_beats_a_permission_and_silence_is_no(who: Principal, action: str, target: str, effect: str, rule: str) -> None:
    found = ruling([policy()], who, action, target)
    assert (found.effect, found.rule_id) == (effect, rule)


def test_silence_is_yes_only_if_every_policy_says_so() -> None:
    lenient = Policy(policy_id="lenient", version="1", default="permit")
    assert ruling([lenient], BOT, "read", "tool:x").effect == "permit"
    assert ruling([lenient, policy()], BOT, "read", "tool:x").effect == "prohibit"
    assert ruling([], BOT, "read", "tool:x").effect == "prohibit"


def test_every_decision_is_on_record_with_its_grounds() -> None:
    guard = PolicyGuard([policy()])
    allowed = guard.require(ANA, "write", ["type:Note"], {"text": "call ana@ruiz.example"})
    assert allowed.duties == ("tell the owner",) and allowed.reason == ""
    with pytest.raises(NotPermitted, match="bot may not read property:Customer.Email: addresses are private") as refused:
        guard.require(BOT, "read", ["type:Customer", "property:Customer.Email"])
    assert refused.value.decision.duties == (), "nothing is owed for what was not done"
    first, second = (record["body"] for record in guard.log.records("decision"))
    assert (first["principal"], first["action"], first["effect"]) == ("Ana", "write", "permit")
    assert first["inputs"] == {"text": "call [REDACTED]"} and first["inputs_sha256"] == canonical_sha256({"text": "call ana@ruiz.example"})
    assert [(item["target"], item["effect"], item["policy_version"], item["rule_id"]) for item in second["rulings"]] == [
        ("type:Customer", "permit", "1", "read"), ("property:Customer.Email", "prohibit", "1", "mail")]
    with pytest.raises(ValueError, match="at least one target"):
        guard.check(ANA, "read", [])


def test_a_new_version_replaces_the_old_which_stays_on_record() -> None:
    guard = PolicyGuard([policy()])
    guard.check(BOT, "read", ["type:Customer"])
    guard.adopt(policy("2", Rule(rule_id="closed", effect="prohibit", targets=("*",), why="under review")))
    assert guard.check(BOT, "read", ["type:Customer"]).rulings[0].policy_version == "2"
    assert [(record["body"]["version"], len(record["body"]["rules"])) for record in guard.log.records("policy")] == [("1", 3), ("2", 1)]
    with pytest.raises(ValueError, match="version 2 is on record with other rules"):
        guard.adopt(policy("2"))


def test_the_log_survives_a_restart_and_shows_any_change(tmp_path: Path) -> None:
    path = tmp_path / "log" / "decisions.jsonl"
    for _ in range(2):
        guard = PolicyGuard([policy()], log=AuditLog(path))
        guard.check(BOT, "read", ["type:Customer"])
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3 and AuditLog(path).seal == guard.log.seal, "the policy is recorded once"

    def reopened(*kept: str) -> str:
        path.write_text("\n".join(kept) + "\n", encoding="utf-8")
        with pytest.raises(ValueError) as told:
            AuditLog(path)
        return str(told.value)

    changed = json.loads(lines[1])
    changed["body"]["effect"] = "prohibit"
    assert "record 2 was changed" in reopened(lines[0], json.dumps(changed), lines[2])
    assert "removed, added or moved" in reopened(lines[0], lines[2])
    assert "removed, added or moved" in reopened(lines[1], lines[0], lines[2])


def test_audit_questions_are_answered_from_the_log_as_a_graph() -> None:
    guard = PolicyGuard([policy()])
    guard.check(ANA, "read", ["property:Customer.Email"])
    guard.check(BOT, "read", ["property:Customer.Email", "type:Customer"])
    guard.adopt(policy("2", Rule(rule_id="closed", effect="prohibit", targets=("*",), why="under review")))
    guard.check(BOT, "read", ["type:Customer"])
    run = RunManifest.start(pipeline_name="nightly", sources=[SourceRecord(source_id="s-9", source_type="csv", source_name="crm.csv")])
    asked = QueryableGraph.of(guard.graph([run])).engine
    refused = "MATCH (d:Decision {outcome: 'prohibit'})-[:asked_by]->(a:Agent), (d)-[:settled_by]->(r:Rule {effect: 'prohibit'})<-[:has_rule]-(p:Policy)"
    assert asked.execute(f"{refused} RETURN a.name, p.version, r.why ORDER BY p.version").rows == (
        ("bot", "1", "addresses are private"), ("bot", "2", "under review"))
    who_saw = "MATCH (d:Decision {outcome: 'permit'})-[:about]->(t:Target {name: 'property:Customer.Email'}), (d)-[:asked_by]->(a:Agent) RETURN a.name"
    assert asked.execute(who_saw).rows == (("Ana",),)
    assert asked.execute("MATCH (r:Run)-[:read]->(s:Dataset) RETURN r.pipeline, s.name, s.version").rows == (("nightly", "crm.csv", "s-9"),)


def test_a_policy_is_read_from_a_file(tmp_path: Path) -> None:
    (tmp_path / "policy.yaml").write_text(
        "policy_id: data\nversion: '1'\nrules:\n  - {rule_id: r, effect: permit, targets: ['type:*']}\n", encoding="utf-8")
    read = Policy.from_yaml(tmp_path / "policy.yaml")
    assert read.rules[0].covers((), "read", "type:Customer") and len(read.sha256) == 64
