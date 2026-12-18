"""The atlas's Concepts & techniques page and its 52 capability pages, as Markdown for GitHub.

``catalog/generated/landscape.md`` is the landscape: the core ideas, then every capability
by layer. ``catalog/generated/capabilities/<id>.md`` is one capability as its atlas page
shows it: the evidence, why and how, its techniques, how this repository implements and
tests it, and its key sources.
"""

from __future__ import annotations

from typing import Any

from .charts import fmt_int, fmt_pct, fmt_x
from .icons import FIGURE, HEADING, LAYER, STATUS, VIEW, kind_label, status_label, with_icon
from .markdown import (
    GENERATED_NOTE,
    KIND_LABEL,
    code,
    folded,
    md,
    menu_placeholder,
    momentum,
    number_word,
    source_item,
    table,
)

FOLDER = "capabilities"  # under catalog/generated/
SOURCE_TABS = (  # the atlas's tabs, with the same icons (atlas/app.js)
    ("papers", f"{FIGURE['papers']} Most-cited papers"), ("repositories", f"{FIGURE['stars']} Most-starred repos"),
    ("practice", f"{FIGURE['practice']} Practitioner"), ("artefacts", f"{FIGURE['artefacts']} Models & datasets"),
    ("recent_papers", f"{FIGURE['newest']} Newest papers"), ("surveys", f"{FIGURE['surveys']} Surveys"),
    ("tutorials", f"{FIGURE['tutorials']} Tutorials"), ("patents", f"{FIGURE['patents']} Patents"),
)
METRICS = (("citations", "citations"), ("stars", "stars"), ("points", "points"), ("downloads", "downloads/mo"),
           ("likes", "likes"))


def capability_page(capability_id: str) -> str:
    """The path of a capability's page under ``catalog/generated/``."""
    return f"{FOLDER}/{capability_id}.md"


def detailed_source(source: dict[str, Any]) -> str:
    """A source from the atlas's featured list, with its kind, byline, year and best metric."""
    metric = next((f"{fmt_int(source[key])} {label}" for key, label in METRICS if source.get(key)), "")
    return source_item(source["title"], source["url"],
                       (kind_label(source["kind"], KIND_LABEL.get(source["kind"], source["kind"])), source.get("byline"),
                        source.get("year"), metric),
                       source.get("description"))


def render_landscape(atlas: dict[str, Any]) -> str:
    evidence = atlas["insights"]["capabilities"]
    names = {c["id"]: c["name"] for c in atlas["capabilities"]}
    layers = atlas["layers"]
    lines = [
        f"# {VIEW['Concepts & techniques']} The knowledge-graph landscape",
        "",
        f"{GENERATED_NOTE} It is the atlas's Concepts & techniques page (`make atlas`), written from "
        "[`catalog/taxonomy.yaml`](../taxonomy.yaml) and the research catalog.",
        "",
        f"Everything in the research fits into {number_word(len(layers))} layers, from how knowledge "
        "is shaped to how organisations govern it. Each row is one **capability**: a single interface this repository "
        "implements once, with every technique from the research as a variant behind it. *Sources* is the evidence, "
        "and *momentum* the capability's share of papers in 2025–27 against 2019–22 (↑ growing, ↓ shrinking).",
        "",
        f"## {HEADING['core_ideas']} Start here: the core ideas",
        "",
        *table(["Idea", "What it means"], [
            (f"[{md(c['term'])}]({capability_page(c['capability'])})" if c.get("capability") in names else md(c["term"]),
             md(c["definition"]))
            for c in atlas.get("concepts", [])
        ], "ll"),
        "",
        "More on the words and the techniques:",
        "",
        *menu_placeholder("concepts"),
        "",
        f"## {HEADING['layers']} {number_word(len(layers)).capitalize()} layers, {len(atlas['capabilities'])} capabilities",
    ]
    for number, layer in enumerate(layers, 1):
        members = [c for c in atlas["capabilities"] if c["layer"] == layer["id"]]
        lines += ["", f"### {with_icon(LAYER.get(layer['id'], ''), str(number) + '. ' + md(layer['name']))}", "", f"*{md(layer['question'])}* {md(layer['summary'])}", "",
                  *table(["Capability", "Sources", "Momentum", "Status"], [
                      (f"[{md(c['name'])}]({capability_page(c['id'])})", fmt_int(evidence[c["id"]]["total"]),
                       momentum(evidence[c["id"]]["trend"]), status_label(c["status"]["status"]))
                      for c in members
                  ], "lrrl")]
    return "\n".join(lines) + "\n"


def render_capability(atlas: dict[str, Any], capability: dict[str, Any]) -> str:
    """One capability's page; links to other capabilities stay in the same folder."""
    cid = capability["id"]
    e = atlas["insights"]["capabilities"][cid]
    names = {c["id"]: c["name"] for c in atlas["capabilities"]}
    layers = {layer["id"]: layer["name"] for layer in atlas["layers"]}
    domains = {d["id"]: d["name"] for d in atlas["facets"]["domains"]}
    groups = e["by_group"]
    done = set(capability["status"]["techniques_done"])
    dependents = [c["id"] for c in atlas["capabilities"] if cid in (c.get("depends_on") or [])]

    def caps(ids: list[str], empty: str) -> str:
        return ", ".join(f"[{md(names[i])}]({i}.md)" for i in ids if i in names) or empty

    variants = [
        f"{code(v['technique'])} → [{code(v['module'] + '.' + v['name'])}](../../../src/{v['module'].replace('.', '/')}.py) ({md(v['backend'])})"
        for v in capability["status"]["variants"]
    ]
    papers_per_year = atlas["insights"]["papers_per_year"]
    share = [(int(y), n, n / max(1, papers_per_year.get(y, 1))) for y, n in e["papers_by_year"].items()
             if 2012 <= int(y) <= 2026 and papers_per_year.get(y, 0) >= 30]
    lines = [
        f"# {with_icon(LAYER.get(capability['layer'], ''), md(capability['name']))}",
        "",
        f"{GENERATED_NOTE} It is this capability's atlas page (`make atlas`, then open it from Concepts & techniques).",
        "",
        f"**Status:** {status_label(capability['status']['status'])} · **Layer:** "
        f"[{with_icon(LAYER.get(capability['layer'], ''), md(layers[capability['layer']]))}](../landscape.md)",
        "",
        md(capability.get("summary", "")),
        "",
        *table([f"**{v}**" for v in (fmt_int(e["total"]), fmt_int(groups.get("research", 0)), fmt_int(groups.get("code", 0)),
                                     fmt_int(groups.get("practice", 0)), momentum(e["trend"]), fmt_x(e["practice_index"]))],
               [(f"{FIGURE['sources']} sources", f"{FIGURE['papers']} papers", f"{FIGURE['repositories']} repositories and demos",
                 f"{FIGURE['practice']} practitioner sources", f"{FIGURE['momentum']} momentum (2025–27 vs 2019–22)",
                 f"{FIGURE['practice_index']} practice ÷ research share")], "llllll"),
        "",
        f"## {HEADING['why']} Why it matters",
        "",
        md(capability.get("why", "")),
        "",
        f"## {HEADING['how']} How it works",
        "",
        md(capability.get("how", "")),
        "",
        f"## {HEADING['techniques']} Techniques in the research",
        "",
        "Each technique is one variant behind this capability's port, implemented once. *Sources* counts the sources "
        + "that mention it.",
        "",
        *table(["Technique", "Sources", "Implemented"], [
            (md(t["name"]), fmt_int(e["techniques"].get(t["id"], 0)), f"{STATUS['done']} done" if t["id"] in done else "")
            for t in capability["techniques"]
        ], "lrl"),
        "",
        f"## {HEADING['over_time']} Over time and where it is applied",
        "",
        *table(["Period", "Share of the KG papers"], [(md(p), fmt_pct(v)) for p, v in e["share_by_period"].items()], "lr"),
        "",
    ]
    if share:
        lines += [*folded("Share of each year's KG papers (years with at least 30 papers)", table(
            ["Year", "Papers", "Share"], [(y, fmt_int(n), fmt_pct(s)) for y, n, s in share], "lrr")), ""]
    lines += (table(["Domain", "Sources"], [(md(domains.get(d, d)), fmt_int(n)) for d, n in e["domains"].items()], "lr")
              if e["domains"] else ["No domain-specific sources."])
    lines += [
        "",
        f"## {HEADING['implements']} How this repo implements and tests it",
        "",
        *table(["", ""], [
            ("**Port**", code(capability.get("port", "")) if capability.get("port") else "—"),
            ("**Implementation**", md(capability.get("implement", "")) or "—"),
            ("**Test contract**", md(capability.get("test", "")) or "—"),
            ("**Pitfalls**", md(capability.get("pitfalls", "")) or "—"),
            ("**Builds on**", caps(capability.get("depends_on") or [], "nothing: a foundation capability")),
            ("**Used by**", caps(dependents, "no other capability depends on it yet")),
            ("**Often studied with**", caps(list(e["co_capabilities"]), "—")),
            ("**Registered variants**", "<br>".join(variants) or "none yet: status *planned*, see the [build order](../plan.md)"),
        ], "ll"),
        "",
        f"## {HEADING['key_sources']} Key sources",
        "",
    ]
    first = True
    for key, label in SOURCE_TABS:
        listed = [atlas["sources"][sid] for sid in e["top"].get(key, []) if sid in atlas["sources"]]
        if listed:
            lines += [*folded(f"{label} ({len(listed)})", [detailed_source(s) for s in listed], open_=first), ""]
            first = False
    lines += [f"[Sources](../sources.md) explains how to search all {fmt_int(e['total'])} of this capability's sources; "
              "the atlas's Sources page filters them for you."]
    return "\n".join(lines) + "\n"


def render_capability_pages(atlas: dict[str, Any]) -> dict[str, str]:
    """``landscape.md`` and every capability's page, keyed by path under ``catalog/generated/``."""
    pages = {"landscape.md": render_landscape(atlas)}
    for capability in atlas["capabilities"]:
        pages[capability_page(capability["id"])] = render_capability(atlas, capability)
    return pages
