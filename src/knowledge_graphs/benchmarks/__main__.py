"""``python -m knowledge_graphs.benchmarks run <id> [--dry-run] [--split dev|test]``, or ``compare <id> <before> <after>``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from knowledge_graphs.benchmarks.compare import NotComparable, write_comparison
from knowledge_graphs.benchmarks.report import RESULTS, write_indexes
from knowledge_graphs.benchmarks.runner import RunRefused, dry_run, run
from knowledge_graphs.benchmarks.spec import BENCHMARKS, load_spec
from knowledge_graphs.benchmarks.tasks import task_for
from knowledge_graphs.capabilities.benchmark_datasets import load_cards
from knowledge_graphs.capabilities.evaluation_metrics.statistics import BOOTSTRAP_RESAMPLES
from knowledge_graphs.runtime.gpu_watch import GpuCalculationLost
from knowledge_graphs.runtime.logs import add_logging_arguments, configure_logging_from_args


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m knowledge_graphs.benchmarks", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="list the committed benchmark specs")
    runner = commands.add_parser("run", help="run one benchmark spec")
    runner.add_argument("benchmark", help="the spec's id: benchmarks/<id>/spec.yaml")
    runner.add_argument("--dry-run", action="store_true", help="check data, techniques and models; run nothing")
    runner.add_argument("--split", choices=["dev", "test"], default="dev",
                        help="dev for piloting and tuning; test once per spec version (default: dev)")
    runner.add_argument("--iterations", type=int, default=BOOTSTRAP_RESAMPLES,
                        help=f"bootstrap and permutation resamples (default: {BOOTSTRAP_RESAMPLES:,})")
    add_logging_arguments(runner)
    comparer = commands.add_parser("compare", help="compare each technique with itself in an earlier run on the same items")
    comparer.add_argument("benchmark", help="the spec's id")
    comparer.add_argument("before", help="folder name of the earlier run, such as 2026-12-22_dev")
    comparer.add_argument("after", help="folder name of the later run; changes.md is written there")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path.cwd()
    if args.command == "list":
        for path in sorted((root / BENCHMARKS).glob("*/spec.yaml")):
            spec = load_spec(root, path.parent.name)
            print(f"{spec.id} v{spec.version}: {spec.question}")
        return 0
    spec = load_spec(root, args.benchmark)
    if args.command == "compare":
        before, after = (root / RESULTS / spec.id / name for name in (args.before, args.after))
        try:
            out = write_comparison(before, after, spec, task_for(spec.task).measure)
        except (NotComparable, OSError) as exc:
            print(f"not compared: {exc}", file=sys.stderr)
            return 1
        write_indexes(root)
        print(out.read_text(encoding="utf-8"))
        return 0
    configure_logging_from_args(args)
    if args.dry_run:
        check = dry_run(spec, root)
        for technique in check.techniques:
            models = ", ".join(f"{repo}@{revision[:10]}" for repo, revision in technique.models.items()) or "no model"
            print(f"{'ok  ' if not technique.problems else 'FAIL'} {technique.name}: {models}")
        for wanted in spec.data:
            card = load_cards(root).get((wanted.id, wanted.version))
            if card is not None:
                print(f"data {card.id} v{card.version}: dev {card.split.development}, test {card.split.test}")
        for problem in check.all_problems():
            print(f"problem: {problem}", file=sys.stderr)
        print(f"dry-run-{'ok' if check.ok else 'failed'}: {spec.id} v{spec.version}")
        return 0 if check.ok else 1
    try:
        out = run(spec, args.split, root, iterations=args.iterations)
    except RunRefused as exc:
        print(f"run refused:\n{exc}", file=sys.stderr)
        return 1
    except GpuCalculationLost as exc:
        print(f"run stopped: {exc}", file=sys.stderr)
        return 1
    print(f"benchmark-ok: {spec.id} v{spec.version} {args.split} -> {out.relative_to(root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
