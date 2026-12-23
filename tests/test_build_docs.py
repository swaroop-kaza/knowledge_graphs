"""The documentation compiler: page ids, menus, atlas routes, link rewriting and the generated technique list."""

import json
import re
import tomllib
from pathlib import Path

import markdown_it
import pygments
from scripts import build_docs

SECTIONS = {
    Path("docs/overview.md"): "guide",
    Path("docs/glossary.md"): "concepts",
    Path("docs/benchmarks.md"): "plan",
    Path("examples/README.md"): "guide",
    Path("reports/benchmarks/README.md"): "results",
}


def _rewrite(raw: str, source: str) -> str:
    return build_docs.rewrite_target(raw, source=Path(source), sections=SECTIONS)


def test_a_page_id_drops_the_docs_folder_and_the_readme_name():
    assert build_docs.page_id(Path("docs/overview.md")) == "overview"
    assert build_docs.page_id(Path("examples/README.md")) == "examples"
    assert build_docs.page_id(Path("data/external/README.md")) == "data/external"
    assert build_docs.page_id(Path("catalog/generated/intake_report.md")) == "catalog/generated/intake_report"
    run = Path("reports/benchmarks/c2_entities/2026-12-17_test/report.md")
    assert build_docs.page_id(run) == "reports/benchmarks/c2_entities/2026-12-17_test/report"


def test_the_menus_follow_the_sections_and_tables_of_the_docs_index():
    menus = build_docs.read_menus(
        "# Documentation\n\nIntro.\n\n## Guide\n\nHow to use it.\n\n| Page | Use it to |\n|---|---|\n"
        "| [overview.md](overview.md) | see the parts |\n\n## Plan\n\n| Page | Use it to |\n|---|---|\n"
        "| [benchmarks.md](benchmarks.md) | measure |\n\n## Folders with their own page\n\n"
        "| Page | Covers |\n|---|---|\n| [examples/README.md](../examples/README.md) | the samples |\n"
    )
    assert [(menu["section"], menu["title"]) for menu in menus] == [
        ("guide", "Guide"), ("plan", "Plan"), ("guide", "Folders with their own page"),
    ]
    assert menus[0]["intro"] == "How to use it."
    assert menus[0]["pages"] == [{"source": "docs/overview.md", "summary": "see the parts"}]
    assert menus[2]["pages"][0]["source"] == "examples/README.md"


def test_a_section_the_atlas_has_no_menu_for_is_refused():
    try:
        build_docs.read_menus("## Elsewhere\n\n| Page | Use |\n|---|---|\n| [a.md](a.md) | x |\n")
    except ValueError as error:
        assert "Elsewhere" in str(error)
    else:
        raise AssertionError("an unknown section was accepted")


def test_links_between_pages_become_atlas_routes_with_their_heading():
    assert _rewrite("glossary.md", "docs/overview.md") == "#/concepts/glossary"
    assert _rewrite("benchmarks.md#the-harness", "docs/overview.md") == "#/plan/benchmarks?at=the-harness"
    assert _rewrite("#the-three-parts", "docs/overview.md") == "#/guide/overview?at=the-three-parts"
    assert _rewrite("../reports/benchmarks/", "docs/overview.md") == "#/results/reports/benchmarks"
    assert _rewrite("../reports/benchmarks/README.md", "docs/overview.md") == "#/results/reports/benchmarks"
    assert _rewrite("README.md", "docs/overview.md") == "#/guide"


def test_links_into_the_atlas_become_its_routes_and_other_files_stay_files():
    assert _rewrite("../atlas/index.html#/techniques", "docs/glossary.md") == "#/techniques"
    assert _rewrite("../atlas/", "docs/glossary.md") == "#/"
    assert _rewrite("../src/knowledge_graphs/capabilities/entity_extraction/", "docs/techniques.md") == "#/c/entity_extraction"
    assert _rewrite("../src/knowledge_graphs/capabilities/", "docs/repo-map.md") == "../src/knowledge_graphs/capabilities/"
    assert _rewrite("../src/knowledge_graphs/benchmarks/", "docs/benchmarks.md") == "../src/knowledge_graphs/benchmarks/"
    assert _rewrite("images/big-picture.svg", "docs/overview.md") == "../docs/images/big-picture.svg"
    assert _rewrite("https://example.org/a.md", "docs/overview.md") == "https://example.org/a.md"


def test_a_markdown_copy_of_an_atlas_view_links_to_the_view_and_is_not_a_page_of_its_own():
    assert _rewrite("../catalog/generated/findings.md", "docs/README.md") == "#/"
    assert _rewrite("../catalog/generated/landscape.md", "docs/overview.md") == "#/landscape"
    assert _rewrite("../catalog/generated/sources.md", "docs/overview.md") == "#/sources"
    assert _rewrite("../catalog/generated/plan.md", "docs/overview.md") == "#/plan"
    assert _rewrite("../catalog/generated/capabilities/graphrag.md", "docs/overview.md") == "#/c/graphrag"
    pages = json.loads(build_docs.build()[build_docs.OUTPUT])["pages"]
    assert not [identifier for identifier in pages if identifier.startswith("catalog/generated/") and
                identifier != "catalog/generated/intake_report"]


def test_a_page_keeps_github_heading_ids_and_lists_its_sections():
    page = build_docs.render_page(
        Path("docs/overview.md"),
        "# How it fits: together\n\n- [A](#a)\n- [B](#b)\n\n## A\n\nSee [the glossary](glossary.md).\n\n## B\n\n## B\n",
        SECTIONS,
    )
    assert page["title"] == "How it fits: together" and page["label"] == "How it fits"
    assert page["toc"] == [["a", "A"], ["b", "B"], ["b-1", "B"]]
    assert '<ul class="page-contents">' in page["html"]
    assert 'href="#/concepts/glossary"' in page["html"]
    assert '<h2 id="b-1">' in page["html"]


def test_a_name_in_a_table_is_never_split_and_a_path_breaks_only_after_a_slash():
    assert build_docs._inline_code("implementation-pattern.md") == '<code class="nobreak">implementation-pattern.md</code>'
    assert build_docs._inline_code("hf:org/model-v1") == (
        '<code><span class="nobreak">hf:org/</span><wbr><span class="nobreak">model-v1</span></code>'
    )
    assert build_docs._inline_code("make bench") == "<code>make bench</code>"


def test_a_row_with_only_its_first_cell_filled_spans_the_table():
    page = build_docs.render_page(
        Path("docs/overview.md"), "# T\n\n| A | B |\n|---|---|\n| **Group** | |\n| x | y |\n", SECTIONS
    )
    assert '<tr class="group">' in page["html"] and '<td colspan="2">' in page["html"]
    assert page["html"].count("<td") == 3


def test_a_menu_summary_becomes_tile_text_without_links():
    assert build_docs._summary_html("see what `make research` reports, in [the report](a.md)") == (
        "See what <code>make research</code> reports, in the report."
    )


def test_the_technique_list_is_a_markdown_page_generated_from_the_registry():
    from knowledge_graphs.core.registry import discover

    text = build_docs.techniques_markdown({})
    names = {variant.name for variant in discover().variants()}
    assert names and all(f"[`{name}`](" in text for name in names)
    rows = [line for line in text.splitlines() if line.startswith("| ") and "`](../src/" in line]
    assert len(rows) == len(names)


def test_the_compiled_documentation_is_complete_and_every_route_resolves():
    outputs = build_docs.build()
    assert {build_docs.TECHNIQUES, build_docs.OUTPUT, Path("README.md"), build_docs.INDEX} <= set(outputs)
    assert all(path.suffix == ".md" for path in set(outputs) - {build_docs.OUTPUT})
    data = json.loads(outputs[build_docs.OUTPUT])
    assert not any("<!-- nav -->" in page["html"] or "<!-- pager -->" in page["html"] for page in data["pages"].values()), \
        "the atlas shows its own navigation, not the Markdown's"
    pages = data["pages"]
    listed = [page["id"] for menu in data["menus"] for page in menu["pages"]]
    assert len(listed) == len(set(listed)), "a page is listed in two menus"
    assert set(listed) <= set(pages)
    assert "techniques" in listed and "glossary" in listed
    views = {"#/", "#/landscape", "#/sources", "#/plan", "#/guide"}
    for identifier, page in pages.items():
        for target in re.findall(r'href="(#/[^"]*)"', page["html"]):
            path = target.split("?")[0]
            if path in views or path.startswith("#/c/"):
                continue
            section, _, linked = path[2:].partition("/")
            assert linked in pages and pages[linked]["section"] == section, f"{identifier} links to {target}"
    for result in data["measured"]:
        assert result["groups"] and all(group["decision"]["outcome"] and group["techniques"] for group in result["groups"])
        assert result["report"].split("/", 2)[-1] in pages


def test_the_atlas_tints_the_cells_that_say_better_or_worse():
    from knowledge_graphs.benchmarks.report import BETTER, OPEN, SAME, WORSE

    assert list(build_docs.VERDICTS) == [BETTER, WORSE, SAME, OPEN]
    page = Path("reports/benchmarks/x1/run/report.md")
    text = "# X\n\n| Technique | vs 1 |\n|---|---|\n| a | 🟢 +6.1 |\n| b | 🔴 −6.1 |\n| c | – |\n"
    html = build_docs.render_page(page, text, {page: "results"})["html"]
    assert '<td class="verdict better">🟢 +6.1</td>' in html and '<td class="verdict worse">' in html and "<td>–</td>" in html


def _result(names: list[str], groups: list[str], note: str = "") -> dict:
    return {"benchmark": "x1", "version": "2", "date": "2026-12-23", "question": "Which?", "control": names[0], "note": note, "limit": None,
            "folder": "reports/benchmarks/x1/run",
            "groups": [{"group": group, "metric": "accuracy", "unit": "points", "lower_is_better": False,
                        "decision": {"named": names[-1] if group == groups[0] else None},
                        "techniques": [{"name": name, "estimate": 0.5} for name in names]} for group in groups]}


def test_results_on_github_name_the_same_winner_and_put_the_longer_side_down():
    page = Path("catalog/generated/findings.md")
    text = build_docs.measured_markdown([_result(["a", "b", "c"], ["g", "h"], "It is odd.")], page)
    assert "| Accuracy | `g` | `h` |" in text and "| `a` (control) | 50.0 | 50.0 |" in text and "| `c` | **50.0** | 50.0 |" in text
    assert "> ⚠️ **Read with care:** It is odd." in text
    assert "[Report](../../reports/benchmarks/x1/run/report.md)" in text and "[Every run](../../reports/benchmarks/x1/README.md)" in text
    turned = build_docs.measured_markdown([_result(["a", "b"], ["g", "h", "i"])], page)
    assert "| Accuracy | `a` (control) | `b` |" in turned and "| `g` | 50.0 | **50.0** |" in turned and "Read with care" not in turned


def test_a_technique_over_the_limit_is_marked_however_high_it_scores():
    result = {**_result(["a", "b"], ["g"]), "limit": {"statistic": "over_merge_rate", "below": 0.01}}
    result["groups"][0]["decision"]["named"] = "a"
    for technique, rate, within in zip(result["groups"][0]["techniques"], ("0.0", "12.0"), (True, False), strict=True):
        technique.update(limited=rate, within_limit=within)
    text = build_docs.measured_markdown([result], Path("catalog/generated/findings.md"))
    assert "| Accuracy / over merge rate | `g` |" in text and "| **50.0** / 0.0 |" in text and "| `b` | 50.0 / 12.0 ✗ |" in text
    assert "✗: the over merge rate is not surely below 1.0" in text


def test_every_result_the_atlas_shows_is_on_the_github_findings_page_too():
    data = json.loads((build_docs.ROOT / "atlas/data/docs.json").read_text(encoding="utf-8"))
    page = (build_docs.ROOT / build_docs.FINDINGS).read_text(encoding="utf-8")
    for result in data["measured"]:
        assert f"{result['benchmark']} v{result['version']}, measured {result['date']}" in page
        assert all(f"`{group['group']}`" in page for group in result["groups"])
        for technique in (technique for group in result["groups"] for technique in group["techniques"]):
            assert re.search(rf"[ *]{re.escape(technique['shown'][0])}[ *]", page), "both pages must round alike"


def test_a_failed_check_says_where_the_file_on_disk_first_differs():
    assert build_docs.first_difference(None, "x") == "missing"
    where = build_docs.first_difference('{"html": "<p>a</p>"}\n', '{"html": "<p>b</p>"}\n')
    assert where.startswith("line 1, column 14:") and "<p>a" in where and "<p>b" in where
    assert build_docs.first_difference("a\n", "a\nb\n") == "1 lines on disk, 2 built"


def test_the_docs_renderer_is_pinned_and_ci_renders_with_the_same_versions():
    groups = tomllib.loads((build_docs.ROOT / "pyproject.toml").read_text(encoding="utf-8"))["dependency-groups"]
    pins = {spec.split("==")[0]: spec for spec in groups["docs"]}
    assert set(pins) == {"markdown-it-py", "pygments"} and all("==" in spec for spec in pins.values()), \
        "docs.json is compared byte for byte, so the renderer that writes it must be an exact version"
    assert {"include-group": "docs"} in groups["dev"]
    assert "-r requirements/ci.txt" in (build_docs.ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    lock = (build_docs.ROOT / "requirements" / "ci.txt").read_text(encoding="utf-8")
    assert all(f"\n{spec} " in lock for spec in pins.values()), "CI installs the lock: run `make lock`"
    assert pins == {"markdown-it-py": f"markdown-it-py=={markdown_it.__version__}",
                    "pygments": f"pygments=={pygments.__version__}"}, "run `make install` to get the pinned renderer"
