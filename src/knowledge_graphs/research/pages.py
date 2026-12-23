"""Markdown copies of the atlas's research views, so GitHub shows what the atlas shows.

``make research`` writes them next to the intake report, from the same data as
``atlas/data/atlas.json`` and ``atlas/data/sources.json``:

    catalog/generated/findings.md          Findings: the catalog at a glance, then every
                                           conclusion with its live figures, chart and sources
    catalog/generated/landscape.md         Concepts & techniques: the core ideas and every
                                           capability by layer (``capability_pages.py``)
    catalog/generated/capabilities/*.md    one page per capability, as the atlas's capability pages
    catalog/generated/sources.md           Sources: the sources the atlas lists first, and how to
                                           search them all
    catalog/generated/plan.md              Plan: the plan pages and the build order
    catalog/generated/charts/*.svg         the Findings charts, drawn by ``charts.py``

``make docs`` then adds the navigation every Markdown page carries (``scripts/docs_navigation.py``).
No page holds intake figures (those are in ``intake_report.md``), so rebuilding on unchanged
research gives byte-identical pages. To change what they say, edit ``catalog/conclusions.yaml``
or the taxonomy, never the pages.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .capability_pages import capability_page, detailed_source, render_capability_pages
from .charts import SERIES, bar_chart, diverging_bars, fmt_int, fmt_pct, fmt_x, line_chart
from .icons import FIGURE, HEADING, LAYER, STATUS, VIEW, kind_label, status_label, with_icon
from .markdown import (
    GENERATED_NOTE,
    KIND_LABEL,
    MEASURED,
    PROGRESS,
    folded,
    folded_table,
    md,
    menu_placeholder,
    momentum,
    number_word,
    source_item,
    table,
)

REPO = "../.."  # from catalog/generated/ back to the repository root
SOURCES_LISTED = 50  # as many as the atlas's Sources page shows before "Show more"
# The paradigms the Findings page follows over time, in the atlas's colour order.
PARADIGMS = (("llm", "LLMs"), ("embedding", "Embeddings"), ("symbolic", "Symbolic"), ("agentic", "Agentic"))


def _capability(c: dict[str, Any]) -> str:
    return f"[{md(c['name'])}]({capability_page(c['id'])})"


def _resolve(insights: dict[str, Any], path: list[object]) -> Any:
    value: Any = insights
    for key in path:
        value = value.get(str(key)) if isinstance(value, dict) else None
    return value


def _evidence(value: Any, fmt: str) -> str:
    return fmt_pct(value) if fmt == "pct" else fmt_x(value) if fmt == "x" else fmt_int(value)


# ───────────────────────── Findings ─────────────────────────
def _papers_per_year(insights: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
    years = sorted((int(year), n) for year, n in insights["papers_per_year"].items() if 2000 <= int(year) <= 2026)
    if not years:
        return [], {}
    svg = bar_chart(
        years, title="Knowledge-graph papers per year",
        subtitle="Dated papers in appendices A1 and A2, 2000–2026 (2027 is partial). Every count is in the table below.",
        description=f"Bar chart of knowledge-graph papers per year: {fmt_int(years[0][1])} in {years[0][0]}, "
                    f"{fmt_int(years[-1][1])} in {years[-1][0]}.",
    )
    lines = ["![Bar chart: knowledge-graph papers per year, 2000 to 2026](charts/papers_per_year.svg)", "",
             *folded_table(["Year", "Papers"], [(year, fmt_int(n)) for year, n in years], "lr")]
    return lines, {"charts/papers_per_year.svg": svg}


def _paradigm_chart(atlas: dict[str, Any]) -> tuple[list[str], str]:
    by_year = atlas["insights"]["paradigms_by_year"]
    series = [
        (name, SERIES[i], sorted((int(y), share) for y, share in by_year.get(pid, {}).items() if 2014 <= int(y) <= 2026))
        for i, (pid, name) in enumerate(PARADIGMS)
    ]
    years = [x for x, _ in series[0][2]]
    svg = line_chart(
        series, title="Share of each year's KG papers using each paradigm",
        subtitle="Papers can use several paradigms; years with at least 30 papers.",
        description="Line chart of the share of knowledge-graph papers using LLMs, embeddings, symbolic methods and "
                    "agents each year since 2014; each line is named at its end with its latest share.",
    )
    rows = [(year, *(fmt_pct(dict(points).get(year, 0)) for _, _, points in series)) for year in years]
    return ["![Line chart: share of each year's papers using LLMs, embeddings, symbolic methods and agents]"
            + "(charts/llm-shift.svg)", "",
            *folded_table(["Year", *(name for _, name in PARADIGMS)], rows, "l" + "r" * len(PARADIGMS))], svg


def _momentum_chart(atlas: dict[str, Any]) -> tuple[list[str], str]:
    evidence = atlas["insights"]["capabilities"]
    caps = [c for c in atlas["capabilities"] if evidence[c["id"]]["by_group"].get("research", 0) >= 40]
    caps.sort(key=lambda c: -evidence[c["id"]]["trend"])
    svg = diverging_bars(
        [(c["name"], evidence[c["id"]]["trend"]) for c in caps],
        title="Momentum: share of papers in 2025–27 vs 2019–22",
        subtitle="Log scale around ×1 (unchanged share). Capabilities with at least 40 papers.",
        description="Diverging bar chart of each capability's momentum: bars to the right grew their share of papers "
                    "from 2019–22 to 2025–27, bars to the left shrank it.",
        positive="growing share", negative="shrinking share",
    )
    rows = [(_capability(c), fmt_pct(evidence[c["id"]]["share_by_period"].get("2019–2022")),
             fmt_pct(evidence[c["id"]]["share_by_period"].get("2025–2027")), fmt_x(evidence[c["id"]]["trend"]))
            for c in caps]
    return ["![Diverging bar chart: momentum of each capability, growing or shrinking share of papers]"
            + "(charts/graphrag-breakout.svg)", "",
            *folded_table(["Capability", "2019–22", "2025–27", "Momentum"], rows, "lrrr")], svg


def _practice_chart(atlas: dict[str, Any]) -> tuple[list[str], str]:
    evidence = atlas["insights"]["capabilities"]
    caps = [c for c in atlas["capabilities"] if evidence[c["id"]]["total"] >= 100]
    caps.sort(key=lambda c: -evidence[c["id"]]["practice_index"])
    svg = diverging_bars(
        [(c["name"], evidence[c["id"]]["practice_index"]) for c in caps],
        title="Where practice and research diverge",
        subtitle="Share of repositories + practitioner posts divided by share of papers (log scale). "
                 "Capabilities with at least 100 sources.",
        description="Diverging bar chart of each capability's practice index: bars to the right are discussed more in "
                    "repositories and posts than in papers, bars to the left more in papers.",
        positive="practice-heavy", negative="research-heavy", positive_color=SERIES[1], negative_color=SERIES[0],
    )

    def groups(cid: str) -> dict[str, int]:
        return evidence[cid]["by_group"]

    rows = [(_capability(c), fmt_int(groups(c["id"]).get("research", 0)),
             fmt_int(groups(c["id"]).get("code", 0) + groups(c["id"]).get("practice", 0)),
             fmt_x(evidence[c["id"]]["practice_index"])) for c in caps]
    return ["![Diverging bar chart: practice-heavy and research-heavy capabilities](charts/practice-gap.svg)", "",
            *folded_table(["Capability", "Papers", "Repos + practice", "Index"], rows, "lrrr")], svg


# The conclusions the atlas draws a chart for, by conclusion id.
CHARTS: dict[str, Callable[[dict[str, Any]], tuple[list[str], str]]] = {
    "llm-shift": _paradigm_chart,
    "graphrag-breakout": _momentum_chart,
    "practice-gap": _practice_chart,
}


def render_findings(atlas: dict[str, Any]) -> dict[str, str]:
    """``findings.md`` and its charts, keyed by path under ``catalog/generated/``."""
    insights, totals = atlas["insights"], atlas["insights"]["totals"]
    by_kind, by_group = totals["by_kind"], totals["by_group"]
    years = sorted(int(y) for y in insights["papers_per_year"])
    span = f" ({years[0]}–{years[-1]})" if years else ""
    appendices = len(atlas["meta"]["appendices"])
    techniques = sum(len(c["techniques"]) for c in atlas["capabilities"])
    mapped = (totals["classified_text"] + totals["classified_topic"]) / max(1, totals["sources"])
    stats = [
        (by_kind.get("paper", 0), f"{FIGURE['papers']} papers{span}"),
        (by_kind.get("repository", 0), f"{FIGURE['repositories']} GitHub repositories"),
        (by_group.get("practice", 0), f"{FIGURE['practice']} posts, articles, threads and videos"),
        (by_group.get("artefact", 0), f"{FIGURE['artefacts']} models and datasets"),
        (by_kind.get("patent", 0), f"{FIGURE['patents']} patents"),
    ]
    lines = [
        f"# {VIEW['Findings']} What {fmt_int(totals['sources'])} sources say about knowledge graphs",
        "",
        f"{GENERATED_NOTE} It is the atlas's Findings page (`make atlas`), written from "
        f"[`catalog/conclusions.yaml`](../conclusions.yaml) and the research catalog.",
        "",
        f"Every paper, repository, post, model, dataset and patent in the {number_word(appendices)} "
        f"research appendices: parsed, de-duplicated and classified onto one taxonomy of "
        f"{len(atlas['capabilities'])} capabilities and {techniques} techniques. The findings below are computed from "
        "that catalog and refresh whenever new research is added.",
        "",
        *table([f"**{fmt_int(n)}**" for n, _ in stats] + [f"**{fmt_pct(mapped, 0)}**"],
               [[label for _, label in stats] + [f"{FIGURE['mapped']} mapped to a capability"]], "llllll"),
        "",
    ]
    papers, files = _papers_per_year(insights)
    lines += [*papers, "", f"## {HEADING['findings']} Findings", "",
              "Each finding states a claim, the live figures behind it, and the design decision it drives in this "
              + "repository.", ""]
    for number, item in enumerate(atlas["conclusions"].get("conclusions", []), 1):
        lines += [f"### {HEADING['finding']} Finding {number}: {md(item['title'])}", "", md(item["claim"]), ""]
        lines += [*table(["Evidence", "Value"], [
            (md(ev["label"]), _evidence(_resolve(insights, ev["path"]), ev["format"])) for ev in item.get("evidence", [])
        ], "lr"), ""]
        if item["id"] in CHARTS:
            chart, svg = CHARTS[item["id"]](atlas)
            files[f"charts/{item['id']}.svg"] = svg
            lines += [*chart, ""]
        lines += [f"**{HEADING['decision']} What this repo does about it:** {md(item['implication'])}", ""]
        sources = [atlas["sources"][sid] for sid in item.get("sources", []) if sid in atlas["sources"]]
        if sources:
            lines += [*folded(f"{FIGURE['sources']} Flagship sources ({len(sources)})", [detailed_source(s) for s in sources]),
                      ""]
    lines += [
        f"## {HEADING['measured']} Measured on this machine",
        "",
        "The findings above come from the research. Measured results come from benchmarks run here by `make bench`, "
        + "each decided by a rule written before it ran; one is never presented as the other.",
        "",
        f"- **Every run:** [`reports/benchmarks/`]({REPO}/reports/benchmarks/README.md), one folder per run.",
        f"- **How they are measured:** [the benchmark plan]({REPO}/docs/benchmarks.md).",
        "",
        MEASURED,
        "",
    ]
    return {"findings.md": "\n".join(lines), **files}


# ───────────────────────── Sources ─────────────────────────
def _row_metric(kind: str, value: int) -> str:
    if not value:
        return ""
    unit = {"paper": " citations", "repository": " stars", "discussion": " points", "dataset": " downloads/mo",
            "model": " downloads/mo"}.get(kind, "")
    return fmt_int(value) + unit


def render_sources(atlas: dict[str, Any], sources_table: dict[str, Any]) -> str:
    """The sources the atlas's Sources page lists before any filter: spam and generic titles hidden, best first."""
    c = {name: i for i, name in enumerate(sources_table["columns"])}
    codes = sources_table["codes"]
    names = {cap["id"]: cap["name"] for cap in atlas["capabilities"]}
    rows = [r for r in sources_table["rows"] if not r[c["flags"]]]
    rows.sort(key=lambda r: (-r[c["metric"]], -r[c["year"]]))
    total = len(sources_table["rows"])

    def item(r: list[Any]) -> str:
        kind = codes["kinds"][r[c["kind"]]]
        meta = (kind_label(kind, KIND_LABEL.get(kind, kind)), codes["channels"][r[c["channel"]]], r[c["byline"]], r[c["year"]] or "",
                _row_metric(kind, r[c["metric"]]), "classified via search topic" if r[c["evidence"]] == 1 else "")
        tags = ", ".join(f"[{md(names[codes['capabilities'][i]])}]({capability_page(codes['capabilities'][i])})"
                         for i in r[c["capabilities"]])
        return source_item(r[c["title"]], r[c["url"]], meta, r[c["description"]], tags)

    by_kind = sorted(atlas["insights"]["totals"]["by_kind"].items(), key=lambda kv: -kv[1])
    lines = [
        f"# {VIEW['Sources']} Every source, classified",
        "",
        f"{GENERATED_NOTE} It is the atlas's Sources page (`make atlas`), from the catalog of every source, "
        "[`sources.jsonl.gz`](sources.jsonl.gz).",
        "",
        f"The atlas searches all {fmt_int(total)} sources by text, capability, type, domain and year. This page lists "
        f"the {min(SOURCES_LISTED, len(rows))} it shows before any filter: the most-cited, most-starred and "
        "most-discussed, with spam and generic titles hidden. Each title links to the original.",
        "",
        f"## {HEADING['search']} Search all {fmt_int(total)}",
        "",
        "- **In the atlas:** `make atlas`, then *Sources*; a capability's page opens its own sources.",
        "- **In a terminal:** the catalog is one JSON object per line, with its capabilities and techniques:",
        "",
        "```bash",
        'gunzip -c catalog/generated/sources.jsonl.gz | grep -i "rotate" | head',
        "```",
        "",
        f"## {HEADING['by_type']} By type",
        "",
        *table(["Type", "Sources"], [(kind_label(k, KIND_LABEL.get(k, k)), fmt_int(n)) for k, n in by_kind], "lr"),
        "",
        f"## {HEADING['first']} The first {min(SOURCES_LISTED, len(rows))}",
        "",
        *(item(r) for r in rows[:SOURCES_LISTED]),
        "",
    ]
    return "\n".join(lines)


# ───────────────────────── Plan ─────────────────────────
def render_plan(atlas: dict[str, Any]) -> str:
    """The atlas's Plan page: the plan pages (filled in by ``make docs``), then the build order."""
    caps = {c["id"]: c for c in atlas["capabilities"]}
    layers = {layer["id"]: layer["name"] for layer in atlas["layers"]}
    backlog = atlas["backlog"]
    ready = sum(1 for row in backlog if row["ready"])
    rows = [
        (
            row["build_order"],
            _capability(caps[row["capability"]]) + (f" **{STATUS['ready']} ready**" if row["ready"] else ""),
            with_icon(LAYER.get(row["layer"], ""), md(layers[row["layer"]])),
            status_label(row["status"]),
            ", ".join(md(caps[d]["name"]) for d in row["depends_on"]) or "—",
            fmt_int(row["evidence"]),
            momentum(row["trend"]),
            row["priority_score"],
        )
        for row in backlog
    ]
    lines = [
        f"# {VIEW['Plan']} How every source becomes implementation, once",
        "",
        f"{GENERATED_NOTE} It is the atlas's Plan page (`make atlas`); the build order is computed from the taxonomy, "
        "the research catalog and the techniques implemented so far.",
        "",
        f"The research describes thousands of methods, but most are variations of the same {len(caps)} jobs. These "
        "pages say how a method becomes code exactly once, how new research turns into work, and what is built and "
        "measured next.",
        "",
        *menu_placeholder("plan"),
        "",
        f"## {HEADING['progress']} Progress",
        "",
        PROGRESS,
        "",
        f"## {HEADING['build_order']} Build order",
        "",
        "- **Dependencies first:** a capability is **ready** once everything it builds on is implemented.",
        "- **Then priority:** √evidence × momentum, where momentum is the capability's share of papers in 2025–27 "
        + "against 2019–22.",
        f"- **Ready now:** {ready} capabilities; `make next` prints the same list, with the techniques each still lacks.",
        "",
        *table(["#", "Capability", "Layer", "Status", "Builds on", "Evidence", "Momentum", "Priority"], rows, "rllllrrr"),
        "",
        f"## {HEADING['intake']} Latest intake",
        "",
        "[The intake report](intake_report.md) lists what the latest `make research` found: new sources per "
        "capability, new techniques mentioned, and frequent terms in sources that fit no capability. "
        f"[Adding new research]({REPO}/docs/research-intake.md) says what to do with them.",
        "",
    ]
    return "\n".join(lines)


def render_pages(atlas: dict[str, Any], sources_table: dict[str, Any]) -> dict[str, str]:
    """Every generated page and chart, keyed by path under ``catalog/generated/``.

    *atlas* is the data the atlas reads, after a round trip through JSON, so the pages see
    exactly what the browser sees (string keys included); *sources_table* is the atlas's
    ``sources.json``.
    """
    return {
        **render_findings(atlas),
        **render_capability_pages(atlas),
        "sources.md": render_sources(atlas, sources_table),
        "plan.md": render_plan(atlas),
    }
