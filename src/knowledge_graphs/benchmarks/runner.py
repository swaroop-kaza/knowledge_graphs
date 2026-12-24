"""Run a benchmark spec: check everything first, run every technique on the same items, analyse, write.

The kind of benchmark (``spec.task``) decides what an item is, how a technique is
called and which rows are scored; this module only orchestrates. What is written, and
where, is in :mod:`~knowledge_graphs.benchmarks.report`.
"""

from __future__ import annotations

import gc
import logging
import subprocess
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from knowledge_graphs.benchmarks.analysis import SEED, analyse
from knowledge_graphs.benchmarks.record import git_state, machine, package_versions, peak_memory_mb
from knowledge_graphs.benchmarks.report import (
    earlier_test_runs,
    new_folder,
    write_indexes,
    write_run,
)
from knowledge_graphs.benchmarks.spec import BenchmarkSpec, TechniqueEntry, spec_path
from knowledge_graphs.benchmarks.tasks import BenchmarkTask, Group, Scored, TechniqueCheck, task_for
from knowledge_graphs.benchmarks.tasks.base import Split
from knowledge_graphs.capabilities.benchmark_datasets import load_cards
from knowledge_graphs.capabilities.evaluation_metrics.statistics import BOOTSTRAP_RESAMPLES
from knowledge_graphs.runtime.gpu_watch import gpu_watch
from knowledge_graphs.runtime.logs import step

log = logging.getLogger("knowledge_graphs.benchmarks")


class RunRefused(RuntimeError):
    """A check failed before any technique ran; the message lists each problem and its fix."""


@dataclass
class DryRun:
    spec: BenchmarkSpec
    techniques: list[TechniqueCheck] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems and all(not check.problems for check in self.techniques)

    def all_problems(self) -> list[str]:
        return [*self.problems, *(f"{c.name}: {problem}" for c in self.techniques for problem in c.problems)]


def dry_run(spec: BenchmarkSpec, root: Path, *, task: BenchmarkTask | None = None) -> DryRun:
    """Every dataset file present with its recorded digest, every technique registered, every model cached."""

    task = task or task_for(spec.task)
    check = DryRun(spec, problems=task.problems(spec, root))
    names = [spec.metric, *([spec.limit.statistic] if spec.limit else [])]
    check.problems += [f"unknown metric {name!r}; one of {sorted(task.measure.statistics)}"
                       for name in names if name not in task.measure.statistics]
    check.techniques = [task.check(entry) for entry in spec.techniques]
    return check


def run(
    spec: BenchmarkSpec,
    split: Split,
    root: Path,
    *,
    iterations: int = BOOTSTRAP_RESAMPLES,
    task: BenchmarkTask | None = None,
) -> Path:
    """Run ``spec`` on ``split`` and return the folder its results were written to.

    A run in which the graphics chip left out a calculation is stopped, and nothing of it is recorded.
    """

    task = task or task_for(spec.task)
    check = dry_run(spec, root, task=task)
    problems = check.all_problems()
    if split == "test":
        problems += _not_ready_for_the_test_split(spec, root)
    if problems:
        raise RunRefused("\n".join(problems))

    groups = task.groups(spec, split, root)
    known = {group.name for group in groups}
    for entry in spec.techniques:
        if unknown := set(entry.groups or ()) - known:
            raise RunRefused(f"{entry.name}: no group called {', '.join(sorted(unknown))}; there are: {', '.join(sorted(known))}")
    started = time.perf_counter()
    techniques: dict[str, dict[str, Any]] = {}
    scored: dict[str, dict[str, list[Scored]]] = {group.name: {} for group in groups}
    with gpu_watch() as check_gpu:
        for entry in spec.techniques:
            techniques[entry.name], results = _run_technique(task, entry, spec, groups, check_gpu)
            for name, items in results.items():
                scored[name][entry.name] = items
    seconds = round(time.perf_counter() - started, 3)

    analyses = []
    with step(log, "analyse", benchmark=spec.id, iterations=iterations):
        for group in groups:
            rows = {name: [item.row for item in items] for name, items in scored[group.name].items()}
            analyses.append(analyse(spec, task.measure, rows, group=group.name, iterations=iterations))
    cards = load_cards(root) if spec.data else {}
    record = {
        "benchmark": spec.id,
        "spec_version": spec.version,
        "spec_sha256": spec.sha256,
        "spec_path": spec_path(Path(), spec.id).as_posix(),
        "split": split,
        "datasets": [
            {
                "id": card.id,
                "version": card.version,
                "files": {key: file.model_dump() for key, file in card.files.items()},
                "split": card.split.model_dump(),
            }
            for card in (cards[wanted.id, wanted.version] for wanted in spec.data)
        ],
        "groups": [{"name": group.name, "items": len(group.items), "source": group.source} for group in groups],
        "models": {c.name: c.models for c in check.techniques},
        "techniques": techniques,
        "cost_label": task.cost_label,
        "seeds": {"bootstrap": SEED},
        "bootstrap_iterations": iterations,
        "git": git_state(),
        "machine": machine(),
        "packages": package_versions(),
        "wall_seconds": seconds,
        "peak_memory_mb": peak_memory_mb(),
        "run_date": date.today().isoformat(),
    }
    out = new_folder(root, spec, split)
    write_run(out, spec, task, record, groups, scored, analyses)
    write_indexes(root)
    return out


def _not_ready_for_the_test_split(spec: BenchmarkSpec, root: Path) -> list[str]:
    """The two written rules about test runs: once per spec version, and the spec is committed first."""

    problems = []
    if earlier := earlier_test_runs(spec, root):
        problems.append(f"{spec.id} version {spec.version} already used its test split ({earlier[0]}). "
                        f"Fix: change the spec and raise its version before testing again")
    path = spec_path(Path(), spec.id).as_posix()
    status = subprocess.run(["git", "status", "--porcelain", "--", path], cwd=root, capture_output=True, text=True)
    if status.returncode == 0 and status.stdout.strip():
        problems.append(f"{path} is not committed as it stands, so nobody could check that it was written before the "
                        f"test run. Fix: commit it, then run the test split")
    return problems


def _run_technique(
    task: BenchmarkTask, entry: TechniqueEntry, spec: BenchmarkSpec, groups: Sequence[Group], check_gpu: Callable[[], None]
) -> tuple[dict[str, Any], dict[str, list[Scored]]]:
    timing: dict[str, Any] = {}
    results: dict[str, list[Scored]] = {}
    load_started = time.perf_counter()
    with task.open(entry, spec) as answer:
        load_seconds = round(time.perf_counter() - load_started, 3)
        check_gpu()
        for group in groups:
            if entry.groups is not None and group.name not in entry.groups:
                continue
            with step(log, f"{entry.name}: {group.name}", items=len(group.items)) as running:
                started = time.perf_counter()
                items = answer(group)
                seconds = time.perf_counter() - started
                if len(items) != len(group.items):
                    raise ValueError(f"{task.name} returned {len(items)} results for {len(group.items)} items")
                failures = sum(1 for item in items if item.error)
                running["failures"] = failures
            check_gpu()
            results[group.name] = items
            timing[group.name] = {"seconds": round(seconds, 3), "cost": round(task.cost(group, seconds), 4),
                                  "failures": failures}
    del answer
    gc.collect()  # a model must not stay in memory while the next one is timed
    return {"variant": entry.registered, "config": entry.config, "labels": entry.labels,
            "load_seconds": load_seconds, "groups": timing}, results


__all__ = ["DryRun", "RunRefused", "dry_run", "run"]
