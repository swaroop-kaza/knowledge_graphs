"""Load and validate ``catalog/taxonomy.yaml`` and compile its matchers."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

REQUIRED_CAPABILITY_FIELDS = (
    "id", "layer", "name", "summary", "why", "how", "port", "implement", "test", "pitfalls", "match",
)
FACETS = ("domains", "modalities", "genres", "paradigms")

# The exact keys each record may carry. An unexpected key almost always means a
# YAML slip — an unquoted comma inside ``{...}`` silently splits a value into a
# truncated value plus a junk key — so unknown keys are errors, not extras.
_MATCHER_KEYS = frozenset({"id", "name", "match"})
RECORD_KEYS: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    # section: (required, allowed)
    "layers": (frozenset({"id", "name", "question", "summary"}),) * 2,
    "capabilities": (
        frozenset(REQUIRED_CAPABILITY_FIELDS),
        frozenset(REQUIRED_CAPABILITY_FIELDS) | {"depends_on", "techniques"},
    ),
    "techniques": (_MATCHER_KEYS,) * 2,
    **{facet: (_MATCHER_KEYS,) * 2 for facet in FACETS},
    "concepts": (frozenset({"term", "capability", "definition"}),) * 2,
}
TOP_LEVEL_KEYS = frozenset({"version", *RECORD_KEYS} - {"techniques"})


def _compile(patterns: list[str]) -> re.Pattern[str] | None:
    if not patterns:
        return None
    return re.compile("|".join(f"(?:{p})" for p in patterns), re.IGNORECASE)


@dataclass
class Technique:
    id: str
    name: str
    capability: str
    patterns: list[str]
    regex: re.Pattern[str] | None = None


@dataclass
class Capability:
    id: str
    layer: str
    name: str
    data: dict
    patterns: list[str]
    techniques: list[Technique] = field(default_factory=list)
    regex: re.Pattern[str] | None = None


@dataclass
class FacetValue:
    facet: str
    id: str
    name: str
    regex: re.Pattern[str] | None


@dataclass
class Taxonomy:
    version: int
    layers: list[dict]
    capabilities: list[Capability]
    facets: dict[str, list[FacetValue]]
    raw: dict

    @property
    def by_id(self) -> dict[str, Capability]:
        return {c.id: c for c in self.capabilities}

    @property
    def techniques(self) -> dict[str, Technique]:
        return {t.id: t for c in self.capabilities for t in c.techniques}


class TaxonomyError(ValueError):
    pass


def validate(raw: dict) -> list[str]:
    """Return every structural problem; an empty list means the taxonomy is sound."""
    problems: list[str] = list(_shape_problems(raw))
    layers = {layer["id"] for layer in raw.get("layers", [])}
    cap_ids: list[str] = []
    tech_ids: list[str] = []
    for cap in raw.get("capabilities", []):
        missing = [f for f in REQUIRED_CAPABILITY_FIELDS if not cap.get(f)]
        if missing:
            problems.append(f"capability {cap.get('id', '?')}: missing {missing}")
        if cap.get("layer") not in layers:
            problems.append(f"capability {cap.get('id')}: unknown layer {cap.get('layer')}")
        cap_ids.append(cap.get("id"))
        for tech in cap.get("techniques", []):
            tech_ids.append(tech.get("id"))
            if not tech.get("match"):
                problems.append(f"technique {tech.get('id')}: no matcher")
    for kind, ids in (("capability", cap_ids), ("technique", tech_ids)):
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            problems.append(f"duplicate {kind} ids: {dupes}")
    overlap = sorted(set(cap_ids) & set(tech_ids))
    if overlap:
        problems.append(f"ids used as both capability and technique: {overlap}")
    known = set(cap_ids)
    for cap in raw.get("capabilities", []):
        for dep in cap.get("depends_on", []) or []:
            if dep not in known:
                problems.append(f"capability {cap['id']}: depends on unknown {dep}")
    for facet in FACETS:
        ids = [v.get("id") for v in raw.get(facet, [])]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            problems.append(f"duplicate {facet} ids: {dupes}")
        for value in raw.get(facet, []):
            if "port" in value:
                problems.append(f"{facet} {value['id']}: facets must not declare a port")
    for pattern_owner, patterns in _all_patterns(raw):
        for pattern in patterns:
            try:
                re.compile(pattern, re.IGNORECASE)
            except re.error as exc:
                problems.append(f"{pattern_owner}: bad regex {pattern!r}: {exc}")
    for concept in raw.get("concepts", []):
        if concept.get("capability") not in known:
            problems.append(f"concept {concept.get('term')}: unknown capability {concept.get('capability')}")
    problems.extend(_dependency_cycles(raw))
    return problems


def _shape_problems(raw: dict):
    """Unknown or missing keys and empty values, per record type."""
    unknown_top = sorted(set(raw) - TOP_LEVEL_KEYS)
    if unknown_top:
        yield f"unknown top-level keys: {unknown_top}"
    records = [(section, rec) for section in RECORD_KEYS if section != "techniques" for rec in raw.get(section) or []]
    records += [("techniques", t) for cap in raw.get("capabilities") or [] for t in cap.get("techniques") or []]
    for section, rec in records:
        label = f"{section} {rec.get('id') or rec.get('term') or rec.get('kind') or '?'}"
        required, allowed = RECORD_KEYS[section]
        extra = sorted(set(rec) - allowed, key=str)
        if extra:
            yield f"{label}: unexpected keys {extra} (an unquoted comma inside {{...}}?)"
        missing = sorted(k for k in required if rec.get(k) in (None, "", []))
        if missing:
            yield f"{label}: missing or empty {missing}"


def _all_patterns(raw: dict):
    for cap in raw.get("capabilities", []):
        yield cap.get("id"), cap.get("match", [])
        for tech in cap.get("techniques", []):
            yield tech.get("id"), tech.get("match", [])
    for facet in FACETS:
        for value in raw.get(facet, []):
            yield f"{facet}.{value.get('id')}", value.get("match", [])


def _dependency_cycles(raw: dict) -> list[str]:
    graph = {c["id"]: list(c.get("depends_on", []) or []) for c in raw.get("capabilities", [])}
    state: dict[str, int] = {}
    cycles: list[str] = []

    def visit(node: str, path: list[str]) -> None:
        state[node] = 1
        for dep in graph.get(node, []):
            if state.get(dep) == 1:
                cycles.append("dependency cycle: " + " -> ".join(path + [node, dep]))
            elif state.get(dep) is None and dep in graph:
                visit(dep, path + [node])
        state[node] = 2

    for node in graph:
        if state.get(node) is None:
            visit(node, [])
    return cycles


def build_order(taxonomy: Taxonomy) -> list[str]:
    """Capabilities in dependency order (dependencies first, taxonomy order as tie-break)."""
    graph = {c.id: list(c.data.get("depends_on", []) or []) for c in taxonomy.capabilities}
    order: list[str] = []
    done: set[str] = set()

    def visit(node: str) -> None:
        if node in done:
            return
        done.add(node)
        for dep in graph[node]:
            visit(dep)
        order.append(node)

    for cap in taxonomy.capabilities:
        visit(cap.id)
    return order


def load_taxonomy(path: str | Path) -> Taxonomy:
    raw = yaml.safe_load(Path(path).read_text())
    problems = validate(raw)
    if problems:
        raise TaxonomyError("; ".join(problems))
    caps: list[Capability] = []
    for cap in raw["capabilities"]:
        capability = Capability(
            id=cap["id"], layer=cap["layer"], name=cap["name"], data=cap,
            patterns=cap["match"], regex=_compile(cap["match"]),
        )
        for tech in cap.get("techniques", []):
            capability.techniques.append(
                Technique(tech["id"], tech["name"], cap["id"], tech["match"], _compile(tech["match"]))
            )
        caps.append(capability)
    facets = {
        facet: [FacetValue(facet, v["id"], v["name"], _compile(v["match"])) for v in raw.get(facet, [])]
        for facet in FACETS
    }
    return Taxonomy(raw["version"], raw["layers"], caps, facets, raw)
