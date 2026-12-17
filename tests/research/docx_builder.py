"""Write tiny appendix-shaped .docx files for tests (same shape as the files in research/)."""

from __future__ import annotations

import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
HYPERLINK = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"

# A document is a list of ("title" | "intro" | "heading", text) and ("entry", text, url).
Item = tuple[str, ...]


def write_appendix(path: Path, items: list[Item]) -> Path:
    paragraphs, rels = [], []
    for n, item in enumerate(items):
        kind, text = item[0], escape(item[1])
        if kind in ("title", "heading"):
            paragraphs.append(
                f'<w:p><w:bookmarkStart w:id="{n}" w:name="h{n}"/>'
                f"<w:r><w:rPr><w:b/></w:rPr><w:t>{text}</w:t></w:r></w:p>"
            )
        elif kind == "intro":
            paragraphs.append(f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>")
        elif kind == "entry":
            rid = f"rId{n}"
            rels.append(
                f'<Relationship Id="{rid}" Type="{HYPERLINK}" Target="{escape(item[2])}" TargetMode="External"/>'
            )
            paragraphs.append(
                '<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>'
                f'<w:hyperlink r:id="{rid}"><w:r><w:t>{text}</w:t></w:r></w:hyperlink></w:p>'
            )
        else:
            raise ValueError(kind)
    document = (
        f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{W}" xmlns:r="{R}"><w:body>'
        + "".join(paragraphs)
        + "</w:body></w:document>"
    )
    relationships = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(rels)
        + "</Relationships>"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    # Fixed timestamps: the same content must give the same bytes (and sha256) on every run.
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(zipfile.ZipInfo("word/document.xml", date_time=(1980, 1, 1, 0, 0, 0)), document)
        archive.writestr(zipfile.ZipInfo("word/_rels/document.xml.rels", date_time=(1980, 1, 1, 0, 0, 0)), relationships)
    return path
