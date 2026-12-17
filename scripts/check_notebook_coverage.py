"""Check that every registered technique is demonstrated in at least one notebook.

The registry (``knowledge_graphs.core.registry``) is the only list of techniques.
A variant counts as demonstrated when a notebook code cell names its class or its
registry name. There is no hand-kept coverage file to fall out of date.

    python scripts/check_notebook_coverage.py            # fail on any gap
    python scripts/check_notebook_coverage.py --report   # print the map, never fail
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_DIR = ROOT / "notebooks"
sys.path.insert(0, str(ROOT / "src"))

from knowledge_graphs.core import discover  # noqa: E402


def notebook_code(path: Path) -> str:
    cells = json.loads(path.read_text(encoding="utf-8")).get("cells", [])
    return "\n".join("".join(cell.get("source", [])) for cell in cells if cell.get("cell_type") == "code")


def coverage() -> dict[str, list[str]]:
    """Map each variant name to the notebooks that demonstrate it."""

    code = {path.name: notebook_code(path) for path in sorted(NOTEBOOK_DIR.glob("*.ipynb"))}
    result: dict[str, list[str]] = {}
    for spec in discover().variants():
        patterns = [re.compile(rf"\b{re.escape(spec.factory.__name__)}\b"), re.compile(rf"['\"]{re.escape(spec.name)}['\"]")]
        result[spec.name] = [name for name, text in code.items() if any(p.search(text) for p in patterns)]
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--report", action="store_true", help="print which notebook shows each technique")
    args = parser.parse_args(argv)

    covered = coverage()
    missing = sorted(name for name, notebooks in covered.items() if not notebooks)
    if args.report:
        for name, notebooks in sorted(covered.items()):
            print(f"{name:42} {', '.join(notebooks) or '-'}")
    if missing and not args.report:
        print(f"{len(missing)} registered techniques are not demonstrated in any notebook:")
        for name in missing:
            print(f"  - {name}  (fix: use it in the notebook for its capability, then run `make notebook-check`)")
        return 1
    print(f"notebook-coverage: {len(covered) - len(missing)}/{len(covered)} techniques demonstrated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
