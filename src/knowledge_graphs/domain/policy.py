"""Policies as data: who may do what to what, and how a request is ruled on.

One model for every place that has to ask "is this allowed?": the semantic layer, the
filtered view of a graph, and the tools an agent calls. The words follow ODRL (permission,
prohibition, duty), so a policy can be published in that vocabulary.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from knowledge_graphs.domain.models import canonical_sha256

Effect = Literal["permit", "prohibit"]


@dataclass(frozen=True, slots=True)
class Principal:
    """Who is asking: a person, a service or an agent, and the roles it acts in."""

    name: str
    roles: tuple[str, ...] = ()


class Rule(BaseModel):
    """One permission or prohibition.

    ``targets`` are ``type:Customer``, ``property:Customer.Email``, ``relationship:has_customer``,
    ``term:revenue`` or ``tool:run_query``; ``*`` stands for any text and letter case does not
    matter. ``duties`` are what whoever is permitted must then do.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    rule_id: str = Field(min_length=1)
    effect: Effect
    actions: tuple[str, ...] = ("*",)
    targets: tuple[str, ...] = Field(min_length=1)
    roles: tuple[str, ...] = ("*",)
    duties: tuple[str, ...] = ()
    why: str = ""

    def covers(self, roles: Iterable[str], action: str, target: str) -> bool:
        return (_matches(self.actions, [action]) and _matches(self.targets, [target])
                and ("*" in self.roles or _matches(self.roles, roles)))


class Policy(BaseModel):
    """A versioned set of rules with an owner. ``default`` answers what no rule covers."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    policy_id: str = Field(min_length=1)
    version: str = Field(min_length=1)
    title: str = ""
    owner: str = ""
    default: Effect = "prohibit"
    rules: tuple[Rule, ...] = ()

    @classmethod
    def from_yaml(cls, path: str | Path) -> Policy:
        return cls.model_validate(yaml.safe_load(Path(path).read_text(encoding="utf-8")))

    @property
    def sha256(self) -> str:
        return canonical_sha256(self.model_dump(mode="json"))


@dataclass(frozen=True, slots=True)
class Ruling:
    """What one or more policies say about one target, and the rule that settled it (none for a default)."""

    target: str
    effect: Effect
    policy_id: str = ""
    policy_version: str = ""
    rule_id: str = ""
    duties: tuple[str, ...] = ()
    why: str = "no rule permits it"


def ruling(policies: Iterable[Policy], principal: Principal, action: str, target: str) -> Ruling:
    """A prohibition beats every permission; what no rule covers is allowed only if every policy's default is."""

    policies = list(policies)
    covering = [(policy, rule) for policy in policies for rule in policy.rules
                if rule.covers(principal.roles, action, target)]
    for effect in ("prohibit", "permit"):
        if found := [(policy, rule) for policy, rule in covering if rule.effect == effect]:
            policy, rule = found[0]
            duties = tuple(dict.fromkeys(duty for _, item in found for duty in item.duties))
            return Ruling(target, rule.effect, policy.policy_id, policy.version, rule.rule_id, duties, rule.why)
    if policies and all(policy.default == "permit" for policy in policies):
        return Ruling(target, "permit", policies[0].policy_id, policies[0].version, why="permitted unless prohibited")
    return Ruling(target, "prohibit")


def _matches(patterns: Iterable[str], values: Iterable[str]) -> bool:
    values = [value.casefold() for value in values]
    return any(fnmatchcase(value, pattern.casefold()) for pattern in patterns for value in values)


__all__ = ["Effect", "Policy", "Principal", "Rule", "Ruling", "ruling"]
