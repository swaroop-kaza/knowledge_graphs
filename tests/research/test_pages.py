"""The Markdown copies of the atlas's views (Findings, Concepts & techniques, Sources, Plan) and their charts."""

import json
import xml.etree.ElementTree as ET

import pytest

from knowledge_graphs.research.capability_pages import render_capability, render_landscape
from knowledge_graphs.research.catalog import write_pages
from knowledge_graphs.research.charts import (
    bar_chart,
    diverging_bars,
    fmt_int,
    fmt_pct,
    fmt_x,
    line_chart,
    nice_ticks,
)
from knowledge_graphs.research.icons import HEADING, LAYER, STATUS, VIEW
from knowledge_graphs.research.markdown import code, md
from knowledge_graphs.research.pages import (
    SOURCES_LISTED,
    render_findings,
    render_pages,
    render_plan,
    render_sources,
)

from ..conftest import ROOT

DATA = ROOT / "atlas" / "data"


def _atlas_data(name):
    if not (DATA / name).exists():
        pytest.skip("atlas data not built — run `make research`")
    return json.loads((DATA / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def atlas():
    return _atlas_data("atlas.json")


@pytest.fixture(scope="module")
def sources_table():
    return _atlas_data("sources.json")


def test_numbers_are_formatted_as_the_atlas_formats_them():
    assert fmt_int(29609) == "29,609" and fmt_int(None) == "—"
    assert (fmt_pct(0.1234), fmt_pct(0.005), fmt_pct(0.7284, 0)) == ("12.3%", "0.50%", "73%")
    assert (fmt_x(203.4), fmt_x(14.5), fmt_x(1.53), fmt_x(0.768)) == ("×203", "×15", "×1.5", "×0.77")
    assert nice_ticks(6500) == (8000, [0.0, 2000.0, 4000.0, 6000.0, 8000.0])
    top, ticks = nice_ticks(0.226)
    assert top == pytest.approx(0.3) and ticks == [0.0, 0.1, 0.2, 0.3]


def test_text_from_the_catalog_cannot_break_the_markdown():
    assert md("a | b [c] *d* <e> `f`\n  g") == r"a \| b \[c\] \*d\* \<e\> \`f\` g"


def test_every_chart_is_well_formed_svg_with_its_text_escaped():
    charts = [
        bar_chart([(2000, 3), (2001, 0), (2002, 40)], title="A & B", subtitle="<s>", description="d"),
        line_chart([("LLMs", "#257de0", [(2014, 0.0), (2026, 0.18)]), ("Agents", "#f2a600", [(2014, 0.0), (2026, 0.17)])],
                   title="t", subtitle="s", description="d"),
        diverging_bars([("Graph & RAG", 203.0), ("Rules <old>", 0.4)], title="t", subtitle="s", description="d",
                       positive="up", negative="down"),
    ]
    for svg in charts:
        root = ET.fromstring(svg)
        assert root.get("role") == "img" and root.find("{http://www.w3.org/2000/svg}title") is not None
    assert "A &amp; B" in charts[0] and "&lt;s&gt;" in charts[0] and "Rules &lt;old&gt;" in charts[2]


def test_close_line_ends_are_named_apart_and_tied_to_their_lines():
    svg = line_chart([("LLMs", "#257de0", [(2014, 0.0), (2026, 0.18)]), ("Agents", "#f2a600", [(2014, 0.0), (2026, 0.178)])],
                     title="t", subtitle="s", description="d")
    ys = sorted(float(t.get("y")) for t in ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}text")
                if (t.text or "").startswith(("LLMs ", "Agents ")))
    assert ys[1] - ys[0] >= 13
    assert 'stroke="#8a8a8a" stroke-width="1"' in svg, "a moved label gets a leader line"


def test_findings_page_holds_every_conclusion_with_its_figures_chart_and_sources(atlas):
    files = render_findings(atlas)
    page = files["findings.md"]
    conclusions = atlas["conclusions"]["conclusions"]
    for number, item in enumerate(conclusions, 1):
        assert f"### {HEADING['finding']} Finding {number}: {md(item['title'])}" in page
        assert f"**{HEADING['decision']} What this repo does about it:** {md(item['implication'])}" in page
        for ev in item["evidence"]:
            assert f"| {md(ev['label'])} |" in page
    shown = {c["id"] for c in conclusions} & {"llm-shift", "graphrag-breakout", "practice-gap"}
    assert set(files) == {"findings.md", "charts/papers_per_year.svg", *(f"charts/{cid}.svg" for cid in shown)}
    for name in files:
        if name.endswith(".svg"):
            assert f"]({name})" in page
    assert page.count("Show as table</summary>") == 1 + len(shown)
    assert f"## {HEADING['measured']} Measured on this machine" in page and "](../../reports/benchmarks/README.md)" in page
    assert f"# {VIEW['Findings']} What {fmt_int(atlas['insights']['totals']['sources'])} sources say about knowledge graphs" in page


def test_plan_lists_every_capability_in_build_order_and_leaves_room_for_the_plan_pages(atlas):
    page = render_plan(atlas)
    rows = [line for line in page.splitlines() if line.startswith("| ") and line[2].isdigit()]
    assert [int(row.split("|")[1]) for row in rows] == [r["build_order"] for r in atlas["backlog"]]
    ready = sum(r["ready"] for r in atlas["backlog"])
    assert sum(f"**{STATUS['ready']} ready**" in row for row in rows) == ready
    assert f"**Ready now:** {ready} capabilities" in page
    first = atlas["backlog"][0]["capability"]
    assert f"](capabilities/{first}.md)" in rows[0], "a capability links to its own page"
    assert "<!-- menu: plan -->\n<!-- /menu -->" in page, "make docs lists the plan pages there"
    assert "](intake_report.md)" in page


def test_landscape_lists_every_capability_under_its_layer_with_the_core_ideas(atlas):
    page = render_landscape(atlas)
    for number, layer in enumerate(atlas["layers"], 1):
        assert f"### {LAYER[layer['id']]} {number}. {md(layer['name'])}" in page
    for capability in atlas["capabilities"]:
        assert f"[{md(capability['name'])}](capabilities/{capability['id']}.md)" in page
    for concept in atlas["concepts"]:
        assert md(concept["term"]) in page
    assert "<!-- menu: concepts -->" in page


def test_a_capability_page_shows_what_its_atlas_page_shows(atlas):
    capability = next(c for c in atlas["capabilities"] if c["status"]["variants"] and c.get("depends_on"))
    page = render_capability(atlas, capability)
    for heading in ("## 🎯 Why it matters", "## ⚙️ How it works", "## 🔬 Techniques in the research",
                    "## 🛠️ How this repo implements and tests it", "## 📚 Key sources"):
        assert heading in page
    for technique in capability["techniques"]:
        assert f"| {md(technique['name'])} |" in page
    for variant in capability["status"]["variants"]:
        module = variant["module"].replace(".", "/")
        assert f"](../../../src/{module}.py)" in page
    assert f"]({capability['depends_on'][0]}.md)" in page, "builds-on links stay in the capabilities folder"
    assert "<details open><summary>" in page, "the first tab of sources is open, as in the atlas"


def test_sources_page_lists_what_the_atlas_shows_before_any_filter(atlas, sources_table):
    page = render_sources(atlas, sources_table)
    items = [line for line in page.splitlines() if line.startswith("- [")]
    assert len(items) == SOURCES_LISTED
    c = {name: i for i, name in enumerate(sources_table["columns"])}
    best = max((r for r in sources_table["rows"] if not r[c["flags"]]), key=lambda r: r[c["metric"]])
    assert items[0].startswith(f"- [{md(best[c['title']])}]")
    assert f"Search all {fmt_int(len(sources_table['rows']))}" in page and "gunzip -c" in page


def test_pages_say_nothing_about_the_intake_so_rebuilds_do_not_change_them(atlas, sources_table):
    pages = render_pages(atlas, sources_table)
    changed = dict(atlas, intake={"baseline": False, "new": 99, "removed": 1, "reclassified": 3})
    assert render_pages(changed, sources_table) == pages


def test_writing_the_pages_drops_pages_and_charts_no_view_has_any_more(tmp_path, atlas, sources_table):
    stale = [tmp_path / "charts" / "removed-finding.svg", tmp_path / "capabilities" / "removed.md",
             tmp_path / "build_order.md"]
    for path in stale:
        path.parent.mkdir(exist_ok=True)
        path.write_text("old")
    (tmp_path / "intake_report.md").write_text("kept")
    write_pages(tmp_path, atlas, sources_table)
    assert not any(path.exists() for path in stale)
    assert (tmp_path / "intake_report.md").read_text() == "kept"
    for name in ("findings.md", "landscape.md", "sources.md", "plan.md", "charts/papers_per_year.svg"):
        assert (tmp_path / name).exists()
    assert len(list((tmp_path / "capabilities").glob("*.md"))) == len(atlas["capabilities"])


def test_code_in_a_table_cell_keeps_its_text_and_its_cell():
    assert code("index(corpus) -> graph | None") == r"`index(corpus) -> graph \| None`"
    assert code("a `b` c") == "``a `b` c``"


def test_a_chart_fills_the_page_width_and_its_ratio_scale_starts_where_the_data_does():
    svg = diverging_bars([("Grows", 100.0), ("Shrinks", 0.5)], title="t", subtitle="s", description="d",
                         positive="up", negative="down")
    root = ET.fromstring(svg)
    assert root.get("width") == "100%" and root.get("height") is None, "a fixed width leaves the page's sides empty"
    width = float(root.get("viewBox").split()[2])
    one = next(float(line.get("x1")) for line in root.iter("{http://www.w3.org/2000/svg}line")
               if line.get("stroke-dasharray"))
    assert one < 0.35 * width, "with little below ×1, the ×1 line moves left and the growing bars get the room"
