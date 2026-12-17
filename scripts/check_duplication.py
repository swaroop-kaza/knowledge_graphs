"""Fail when code is copied instead of shared.

Two scans, the ones the Phase 0 audit in docs/improvement-plan.md used:

* **Structural clones.** Every function or method with at least
  ``MIN_STATEMENTS`` statements is reduced to the shape of its syntax tree, with
  identifiers and literals ignored. Two functions with the same shape are one
  implementation written twice.
* **Copied blocks.** Every run of ``BLOCK_LINES`` consecutive meaningful lines
  (blank lines, comments, imports and lines of only brackets left out) that
  appears in more than one file.

A deliberate exception goes in ``ALLOWED`` with its reason. Run with
``--report`` to print every finding without failing.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "knowledge_graphs"
MIN_STATEMENTS = 6
BLOCK_LINES = 6

# Deliberate exceptions: a finding key (as printed by --report) and why it stays.
ALLOWED: dict[str, str] = {
    # A protocol's method signature, restated by each implementation (the type checker needs it there).
    "block:c273b1188d5a": "LLM provider `complete` signature: the base protocol and each provider declare it",
    "block:218097cefc08": "LLM provider `complete` signature: the Bedrock and HTTP-API providers declare it",
    "block:714d10d5ee88": "claim extractor `extract` signature: the protocol and each extractor declare it",
    "block:fec2d0739152": "mention detector `detect` signature: the protocol and the GLiNER detector declare it",
    "block:3d80ab5aca15": "workload backend `execute` signature: the in-memory and Neo4j backends declare it",
    # One call to a shared constructor, its keyword arguments named the same way at each site.
    "block:04c18ca1b6a3": "`return ConstructionBatch(...)` closing three table mappers; each passes different metadata",
    "block:a42fedc98b58": "`return ConstructionBatch(...)` closing the text pipeline and the CSVW mapper",
    # Research citations: two variants built on the same papers.
    "block:0022167a3e1d": "the semantic column profiler and the catalog mapper cite the same three table-interpretation papers",
}


@dataclass(frozen=True)
class Location:
    path: str
    line: int
    name: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line} {self.name}".rstrip()


class _Shape(ast.NodeTransformer):
    """Replace every identifier and literal so only the structure is compared."""

    def visit_Name(self, node: ast.Name) -> ast.AST:
        return ast.copy_location(ast.Name(id="_", ctx=node.ctx), node)

    def visit_arg(self, node: ast.arg) -> ast.AST:
        node.arg = "_"
        node.annotation = None
        return node

    def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
        self.generic_visit(node)
        node.attr = "_"
        return node

    def visit_keyword(self, node: ast.keyword) -> ast.AST:
        self.generic_visit(node)
        node.arg = "_" if node.arg is not None else None
        return node

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        return ast.copy_location(ast.Constant(value=type(node.value).__name__), node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        return self._function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> ast.AST:
        return self._function(node)

    def _function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> ast.AST:
        node.name = "_"
        node.returns = None
        node.decorator_list = []
        node.body = _without_docstring(node.body)
        self.generic_visit(node)
        return node


def _docstring(body: list[ast.stmt]) -> ast.Expr | None:
    first = body[0] if body else None
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
        return first
    return None


def _without_docstring(body: list[ast.stmt]) -> list[ast.stmt]:
    return body[1:] if _docstring(body) is not None else body


def _statement_count(node: ast.AST) -> int:
    return sum(isinstance(child, ast.stmt) for child in ast.walk(node)) - 1


def _python_files() -> list[Path]:
    return sorted(path for path in PACKAGE.rglob("*.py") if "__pycache__" not in path.parts)


def _relative(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def structural_clones() -> dict[str, list[Location]]:
    groups: dict[str, list[Location]] = defaultdict(list)
    for path in _python_files():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        parents: dict[ast.AST, str] = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                for child in node.body:
                    parents[child] = node.name
        for node in ast.walk(tree):
            if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                continue
            body = _without_docstring(node.body)
            if sum(_statement_count(stmt) + 1 for stmt in body) < MIN_STATEMENTS:
                continue
            owner = parents.get(node)
            name = f"{owner}.{node.name}" if owner else node.name
            shape = ast.dump(_Shape().visit(ast.parse(ast.unparse(node)).body[0]), annotate_fields=False)
            digest = hashlib.sha256(shape.encode()).hexdigest()[:12]
            groups[digest].append(Location(_relative(path), node.lineno, name))
    return {f"clone:{digest}": locs for digest, locs in groups.items() if len(locs) > 1}


_TRIVIAL = re.compile(r"^[\s()\[\]{}:,]*$")
_SKIP = re.compile(r"^\s*(#|import\s|from\s+\S+\s+import\s|@)")


def _meaningful_lines(path: Path) -> list[tuple[int, str]]:
    source = path.read_text(encoding="utf-8")
    docstring_lines: set[int] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            doc = _docstring(node.body)
            if doc is not None:
                docstring_lines.update(range(doc.lineno, (doc.end_lineno or doc.lineno) + 1))
    lines = []
    in_import = False
    for number, raw in enumerate(source.splitlines(), start=1):
        text = raw.strip()
        if in_import:
            in_import = not text.endswith(")")
            continue
        if text.startswith(("from ", "import ")) and text.endswith("("):
            in_import = True
            continue
        if number in docstring_lines or not text or _TRIVIAL.match(text) or _SKIP.match(text):
            continue
        lines.append((number, re.sub(r"\s+", " ", text)))
    return lines


def copied_blocks() -> dict[str, list[Location]]:
    windows: dict[str, list[Location]] = defaultdict(list)
    for path in _python_files():
        lines = _meaningful_lines(path)
        seen_here: set[str] = set()
        for start in range(len(lines) - BLOCK_LINES + 1):
            block = "\n".join(text for _, text in lines[start : start + BLOCK_LINES])
            digest = hashlib.sha256(block.encode()).hexdigest()[:12]
            if digest in seen_here:
                continue
            seen_here.add(digest)
            windows[digest].append(Location(_relative(path), lines[start][0], ""))
    findings: dict[str, list[Location]] = {}
    for digest, locs in windows.items():
        if len({loc.path for loc in locs}) > 1:
            findings[f"block:{digest}"] = locs
    return _merge_overlapping(findings)


def _merge_overlapping(findings: dict[str, list[Location]]) -> dict[str, list[Location]]:
    """Report a long copied region once, keyed by the files it joins, not once per window."""

    merged: dict[tuple[str, ...], tuple[str, list[Location]]] = {}
    for key, locs in sorted(findings.items(), key=lambda item: min(loc.line for loc in item[1])):
        files = tuple(sorted({loc.path for loc in locs}))
        if files in merged:
            continue
        merged[files] = (key, locs)
    return {key: locs for key, locs in merged.values()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--report", action="store_true", help="print every finding and exit 0")
    args = parser.parse_args(argv)
    findings = {**structural_clones(), **copied_blocks()}
    failing = {key: locs for key, locs in findings.items() if key not in ALLOWED}
    stale = sorted(set(ALLOWED) - set(findings))
    for key, locs in sorted(findings.items()):
        if key in failing or args.report:
            reason = f"  (allowed: {ALLOWED[key]})" if key in ALLOWED else ""
            print(f"{key}{reason}")
            for loc in sorted(locs, key=str):
                print(f"    {loc}")
    for key in stale:
        print(f"{key}: listed in ALLOWED but no longer found; remove it from scripts/check_duplication.py")
    if args.report:
        print(f"{len(findings)} findings ({len(failing)} not allowed)")
        return 0
    if failing or stale:
        print(
            f"{len(failing)} copies found. Move the shared code to one owner (docs/improvement-plan.md, "
            "'Rules that keep the code free of duplicates'), or list a deliberate exception in ALLOWED with its reason."
        )
        return 1
    print("no duplicated code found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
