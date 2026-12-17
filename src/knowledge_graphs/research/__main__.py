"""``python -m knowledge_graphs.research [build|check|next]``

build  ingest every appendix in research/, classify, write catalog/generated and atlas/data
check  validate the taxonomy and the registry against it without writing anything
next   print the capabilities to implement next: those whose dependencies are implemented,
       in build order, each with the techniques it still lacks
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ..core.registry import discover
from .catalog import ROOT, build, build_backlog, registry_status
from .taxonomy import load_taxonomy, validate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m knowledge_graphs.research")
    parser.add_argument("command", choices=["build", "check", "next"], nargs="?", default="build")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--limit", type=int, default=10, help="how many capabilities `next` prints")
    args = parser.parse_args(argv)

    if args.command == "next":
        return print_next(args.root, args.limit)

    if args.command == "check":
        import yaml

        problems = validate(yaml.safe_load((args.root / "catalog" / "taxonomy.yaml").read_text()))
        for problem in problems:
            print(f"taxonomy: {problem}", file=sys.stderr)
        if problems:
            return 1
        taxonomy = load_taxonomy(args.root / "catalog" / "taxonomy.yaml")
        print(f"taxonomy ok: {len(taxonomy.capabilities)} capabilities, {len(taxonomy.techniques)} techniques")
        registry = discover()
        registry_problems = registry.check_against({c.id: [t.id for t in c.techniques] for c in taxonomy.capabilities})
        for problem in registry_problems:
            print(f"registry: {problem}", file=sys.stderr)
        if registry_problems:
            return 1
        print(f"registry ok: {len(registry.variants())} registered variants")
        return 0

    out = build(args.root)
    t = out["insights"]["totals"]
    diff = out["diff"]
    print(f"sources: {t['sources']:,}  classified: {t['classified_text'] + t['classified_topic']:,}  "
          f"unclassified: {t['unclassified']:,}")
    print("intake: baseline build" if diff["baseline"] else
          f"intake vs {diff['compared_with']}: {diff['new']:,} new, {diff['removed']:,} removed, "
          f"{diff['reclassified']:,} reclassified — see catalog/generated/intake_report.md")
    print(f"wrote {args.root / 'catalog' / 'generated'} and {args.root / 'atlas' / 'data'}")
    return 0


def print_next(root: Path, limit: int) -> int:
    """Print the unfinished capabilities whose dependencies are implemented, in build order.

    The ranking is the backlog ``make research`` writes, recomputed against the live registry,
    so a technique added since the last ``make research`` already counts.
    """
    insights_path = root / "catalog" / "generated" / "insights.json"
    if not insights_path.exists():
        print(f"{insights_path} is missing. Fix: run `make research` first", file=sys.stderr)
        return 1
    taxonomy = load_taxonomy(root / "catalog" / "taxonomy.yaml")
    insights = json.loads(insights_path.read_text(encoding="utf-8"))
    status = registry_status(taxonomy, discover())
    unfinished = [row for row in build_backlog(taxonomy, insights, status) if row["status"] != "implemented"]
    ready = [row for row in unfinished if row["ready"]]
    print(
        f"{len(ready)} of {len(unfinished)} unfinished capabilities are ready to work on "
        "(every capability they depend on is implemented). In build order:"
    )
    for row in ready[:limit]:
        done = set(status[row["capability"]]["techniques_done"])
        missing = [t.id for t in taxonomy.by_id[row["capability"]].techniques if t.id not in done]
        print(
            f"\n{row['build_order']:>3}. {row['capability']} ({row['name']}, layer {row['layer']}): "
            f"{row['techniques_done']} of {row['techniques_total']} techniques done, "
            f"{row['evidence']:,} research sources, priority {row['priority_score']}"
        )
        print(f"     still to implement: {', '.join(missing)}")
    blocked = [row for row in unfinished if not row["ready"]]
    if blocked:
        waiting_on = sorted({dep for row in blocked for dep in row["blocked_by"]})
        print(f"\n{len(blocked)} more are waiting on: {', '.join(waiting_on)}")
    print("\ndocs/implementation-pattern.md says how to add a technique; the atlas's build plan shows the same order.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
