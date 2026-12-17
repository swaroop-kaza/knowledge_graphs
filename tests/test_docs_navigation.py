"""The navigation make docs writes into every Markdown page: the atlas's header, a section's pages, a pager."""

from pathlib import Path

from scripts import docs_navigation as nav

MENUS = [
    {"section": "guide", "pages": [{"source": "docs/overview.md", "summary": "see [what](x.md) it does"},
                                   {"source": "docs/commands.md", "summary": "find a command"}]},
    {"section": "plan", "pages": [{"source": "docs/benchmarks.md", "summary": "see how it is measured"}]},
    {"section": "guide", "pages": [{"source": "examples/README.md", "summary": "the samples"}]},
]
SECTIONS = {Path("docs/overview.md"): "guide", Path("docs/commands.md"): "guide", Path("docs/benchmarks.md"): "plan",
            Path("examples/README.md"): "guide", Path("reports/benchmarks/b1/README.md"): "results",
            Path("reports/benchmarks/b1/2026_test/report.md"): "results"}
LABELS = {Path("docs/overview.md"): "Overview", Path("docs/commands.md"): "Commands", Path("docs/benchmarks.md"): "Benchmarks",
          Path("examples/README.md"): "Examples", Path("reports/benchmarks/b1/README.md"): "Benchmark runs",
          Path("docs/README.md"): "Guide", Path("catalog/generated/plan.md"): "Plan", Path("README.md"): "Home"}
TITLES = {**LABELS, Path("reports/benchmarks/b1/README.md"): "Benchmark runs: b1"}


def _decorate(text, source):
    return nav.decorate(text, Path(source), sections=SECTIONS, menus=MENUS, labels=LABELS, titles=TITLES)


def test_every_page_starts_with_the_atlas_header_and_its_section_in_bold():
    page = _decorate("# Commands\n\nText.\n", "docs/commands.md")
    first = page.split("\n\n")[1]
    assert first.startswith("[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · ")
    assert "**[📖 Guide](README.md)**" in first and first.count("**") == 2
    assert "**[🏠 Home](README.md)**" in _decorate("# Repo\n", "README.md")
    assert "**[🧩 Concepts & techniques](../landscape.md)**" in _decorate("# GraphRAG\n", "catalog/generated/capabilities/graphrag.md")
    assert "**[💡 Findings](../../../../catalog/generated/findings.md)**" in _decorate(
        "# Report\n", "reports/benchmarks/b1/2026_test/report.md")


def test_a_menu_page_links_to_its_neighbours_and_its_section_home():
    first, last = _decorate("# Overview\n", "docs/overview.md"), _decorate("# Commands\n", "docs/commands.md")
    assert "↑ [Guide](README.md) · [Commands](commands.md) →" in first and "←" not in first
    assert "← [Overview](overview.md) · ↑ [Guide](README.md)" in last and "→" not in last
    assert "↑ [Plan](../catalog/generated/plan.md)" in _decorate("# Benchmarks\n", "docs/benchmarks.md")


def test_a_page_outside_the_menus_links_one_level_up_by_its_full_title():
    report = _decorate("# Report\n", "reports/benchmarks/b1/2026_test/report.md")
    assert "↑ [Benchmark runs: b1](../README.md)" in report
    assert "↑ [🧩 Concepts & techniques](../landscape.md)" in _decorate("# GraphRAG\n", "catalog/generated/capabilities/graphrag.md")
    assert "<!-- pager -->" not in _decorate("# Findings\n", "catalog/generated/findings.md"), "a view's home has no pager"


def test_a_section_home_lists_its_pages_where_it_asks_for_them():
    page = _decorate("# Plan\n\n<!-- menu: plan -->\n<!-- /menu -->\n\n## Build order\n", "catalog/generated/plan.md")
    assert "| [Benchmarks](../../docs/benchmarks.md) | see how it is measured |" in page
    guide = _decorate("# Guide\n\n<!-- menu: guide -->\n<!-- /menu -->\n", "docs/README.md")
    assert "| [Overview](overview.md) | see what it does |" in guide, "links in a summary become text"
    assert "Examples" not in guide, "a section's home lists its first menu"


def test_decorating_twice_changes_nothing_and_strip_gives_back_the_page():
    text = "# Plan\n\nIntro.\n\n<!-- menu: plan -->\n<!-- /menu -->\n\n## Build order\n\nTable.\n"
    once = _decorate(text, "docs/benchmarks.md")
    assert _decorate(once, "docs/benchmarks.md") == once
    assert "<!--" not in nav.strip(once) and "Intro." in nav.strip(once) and nav.strip(once).endswith("Table.\n")


def test_copies_of_atlas_views_know_their_routes():
    assert nav.view_copy_route(Path("catalog/generated/findings.md")) == "#/"
    assert nav.view_copy_route(Path("catalog/generated/capabilities/kgqa.md")) == "#/c/kgqa"
    assert nav.view_copy_route(Path("docs/README.md")) is None, "the guide's home is a page of its own"
    assert nav.view_copy_route(Path("catalog/generated/intake_report.md")) is None
