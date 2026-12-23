"""Compile the documentation into the atlas, so that GitHub and the atlas show the same pages.

The Markdown files are the only source; GitHub shows them as they are, and the atlas
shows them from ``atlas/data/docs.json``, which this script writes:

1. ``docs/techniques.md``, the list of implemented techniques, and ``docs/progress.md``, how far
   the work is (``docs_progress.py``), are generated first, so they are Markdown pages like the others;
2. the menus come from ``docs/README.md``: each ``##`` section there (Guide, Plan,
   Concepts, Folders) is one atlas menu, and its table lists the pages in order, so the
   GitHub index and the atlas cannot disagree;
3. every documentation page (the set ``check_markdown_docs.py`` checks) is rendered to
   HTML with GitHub's heading anchors, and its links are rewritten to atlas routes
   (``#/guide/getting-started?at=-4-get-the-models``) or to the repository file; a link
   to a capability's folder opens that capability's atlas page;
4. the latest test run of every benchmark in ``reports/benchmarks/`` is summarised for
   the Findings page: as cards in the atlas, as tables in its Markdown copy;
5. every Markdown page gets the atlas's navigation written into it for GitHub (the header,
   a section's pages on its home, a pager; ``docs_navigation.py``), which the atlas itself
   leaves out. The Markdown copies of the atlas's own views (``catalog/generated/``) get the
   navigation but are not atlas pages: a link to one opens the view.

``--check`` builds in memory and fails when any file on disk differs; CI runs it.
"""

from __future__ import annotations

import argparse
import contextlib
import functools
import html
import itertools
import json
import os
import re
import sys
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote

import yaml
from markdown_it import MarkdownIt
from markdown_it.common.utils import escapeHtml
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import docs_progress  # noqa: E402
from check_markdown_docs import _documentation_files, _github_slug, _heading_text  # noqa: E402
from docs_navigation import decorate, label_of, strip, view_copy_route  # noqa: E402

OUTPUT = Path("atlas/data/docs.json")
TECHNIQUES = Path("docs/techniques.md")
FINDINGS = Path("catalog/generated/findings.md")
PLAN = Path("catalog/generated/plan.md")
TAXONOMY = Path("catalog/taxonomy.yaml")
CAPABILITIES = Path("src/knowledge_graphs/capabilities")
ATLAS = Path("atlas/index.html")
INDEX = Path("docs/README.md")
# The atlas route for each section of docs/README.md; "Folders" pages sit in the Guide.
SECTIONS = {"Guide": "guide", "Plan": "plan", "Concepts": "concepts", "Folders": "guide"}
# Pages that are an index of other pages: the atlas shows the menu instead.
INDEX_PAGES = {Path("README.md"), INDEX}
_EXTERNAL = ("http://", "https://", "mailto:", "tel:", "data:")
_TABLE_LINK = re.compile(r"^\|\s*\[[^\]]+\]\(([^)]+)\)\s*\|\s*(.*?)\s*\|\s*$")
_LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")
VERDICTS = {"🟢": "better", "🔴": "worse", "⚪": "same", "🟡": "open"}
"""The marks of ``benchmarks/report.py``, and the atlas's class for each."""
_MEASURED = re.compile(r"<!-- measured -->\n.*?<!-- /measured -->", re.S)


@functools.cache
def _capability_ids() -> frozenset[str]:
    taxonomy = yaml.safe_load((ROOT / TAXONOMY).read_text(encoding="utf-8"))
    return frozenset(capability["id"] for capability in taxonomy["capabilities"])


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


# ---------------------------------------------------------------- the generated technique list


def progress() -> docs_progress.Progress:
    """What is built, measured and planned, from the registry, the test runs and ``catalog/progress.yaml``."""

    from knowledge_graphs.core.registry import discover

    taxonomy = yaml.safe_load((ROOT / TAXONOMY).read_text(encoding="utf-8"))
    return docs_progress.Progress(ROOT, taxonomy, list(discover().variants()))


def techniques_markdown(measured: Mapping[str, Mapping[str, Path]]) -> str:
    """``docs/techniques.md``: every registered implementation, by layer and capability, and where it was *measured*."""

    from knowledge_graphs.core.registry import discover
    from knowledge_graphs.research.icons import LAYER, with_icon

    taxonomy = yaml.safe_load((ROOT / TAXONOMY).read_text(encoding="utf-8"))
    layers, capabilities = taxonomy["layers"], taxonomy["capabilities"]
    variants = sorted(discover().variants(), key=lambda v: (v.capability, v.technique, v.name))
    by_capability: dict[str, list[Any]] = {}
    for variant in variants:
        by_capability.setdefault(variant.capability, []).append(variant)
    technique_names = {
        (capability["id"], technique["id"]): technique["name"]
        for capability in capabilities
        for technique in capability.get("techniques", [])
    }
    covered = {(v.capability, v.technique) for v in variants} & set(technique_names)
    lines = [
        "# 🛠️ Techniques: what is implemented",
        "",
        "Every technique the library implements, by the layers and capabilities of the taxonomy. `make docs` "
        + "generates this page from the registry ([`scripts/build_docs.py`](../scripts/build_docs.py)), and the atlas "
        + "shows the same page, so do not edit it by hand. A capability's name (the heading rows) opens its folder; in "
        + "the atlas it opens the capability's page, with the research behind it. [glossary.md](glossary.md) has the words and "
        + "[implementation-pattern.md](implementation-pattern.md) the rules.",
        "",
        f"In total: **{len(variants)} implementations** in **{len(by_capability)} of {len(capabilities)} capabilities**, "
        f"covering **{len(covered)} of the {len(technique_names)} techniques** in "
        f"[`catalog/taxonomy.yaml`](../{TAXONOMY.as_posix()}). *Kind* says how a technique works, *Reads* is the input "
        "it accepts, *Needs* the models or services it loads (`hf:` is a model in the Hugging Face cache) and *Measured in* "
        "the latest test run of each benchmark it took part in. [progress.md](progress.md) adds these up.",
    ]
    for layer in layers:
        members = [c for c in capabilities if c["layer"] == layer["id"]]
        implemented = [c for c in members if c["id"] in by_capability]
        if not implemented:
            continue
        lines += ["", f"## {with_icon(LAYER.get(layer['id'], ''), layer['name'])}", "",
                  "| Implementation | Technique | Kind | Reads | Needs | Measured in |",
                  "|---|---|---|---|---|---|"]
        for capability in implemented:
            # Each capability is a heading row, with its implementations under it.
            folder = (CAPABILITIES / capability["id"]).as_posix()
            lines.append(f"| **[{_cell(capability['name'])}](../{folder}/)** | | | | | |")
            for variant in by_capability[capability["id"]]:
                module = Path("src", *variant.module.split(".")).with_suffix(".py").as_posix()
                technique = technique_names.get((variant.capability, variant.technique), variant.technique)
                needs = ", ".join(f"`{item}`" for item in variant.requires) or "nothing"
                runs = ", ".join(f"[{name}](../{run.as_posix()}/report.md)"
                                 for name, run in sorted(measured.get(variant.name, {}).items())) or "not yet"
                lines.append(
                    f"| [`{variant.name}`](../{module}) | {_cell(technique)} | {_cell(variant.kind)} "
                    f"| {_cell(', '.join(variant.inputs) or 'any')} | {needs} | {runs} |"
                )
        waiting = [c["name"] for c in members if c["id"] not in by_capability]
        if waiting:
            lines += ["", f"Not implemented yet in this layer: {', '.join(waiting)}."]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- pages and routes


def page_id(source: Path) -> str:
    """The id of a page in the atlas: ``docs/overview.md`` is ``overview``, ``examples/README.md`` is ``examples``."""

    if source.parts[0] == "docs" and len(source.parts) == 2:
        return source.stem
    if source.name == "README.md":
        return source.parent.as_posix()
    return source.with_suffix("").as_posix()


def read_menus(index_text: str) -> list[dict[str, Any]]:
    """The menus in ``docs/README.md``: one per ``##`` section, its pages in table order."""

    menus: list[dict[str, Any]] = []
    for line in index_text.splitlines():
        if line.startswith("## "):
            title = line[3:].strip()
            plain = re.sub(r"^\W+", "", title)  # the heading's icon is not part of the menu's name
            group = next((name for name in SECTIONS if plain.startswith(name)), None)
            if group is None:
                raise ValueError(f"{INDEX}: section {title!r} is not one of {', '.join(SECTIONS)}")
            menus.append({"section": SECTIONS[group], "title": title, "intro": "", "pages": []})
        elif menus and (match := _TABLE_LINK.match(line)):
            target = Path(os.path.normpath(INDEX.parent / unquote(match.group(1))))
            menus[-1]["pages"].append({"source": target.as_posix(), "summary": match.group(2)})
        elif menus and line.strip() and not line.startswith("|") and not menus[-1]["pages"]:
            menus[-1]["intro"] = line.strip()
    return menus


def _sections(menus: list[dict[str, Any]], sources: set[Path]) -> dict[Path, str]:
    """Each page's section: its menu's, else ``results`` for benchmark reports, else ``guide``."""

    section: dict[Path, str] = {}
    for menu in menus:
        for entry in menu["pages"]:
            section.setdefault(Path(entry["source"]), menu["section"])
    for source in sources:
        if source not in section:
            section[source] = "results" if source.is_relative_to(Path("reports")) else "guide"
    return section


def route(source: Path, sections: dict[Path, str], fragment: str = "") -> str:
    """The atlas route of a page, with an optional heading anchor."""

    if source in INDEX_PAGES:
        return "#/guide"
    at = f"?at={quote(fragment, safe='-_.~')}" if fragment else ""
    return f"#/{sections[source]}/{quote(page_id(source), safe='/-_.~')}{at}"


def rewrite_target(raw: str, *, source: Path, sections: dict[Path, str]) -> str:
    """Turn a link written in *source* into one that works inside the atlas.

    A page becomes its atlas route, a link into the atlas becomes that route, and any
    other file is linked in the repository, relative to ``atlas/index.html``.
    """

    if not raw or raw.startswith(_EXTERNAL):
        return raw
    if raw.startswith("#"):
        return route(source, sections, unquote(raw[1:]))
    path_part, separator, fragment = unquote(raw).partition("#")
    trailing_slash = path_part.endswith("/")
    resolved = Path(os.path.normpath(source.parent / path_part))
    pages = sections.keys() | INDEX_PAGES
    if (ROOT / resolved).is_dir() and resolved / "README.md" in pages:
        resolved = resolved / "README.md"
    if resolved in pages:
        return route(resolved, sections, fragment)
    if (view := view_copy_route(resolved)) is not None:
        return view
    if resolved in (ATLAS, ATLAS.parent):
        return f"#{fragment}" if fragment.startswith("/") else "#/"
    if resolved.parent == CAPABILITIES and resolved.name in _capability_ids():
        return f"#/c/{resolved.name}"  # the atlas's page for a capability is the view of its folder
    target = Path(os.path.relpath(ROOT / resolved, ROOT / ATLAS.parent)).as_posix()
    target += "/" if trailing_slash else ""
    return quote(target, safe="/.-_~") + (separator + quote(fragment, safe="-_.~") if separator else "")


# ---------------------------------------------------------------- rendering


def _highlighter() -> Callable[[str, str, str], str]:
    formatter = HtmlFormatter(nowrap=True)

    def render(code: str, language: str, _attrs: str) -> str:
        escaped = html.escape(code)
        if language:
            with contextlib.suppress(ClassNotFound):  # an unknown language stays plain text
                escaped = highlight(code, get_lexer_by_name(language), formatter)
        label = f' data-lang="{html.escape(language)}"' if language else ""
        return f'<pre class="highlight"{label}><code>{escaped}</code></pre>\n'

    return render


def _is_page_contents(tokens: Sequence[Any], start: int) -> bool:
    """Whether the bullet list at *start* only links to headings of the same page (a contents list)."""

    depth, links = 0, 0
    for token in tokens[start:]:
        depth += token.nesting if token.type.endswith(("list_open", "list_close")) else 0
        if token.type == "inline":
            hrefs = [str(child.attrGet("href") or "") for child in token.children or [] if child.type == "link_open"]
            if len(hrefs) != 1 or not hrefs[0].startswith("#"):
                return False
            links += 1
        if depth == 0:
            return links > 1
    return False


def _inline_code(content: str) -> str:
    """Inline code that is one name stays on one line in a table; a path may break only after a ``/``."""

    if re.search(r"\s", content):
        return f"<code>{html.escape(content)}</code>"
    parts = [part for part in re.split(r"(?<=/)", content) if part]
    if len(parts) == 1:
        return f'<code class="nobreak">{html.escape(content)}</code>'
    return "<code>" + "<wbr>".join(f'<span class="nobreak">{html.escape(part)}</span>' for part in parts) + "</code>"


def _group_rows(tokens: list[Any]) -> list[Any]:
    """A table row with only its first cell filled is a heading row: in the atlas that cell spans the row."""

    kept: list[Any] = []
    index = 0
    while index < len(tokens):
        if tokens[index].type != "tr_open":
            kept.append(tokens[index])
            index += 1
            continue
        end = next(position for position in range(index, len(tokens)) if tokens[position].type == "tr_close")
        row = tokens[index:end + 1]
        cells = [position for position, token in enumerate(row) if token.type == "td_open"]
        texts = [row[position + 1].content.strip() for position in cells]
        if len(cells) > 1 and texts[0] and not any(texts[1:]):
            row[cells[0]].attrSet("colspan", str(len(cells)))
            row[0].attrSet("class", "group")
            row = [*row[:cells[1]], row[-1]]
        kept.extend(row)
        index = end + 1
    return kept


def render_page(source: Path, text: str, sections: dict[Path, str]) -> dict[str, Any]:
    """A page as the atlas shows it: title, section, HTML and its ``##`` headings."""

    md = MarkdownIt("commonmark", {"html": True, "highlight": _highlighter()})
    md.enable(["table", "strikethrough"])
    tokens = _group_rows(md.parse(text))
    title, toc = source.as_posix(), []
    occurrences: Counter[str] = Counter()
    for index, token in enumerate(tokens):
        if token.type == "bullet_list_open" and token.level == 0 and _is_page_contents(tokens, index):
            token.attrSet("class", "page-contents")
        # A result marked better, worse, the same or open gets that colour as its cell's background too.
        if token.type == "td_open" and (colour := VERDICTS.get(tokens[index + 1].content[:1])):
            token.attrSet("class", f"verdict {colour}")
        if token.type == "heading_open":
            raw = tokens[index + 1].content
            base = _github_slug(raw)
            slug = base
            while slug in occurrences:
                occurrences[base] += 1
                slug = f"{base}-{occurrences[base]}"
            occurrences[slug] = 0
            token.attrSet("id", slug)
            if token.tag == "h1" and title == source.as_posix():
                title = _heading_text(raw).strip()
            elif token.tag == "h2":
                toc.append([slug, _heading_text(raw).strip()])
    for token in tokens:
        children = token.children or []
        for index, child in enumerate([token, *children]):
            attribute = {"link_open": "href", "image": "src"}.get(child.type)
            if attribute:
                raw = str(child.attrGet(attribute) or "")
                child.attrSet(attribute, rewrite_target(raw, source=source, sections=sections))
            # A link whose label is one name (a file, a technique) is never split over two lines.
            if child.type == "link_open":
                label = "".join(c.content for c in itertools.takewhile(lambda c: c.type != "link_close", children[index:]))
                if label and not re.search(r"[\s/]", label):
                    child.attrSet("class", "nobreak")
    rules: Any = md.renderer.rules

    def heading_close(tokens: Sequence[Any], index: int, options: Any, env: Any) -> str:
        slug = str(tokens[index - 2].attrGet("id"))
        return (f'<a class="anchor" href="{route(source, sections, slug)}" aria-label="Link to this section">#</a>'
                f"</{tokens[index].tag}>\n")

    rules["heading_close"] = heading_close
    rules["text"] = lambda tokens, index, *_: docs_progress.drawn(escapeHtml(tokens[index].content))
    rules["code_inline"] = lambda tokens, index, *_: _inline_code(tokens[index].content)
    rules["table_open"] = lambda *_: '<div class="table-wrap"><table class="data">\n'
    rules["table_close"] = lambda *_: "</table></div>\n"
    return {
        "title": title,
        "label": title.split(":")[0].strip(),
        "section": sections[source],
        "source": source.as_posix(),
        "html": md.renderer.render(tokens, md.options, {}),
        "toc": toc,
    }


# ---------------------------------------------------------------- measured results


def measured_results(sections: dict[Path, str]) -> list[dict[str, Any]]:
    """The latest test run of every benchmark, for the Findings page: one entry each, one decision per group."""

    from knowledge_graphs.benchmarks.report import RESULTS, read_note, read_results, shown

    found = []
    for benchmark in sorted(path for path in (ROOT / RESULTS).glob("*") if path.is_dir()):
        tests = [
            run.parent for run in sorted(benchmark.glob("*/run.json"))
            if json.loads(run.read_text(encoding="utf-8")).get("split") == "test"
        ]
        if not tests:
            continue
        folder = tests[-1]
        record, groups = read_results(folder)
        spec = yaml.safe_load((folder / "spec.yaml").read_text(encoding="utf-8"))
        relative = folder.relative_to(ROOT)
        limit = spec.get("limit")
        kept = ("group", "items", "source", "metric", "unit", "lower_is_better", "decision")
        found.append({
            "benchmark": spec["id"],
            "version": spec["version"],
            "question": spec["question"],
            "date": record["run_date"],
            "item": spec["unit"],
            "margin": spec["margin"],
            "control": spec["control"],
            "cost": record["cost_label"],
            "limit": limit,
            "note": read_note(folder),
            "folder": relative.as_posix(),
            "groups": [
                {**{key: group[key] for key in kept},
                 "techniques": [{**{key: technique[key] for key in ("name", "estimate", "ci95", "cost")},
                                 # As text too: a browser rounds 68.25 up where Python does not, and both pages must agree.
                                 "shown": [shown(value, group["unit"]) for value in (technique["estimate"], *technique["ci95"])],
                                 **({"limited": shown(technique["scores"][limit["statistic"]], "points"),
                                     "within_limit": technique["within_limit"]} if limit else {})}
                                for technique in group["techniques"]]}
                for group in groups
            ],
            "report": route(relative / "report.md", sections),
            "conclusion": route(relative / "conclusion.md", sections),
            "runs": route(relative.parent / "README.md", sections),
        })
    return found


def measured_markdown(results: Sequence[Mapping[str, Any]], page: Path) -> str:
    """The same results for GitHub: one table per benchmark, its longer side down, the named technique in bold."""

    from knowledge_graphs.benchmarks.report import shown, title

    lines = ["A technique in **bold** is the one that the benchmark's rule names; where none is bold, the rule names none."]
    for result in results:
        groups, control, limit = result["groups"], result["control"], result["limit"]
        names = list(dict.fromkeys(technique["name"] for group in groups for technique in group["techniques"]))
        cells = {}
        for group in groups:
            for technique in group["techniques"]:
                value = shown(technique["estimate"], group["unit"])
                if technique["name"] == group["decision"]["named"]:
                    value = f"**{value}**"
                if limit:
                    value += f" / {technique['limited']}{'' if technique['within_limit'] else ' ✗'}"
                cells[technique["name"], group["group"]] = value
        down, across = names, [group["group"] for group in groups]
        labels = {**{name: f"`{name}`" + (" (control)" if name == control else "") for name in names},
                  **{group["group"]: f"`{group['group']}`" for group in groups}}
        if len(across) > len(down):
            down, across = across, down
        first = groups[0]
        folder = Path(os.path.relpath(result["folder"], page.parent)).as_posix()
        lines += [
            "", f"### 🏁 {result['benchmark']} v{result['version']}, measured {result['date']}", "", result["question"].strip(), "",
            *([f"> ⚠️ **Read with care:** {result['note']}", ""] if result["note"] else []),
            "| " + " | ".join([title(first["metric"]) + (f" / {title(limit['statistic']).lower()}" if limit else ""),
                               *(labels[name] for name in across)]) + " |",
            "|---|" + "---:|" * len(across),
            *("| " + " | ".join([labels[row], *(cells.get((row, column), cells.get((column, row), "–")) for column in across)]) + " |"
              for row in down),
            "",
            *([f"✗: the {title(limit['statistic']).lower()} is not surely below {shown(limit['below'], 'points')}, so the "
               "technique cannot be named, however high it scores.", ""] if limit else []),
            f"{'Lower' if first['lower_is_better'] else 'Higher'} is better. [Report]({folder}/report.md) · "
            f"[Conclusion and limits]({folder}/conclusion.md) · [Every run]({Path(folder).parent.as_posix()}/README.md)",
        ]
    return "\n".join(lines)


# ---------------------------------------------------------------- build and check


def _summary_html(text: str) -> str:
    """A menu entry's summary for a tile, which is itself a link: links become text, code stays code."""

    plain = _LINK.sub(r"\1", text).strip()
    return MarkdownIt("commonmark").renderInline(plain[:1].upper() + plain[1:] + ".")


def build() -> dict[Path, str]:
    """Every Markdown page with its navigation, the two generated ones included, and ``atlas/data/docs.json``."""

    state = progress()
    written = {TECHNIQUES: techniques_markdown(state.measured), docs_progress.PAGE: state.markdown()}
    # .github/ holds GitHub's own forms (the pull-request template), not documentation.
    markdown = {
        path.relative_to(ROOT) for path in _documentation_files(ROOT) if path.relative_to(ROOT).parts[0] != ".github"
    } | written.keys()
    texts = {path: written[path] if path in written else (ROOT / path).read_text(encoding="utf-8") for path in markdown}
    sources = {path for path in markdown if view_copy_route(path) is None}
    menus = read_menus((ROOT / INDEX).read_text(encoding="utf-8"))
    for menu in menus:
        for entry in menu["pages"]:
            if Path(entry["source"]) not in sources:
                raise ValueError(f"{INDEX} lists {entry['source']}, which is not a documentation page")
    sections = _sections(menus, sources - INDEX_PAGES)
    pages: dict[str, dict[str, Any]] = {}
    for source in sorted(sources - INDEX_PAGES):
        identifier = page_id(source)
        if identifier in pages:
            raise ValueError(f"{source} and {pages[identifier]['source']} would share the atlas id {identifier!r}")
        pages[identifier] = render_page(source, strip(texts[source]), sections)
    labels = {path: label_of(path, text) for path, text in texts.items()}
    titles = {path: label_of(path, text, full=True) for path, text in texts.items()}
    decorated = {
        path: decorate(text, path, sections=sections, menus=menus, labels=labels, titles=titles)
        for path, text in sorted(texts.items())
    }
    for menu in menus:
        menu["pages"] = [
            {"id": page_id(Path(entry["source"])), "label": pages[page_id(Path(entry["source"]))]["label"],
             "summary": _summary_html(entry["summary"])}
            for entry in menu["pages"]
        ]
    measured = measured_results(sections)
    decorated[FINDINGS] = _MEASURED.sub(
        lambda _: f"<!-- measured -->\n\n{measured_markdown(measured, FINDINGS)}\n\n<!-- /measured -->", decorated[FINDINGS])
    decorated[PLAN] = docs_progress.BLOCK.sub(
        lambda _: f"<!-- progress -->\n\n{state.summary(PLAN)}\n\n<!-- /progress -->", decorated[PLAN])

    def to_atlas(target: str) -> str:
        return rewrite_target(quote(target, safe="/#"), source=Path("README.md"), sections=sections)

    data = {"menus": menus, "pages": pages, "measured": measured, "progress": state.data(to_atlas)}
    return {**decorated, OUTPUT: json.dumps(data, ensure_ascii=False, indent=1) + "\n"}


def first_difference(on_disk: str | None, built: str) -> str:
    """Where a file on disk first differs from what the build makes, short enough for a CI log."""

    if on_disk is None:
        return "missing"
    disk_lines, built_lines = on_disk.splitlines(), built.splitlines()
    for number, (disk_line, built_line) in enumerate(zip(disk_lines, built_lines, strict=False), start=1):
        if disk_line != built_line:
            column = next((i for i, (a, b) in enumerate(zip(disk_line, built_line, strict=False)) if a != b),
                          min(len(disk_line), len(built_line)))
            start = max(0, column - 50)
            return (f"line {number}, column {column + 1}: on disk {disk_line[start:column + 50]!r}, "
                    f"built {built_line[start:column + 50]!r}")
    return f"{len(disk_lines)} lines on disk, {len(built_lines)} built"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare only; exit 1 if the file is out of date")
    args = parser.parse_args(argv)
    outputs = build()
    pages = len(json.loads(outputs[OUTPUT])["pages"])
    on_disk = {path: (ROOT / path).read_text(encoding="utf-8") if (ROOT / path).exists() else None for path in outputs}
    stale = [path for path, text in outputs.items() if on_disk[path] != text]
    if args.check:
        if stale:
            names = " and ".join(path.as_posix() for path in stale)
            print(f"docs-build-check-failed: {names} out of date. Fix: run `make docs`", file=sys.stderr)
            for path in stale[:5]:
                print(f"  {path.as_posix()}: {first_difference(on_disk[path], outputs[path])}", file=sys.stderr)
            if OUTPUT in stale and all(path == OUTPUT for path in stale):
                print("  Only the HTML differs: check that markdown-it-py and pygments match the `docs` group in "
                      "pyproject.toml (`pip install --group docs`).", file=sys.stderr)
            return 1
        print(f"docs-build-check-ok: {len(outputs) - 1} Markdown pages and {OUTPUT} are current ({pages} atlas pages)")
        return 0
    for path in stale:
        (ROOT / path).write_text(outputs[path], encoding="utf-8")
    names = [path.as_posix() for path in stale]
    written = "nothing changed" if not names else ", ".join(names) if len(names) <= 5 else f"{len(names)} files written"
    print(f"docs-build-ok: {written} ({pages} atlas pages)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
