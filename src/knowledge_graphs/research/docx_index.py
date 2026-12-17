"""Read a research appendix (.docx link index) into ordered, sectioned entries.

The appendices in ``research/`` are generated link indexes with a fixed shape:

* one title paragraph (bold, large) and one intro paragraph;
* section headings: bold paragraphs carrying a bookmark and a trailing count,
  e.g. ``LinkedIn posts (2,141)`` or ``2026 (5,373 papers)``;
* entries: list paragraphs whose first run is a hyperlink to the source.

Headings are all styled alike, so nesting is recovered from the counts: a
heading opens a child section while its parent still has entries left to
account for. This keeps the reader independent of any one appendix and lets
new appendices with the same shape be ingested without code changes.
"""

from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from lxml import etree

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
# "(2,141)", "(5,373 papers)", "(1,857 papers across 50 subtopics)"
_COUNT = re.compile(r"\(([\d,]+)\b[^()]*\)\s*$")


@dataclass(frozen=True)
class IndexEntry:
    """One linked source line as it appears in an appendix."""

    appendix: str
    section: tuple[str, ...]
    position: int
    text: str
    url: str


@dataclass
class _Section:
    name: str
    declared: int | None
    consumed: int = 0
    children: list[str] = field(default_factory=list)

    @property
    def open(self) -> bool:
        return self.declared is not None and self.consumed < self.declared


@dataclass(frozen=True)
class AppendixIndex:
    appendix: str
    title: str
    intro: str
    entries: tuple[IndexEntry, ...]
    sections: dict[tuple[str, ...], int]


def heading_count(text: str) -> int | None:
    match = _COUNT.search(text)
    return int(match.group(1).replace(",", "")) if match else None


def heading_name(text: str) -> str:
    return _COUNT.sub("", text).strip()


def _family(name: str) -> str | None:
    head, sep, _ = name.partition(":")
    return head.strip().lower() if sep and len(head) <= 24 else None


def appendix_code(path: Path) -> str:
    """``Appendix A1  Knowledge Graph Papers…docx`` -> ``A1``."""
    match = re.match(r"Appendix\s+([A-Z]\d?)\b", path.stem)
    return match.group(1) if match else path.stem


def _text(node: etree._Element) -> str:
    return "".join(t.text or "" for t in node.iter(_W + "t"))


def _relationships(archive: zipfile.ZipFile) -> dict[str, str]:
    rels = etree.fromstring(archive.read("word/_rels/document.xml.rels"))
    return {
        rel.get("Id"): rel.get("Target")
        for rel in rels.iter(_REL + "Relationship")
        if rel.get("TargetMode") == "External"
    }


def read_appendix(path: str | Path) -> AppendixIndex:
    path = Path(path)
    code = appendix_code(path)
    with zipfile.ZipFile(path) as archive:
        targets = _relationships(archive)
        root = etree.fromstring(archive.read("word/document.xml"))

    title = intro = ""
    stack: list[_Section] = []
    last_stack: list[_Section] = []
    last_path: tuple[str, ...] = ()
    entries: list[IndexEntry] = []
    sections: dict[tuple[str, ...], int] = {}

    for paragraph in root.iter(_W + "p"):
        text = _text(paragraph).strip()
        if not text:
            continue
        ppr = paragraph.find(_W + "pPr")
        is_list = ppr is not None and ppr.find(_W + "numPr") is not None
        is_heading = (
            not is_list
            and paragraph.find(_W + "bookmarkStart") is not None
            and paragraph.find(".//" + _W + "b") is not None
        )
        if is_heading and not title:
            title = text
            continue
        if is_heading:
            name, declared = heading_name(text), heading_count(text)
            # Close every section that is already fully accounted for, then
            # nest under the innermost section that still has room for the
            # new heading's declared entries.
            closed: _Section | None = None
            while stack and not stack[-1].open:
                closed = stack.pop()
            parent = stack[-1] if stack else None
            # Sibling families ("Topic: rdf", "Topic: owl") stay together even
            # when the parent's declared count is a de-duplicated total.
            sibling = (
                closed is not None
                and len(last_path) > 1
                and _family(name) is not None
                and _family(name) == _family(last_path[-1])
            )
            if sibling:
                stack[:] = list(last_stack[:-1])
                parent = stack[-1]
                parent.consumed += declared or 0
                parent.children.append(name)
            elif (
                parent is not None
                and parent.declared is not None
                and declared is not None
                and declared <= parent.declared - parent.consumed
            ):
                parent.consumed += declared
                parent.children.append(name)
            else:
                stack.clear()
            stack.append(_Section(name, declared))
            last_stack = list(stack)
            last_path = tuple(s.name for s in stack)
            sections[last_path] = declared or 0
            continue
        if not is_list:
            intro = intro or text
            continue
        link = paragraph.find(_W + "hyperlink")
        url = targets.get(link.get(_R + "id"), "") if link is not None else ""
        # An entry after a full child section belongs to the enclosing one.
        while len(stack) > 1 and not stack[-1].open:
            stack.pop()
        if stack:
            stack[-1].consumed += 1
        entries.append(
            IndexEntry(
                appendix=code,
                section=tuple(s.name for s in stack),
                position=len(entries),
                text=text,
                url=url,
            )
        )

    return AppendixIndex(code, title, intro, tuple(entries), sections)
