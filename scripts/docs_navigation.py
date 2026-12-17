"""The navigation every Markdown page carries on GitHub, written by ``make docs``.

The atlas has a header on every page (Findings · Concepts & techniques · Sources · Plan ·
Guide), menu tiles on each section's home, and a pager from page to page. GitHub shows
none of that, so ``build_docs.py`` writes the same three things into the Markdown, between
HTML comments that GitHub does not display:

- ``<!-- nav -->`` at the top of every page: the atlas's header, the page's own section in
  bold, with ``README.md`` as Home;
- ``<!-- menu: <section> -->`` where a section's home asks for it: that section's pages, as
  the atlas's tiles, taken from the menus in ``docs/README.md``;
- ``<!-- pager -->`` at the bottom: the previous and next page of the menu, or the page one
  level up.

The atlas shows its own navigation, so ``strip`` drops these blocks before a page is
rendered there.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from knowledge_graphs.research.icons import VIEW as ICON

HOME = Path("README.md")
GUIDE = Path("docs/README.md")
GENERATED = Path("catalog/generated")
CAPABILITY_PAGES = GENERATED / "capabilities"
# The atlas's header in its order: the label, the page that is that view on GitHub, and the atlas route.
VIEWS = (
    ("Findings", GENERATED / "findings.md", "#/"),
    ("Concepts & techniques", GENERATED / "landscape.md", "#/landscape"),
    ("Sources", GENERATED / "sources.md", "#/sources"),
    ("Plan", GENERATED / "plan.md", "#/plan"),
    ("Guide", GUIDE, "#/guide"),
)
VIEW_OF_SECTION = {"guide": "Guide", "plan": "Plan", "concepts": "Concepts & techniques", "results": "Findings"}
HOME_OF_SECTION = {"guide": GUIDE, "plan": GENERATED / "plan.md", "concepts": GENERATED / "landscape.md"}

_NAV = re.compile(r"\A<!-- nav -->\n.*?<!-- /nav -->\n+", re.S)
_PAGER = re.compile(r"\n*<!-- pager -->\n.*?<!-- /pager -->\n*\Z", re.S)
_MENU = re.compile(r"<!-- menu: (\w+) -->\n.*?<!-- /menu -->", re.S)
_LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")


def named(view: str) -> str:
    """A view's name with its icon, as the atlas's header shows it (``Home`` included)."""

    return f"{ICON[view]} {view}" if view in ICON else view


def view_copy_route(source: Path) -> str | None:
    """The atlas route of a page that copies an atlas view, or ``None`` for a page of its own."""

    for _, page, route in VIEWS:
        if source == page and source.is_relative_to(GENERATED):
            return route
    if source.parent == CAPABILITY_PAGES:
        return f"#/c/{source.stem}"
    return None


def strip(text: str) -> str:
    """A page without the navigation, as the atlas renders it."""

    return _MENU.sub("", _PAGER.sub("\n", _NAV.sub("", text)))


def _href(source: Path, target: Path, anchor: str = "") -> str:
    return Path(os.path.relpath(target, source.parent)).as_posix() + anchor


def label_of(source: Path, text: str, *, full: bool = False) -> str:
    """A page's short name: its view's name, else its title up to a colon, as the atlas labels it (``full``: all of it)."""

    if source == HOME:
        return named("Home")
    for label, page, _ in VIEWS:
        if source == page:
            return named(label)
    title = next((line[2:] for line in text.splitlines() if line.startswith("# ")), source.stem)
    plain = re.sub(r"[`*]", "", _LINK.sub(r"\1", title))
    return plain.strip() if full else plain.split(":")[0].strip()


def _current(source: Path, sections: Mapping[Path, str]) -> str:
    if source == HOME:
        return "Home"
    for label, page, _ in VIEWS:
        if source == page:
            return label
    if source.parent == CAPABILITY_PAGES:
        return "Concepts & techniques"
    return VIEW_OF_SECTION.get(sections.get(source, "guide"), "Guide")


def bar(source: Path, sections: Mapping[Path, str]) -> str:
    """The atlas's header as one line of links, the page's own section in bold."""

    current = _current(source, sections)
    items = [("Home", HOME), *((label, page) for label, page, _ in VIEWS)]
    links = [f"[{named(label)}]({_href(source, page)})" for label, page in items]
    return " · ".join(f"**{link}**" if label == current else link for (label, _), link in zip(items, links, strict=True))


def menu_table(source: Path, menu: Mapping[str, Any], labels: Mapping[Path, str]) -> str:
    """A section's pages as a table, the Markdown form of the atlas's tiles."""

    rows = []
    for entry in menu["pages"]:
        page, summary = Path(entry["source"]), _LINK.sub(r"\1", entry["summary"])
        rows.append(f"| [{labels[page]}]({_href(source, page)}) | {summary} |")
    return "\n".join(["| Page | Use it to |", "|---|---|", *rows])


def pager(source: Path, menus: Sequence[Mapping[str, Any]], labels: Mapping[Path, str],
          titles: Mapping[Path, str]) -> str | None:
    """The previous and next page of the page's menu, or the page one level up; ``None`` for a view's home.

    *labels* are the short names a menu uses; *titles* name the page one level up in full.
    """

    def link(target: Path, text: str) -> str:
        return f"[{text}]({_href(source, target)})"

    for menu in menus:
        order = [Path(entry["source"]) for entry in menu["pages"]]
        if source in order:
            at = order.index(source)
            home = HOME_OF_SECTION[menu["section"]]
            parts = []
            if at > 0:
                parts.append("← " + link(order[at - 1], labels[order[at - 1]]))
            parts.append("↑ " + link(home, labels.get(home, named(VIEW_OF_SECTION[menu["section"]]))))
            if at + 1 < len(order):
                parts.append(link(order[at + 1], labels[order[at + 1]]) + " →")
            return " · ".join(parts)
    if source == HOME or any(source == page for _, page, _ in VIEWS):
        return None
    if source.parent == CAPABILITY_PAGES:
        return "↑ " + link(GENERATED / "landscape.md", named("Concepts & techniques"))
    parent = source.parent if source.name != "README.md" else source.parent.parent
    while parent != Path(".") and (parent / "README.md") not in labels:
        parent = parent.parent
    up = parent / "README.md" if parent != Path(".") else HOME
    return "↑ " + link(up, titles.get(up, named("Home")))


def decorate(text: str, source: Path, *, sections: Mapping[Path, str], menus: Sequence[Mapping[str, Any]],
             labels: Mapping[Path, str], titles: Mapping[Path, str]) -> str:
    """The page with its navigation written in; applying it twice changes nothing."""

    by_section = {menu["section"]: menu for menu in reversed(menus)}  # the first menu of a section is its own

    def fill(match: re.Match[str]) -> str:
        menu = by_section.get(match.group(1))
        listed = f"\n{menu_table(source, menu, labels)}\n\n" if menu else ""
        return f"<!-- menu: {match.group(1)} -->\n{listed}<!-- /menu -->"

    body = _MENU.sub(fill, _PAGER.sub("", _NAV.sub("", text))).rstrip("\n") + "\n"
    out = f"<!-- nav -->\n\n{bar(source, sections)}\n\n<!-- /nav -->\n\n{body}"
    bottom = pager(source, menus, labels, titles)
    if bottom:
        out += f"\n<!-- pager -->\n\n---\n\n{bottom}\n\n<!-- /pager -->\n"
    return out
