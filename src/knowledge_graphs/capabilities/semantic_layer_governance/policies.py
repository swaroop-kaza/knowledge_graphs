"""Ask before acting: one guard for every action, and a record of what it decided and why."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any

from knowledge_graphs.capabilities.privacy_federation.pii import PIIRedactionPolicy
from knowledge_graphs.capabilities.provenance_versioning.manifests import RunManifest
from knowledge_graphs.capabilities.semantic_layer_governance.audit import AuditLog
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode
from knowledge_graphs.domain.models import canonical_sha256, stable_id
from knowledge_graphs.domain.policy import Effect, Policy, Principal, Rule, Ruling, ruling


class NotPermitted(PermissionError):
    """A policy does not allow the action. Nothing was done; ``decision`` says which rule and why."""

    def __init__(self, decision: Decision) -> None:
        self.decision = decision
        super().__init__(decision.reason)


@dataclass(frozen=True, slots=True)
class Decision:
    """The record of one checked action: who, what, on what, when, and the rule that settled each target."""

    decision_id: str
    at: str
    principal: str
    roles: tuple[str, ...]
    action: str
    effect: Effect
    rulings: tuple[Ruling, ...]
    inputs: Mapping[str, Any]
    inputs_sha256: str

    @property
    def duties(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(duty for item in self.rulings for duty in item.duties)) if self.effect == "permit" else ()

    @property
    def reason(self) -> str:
        """Why not, or an empty text when the action is permitted."""

        refused = [item for item in self.rulings if item.effect == "prohibit"]
        return "; ".join(f"{self.principal} may not {self.action} {item.target}{f': {item.why}' if item.why else ''}"
                         for item in refused)


@variant(
    "semantic_layer_governance",
    "data_governance",
    name="policy_guard",
    role="operations",
    kind="rules",
    sources=[
        "s850115931e3",  # KG.GOV: Knowledge graphs as the backbone of data governance in AI (2024)
        "s873ff5ed70e",  # From Enterprise Knowledge Graphs to Policy-Compliant Agents: Governing Data, Models, and Autonomous (2026)
        "sf790556b4b3",  # A Five-Layer Reference Architecture for First-Party Enterprise Knowledge Graphs with GraphRAG Integra (2026)
    ],
)
class PolicyGuard:
    """Rules on actions by the policies in force and writes every decision down, permitted or not.

    A record names the policy, its version and the rule, so a later change of policy does
    not change what an old decision rested on; each version is in the log too. Personal
    data in the inputs is redacted before they are stored; their digest is of the inputs as given.
    """

    name = "policy_guard"

    def __init__(self, policies: Iterable[Policy], *, log: AuditLog | None = None,
                 redaction: PIIRedactionPolicy | None = None) -> None:
        self.log = log if log is not None else AuditLog()
        self.redaction = redaction or PIIRedactionPolicy()
        self.policies: tuple[Policy, ...] = ()
        for policy in policies:
            self.adopt(policy)

    def adopt(self, policy: Policy) -> None:
        """Put a policy in force, in place of an earlier version of it. Rules never change under a version's name."""

        known = {(item["body"]["policy_id"], item["body"]["version"]): item["body"] for item in self.log.records("policy")}
        body = policy.model_dump(mode="json")
        recorded = known.get((policy.policy_id, policy.version))
        if recorded is not None and recorded != body:
            raise ValueError(f"{policy.policy_id} version {policy.version} is on record with other rules; give this one a new version")
        self.policies = (*(item for item in self.policies if item.policy_id != policy.policy_id), policy)
        if recorded is None:
            self.log.append("policy", body)

    def check(self, principal: Principal, action: str, targets: Sequence[str], inputs: Mapping[str, Any] | None = None) -> Decision:
        """Permitted only if every target is. The decision is on record before this returns."""

        if not targets:
            raise ValueError("name at least one target; an action on nothing cannot be checked")
        rulings = tuple(ruling(self.policies, principal, action, target) for target in dict.fromkeys(targets))
        effect: Effect = "permit" if all(item.effect == "permit" for item in rulings) else "prohibit"
        given = dict(inputs or {})
        digest = canonical_sha256(given)
        body = {"principal": principal.name, "roles": principal.roles, "action": action, "effect": effect,
                "rulings": [asdict(item) for item in rulings], "inputs": self.redaction.redact_mapping(given),
                "inputs_sha256": digest}
        record = self.log.append("decision", body)
        return Decision(_decision_id(record["sha256"]), record["at"], principal.name, principal.roles, action, effect, rulings,
                        record["body"]["inputs"], digest)

    def require(self, principal: Principal, action: str, targets: Sequence[str], inputs: Mapping[str, Any] | None = None) -> Decision:
        """:meth:`check`, but a prohibited action raises :class:`NotPermitted`."""

        decision = self.check(principal, action, targets, inputs)
        if decision.effect == "prohibit":
            raise NotPermitted(decision)
        return decision

    def rules_for(self, target: str) -> tuple[tuple[Policy, Rule], ...]:
        """The rules in force that say something about ``target``, for any role and action."""

        return tuple((policy, rule) for policy in self.policies for rule in policy.rules
                     if rule.model_copy(update={"actions": ("*",), "roles": ("*",)}).covers((), "", target))

    def graph(self, runs: Iterable[RunManifest] = ()) -> PropertyGraph:
        """The log as a graph: policies and their rules, decisions, who asked for what, and the runs behind the data.

        Load it with ``QueryableGraph.of`` to ask who was refused what, under which version.
        """

        found = _Records()
        for record in self.log.records("policy"):
            body = record["body"]
            policy = found.node("Policy", f"{body['policy_id']}@{body['version']}", policy_id=body["policy_id"],
                                version=body["version"], title=body["title"], owner=body["owner"], in_force_from=record["at"])
            for rule in body["rules"]:
                found.edge(policy, "has_rule", found.rule(body["policy_id"], body["version"], rule["rule_id"], rule))
        for record in self.log.records("decision"):
            body = record["body"]
            decision = found.node("Decision", _decision_id(record["sha256"]), action=body["action"], outcome=body["effect"],
                                  decided_at=record["at"], inputs_sha256=body["inputs_sha256"])
            agent = found.node("Agent", body["principal"])
            found.edge(decision, "asked_by", agent)
            for role in body["roles"]:
                found.edge(decision, "in_role", found.node("Role", role))
            for item in body["rulings"]:
                found.edge(decision, "about", found.node("Target", item["target"]), outcome=item["effect"])
                if item["rule_id"]:
                    found.edge(decision, "settled_by", found.rule(item["policy_id"], item["policy_version"], item["rule_id"]))
        for run in runs:
            node = found.node("Run", run.run_id, pipeline=run.pipeline_name, run_status=run.status, started_at=run.started_at,
                              config_sha256=run.config_hash, code_version=run.git_commit)
            for source_id, name in zip(run.source_ids, run.source_names, strict=False):
                found.edge(node, "read", found.node("Dataset", name, version=source_id))
        return PropertyGraph(nodes=list(found.nodes.values()), edges=list(found.edges.values()))


class _Records:
    """Nodes and edges by name; the same thing named twice is one node."""

    def __init__(self) -> None:
        self.nodes: dict[str, PropertyNode] = {}
        self.edges: dict[str, PropertyEdge] = {}

    def node(self, label: str, name: str, **properties: Any) -> str:
        node_id = stable_id("governance", label, name)
        self.nodes.setdefault(node_id, PropertyNode(node_id=node_id, labels=[label], properties={"name": name, **properties}))
        return node_id

    def rule(self, policy_id: str, version: str, rule_id: str, rule: Mapping[str, Any] | None = None) -> str:
        said = {"effect": rule["effect"], "why": rule["why"]} | {
            key: ", ".join(rule[key]) for key in ("actions", "targets", "roles", "duties")} if rule else {}
        return self.node("Rule", f"{policy_id}@{version}#{rule_id}", **said)

    def edge(self, source: str, kind: str, target: str, **properties: Any) -> None:
        edge_id = stable_id("governance", source, kind, target)
        self.edges[edge_id] = PropertyEdge(edge_id=edge_id, source_id=source, target_id=target, type=kind, properties=properties)


def _decision_id(seal: str) -> str:
    return f"decision_{seal[:20]}"


__all__ = ["Decision", "NotPermitted", "PolicyGuard"]
