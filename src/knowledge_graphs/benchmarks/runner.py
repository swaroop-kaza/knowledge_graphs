"""Run a benchmark spec: check everything first, run every technique on the same items, analyse, write.

Results go to ``reports/benchmarks/<id>/<date>_<split>/``: ``run.json`` (the run
record), ``spec.yaml`` (the spec as run; its hash is in ``run.json``),
``items.jsonl`` (every item's predictions and counts, so any statistic can be
recomputed), ``results.json`` (estimates, intervals, comparisons and the
decision), ``report.md`` and, for a test run, ``conclusion.md``. Item text is
not written, so a report never redistributes a dataset.
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Literal, cast

import yaml

from knowledge_graphs.benchmarks.analysis import Analysis, analyse
from knowledge_graphs.benchmarks.record import git_state, machine, package_versions, peak_memory_mb
from knowledge_graphs.benchmarks.spec import BenchmarkSpec, spec_path
from knowledge_graphs.benchmarks.tasks import TechniqueCheck, build_span_predictor, check_technique
from knowledge_graphs.capabilities.benchmark_datasets import (
    DatasetCard,
    SpanItem,
    dataset_problems,
    load_cards,
    load_split,
)
from knowledge_graphs.capabilities.evaluation_metrics.accuracy_metrics import (
    SPAN_COUNT_COLUMNS,
    SPAN_STATISTICS,
    TypedSpan,
    span_match_counts,
)
from knowledge_graphs.capabilities.evaluation_metrics.statistics import BOOTSTRAP_RESAMPLES
from knowledge_graphs.runtime.logs import step

RESULTS = Path("reports/benchmarks")
WARM_UP_TEXT = "Ada Lovelace worked in London ."
Split = Literal["dev", "test"]
log = logging.getLogger("knowledge_graphs.benchmarks")


class RunRefused(RuntimeError):
    """A check failed before any technique ran; the message lists each problem and its fix."""


@dataclass
class DryRun:
    spec: BenchmarkSpec
    card: DatasetCard | None
    techniques: list[TechniqueCheck] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems and all(not check.problems for check in self.techniques)

    def all_problems(self) -> list[str]:
        return [*self.problems, *(f"{c.name}: {problem}" for c in self.techniques for problem in c.problems)]


def dry_run(spec: BenchmarkSpec, root: Path) -> DryRun:
    """Every dataset file present with its recorded digest, every technique registered, every model cached."""

    card = load_cards(root).get(spec.dataset.id)
    check = DryRun(spec, card)
    if card is None:
        check.problems.append(f"no dataset card {spec.dataset.id!r} in benchmarks/datasets.yaml")
    elif card.version != spec.dataset.version:
        check.problems.append(f"the spec wants {card.id} version {spec.dataset.version}; the card is {card.version}")
    else:
        check.problems += [f"{p.path} {p.problem}. Fix: `{p.fix}`" for p in dataset_problems(card, root)]
    if spec.metric not in SPAN_STATISTICS:
        check.problems.append(f"unknown metric {spec.metric!r}; one of {sorted(SPAN_STATISTICS)}")
    for entry in spec.techniques:
        if not entry.labels:
            check.problems.append(f"{entry.name}: no label map, so none of its output would be scored")
    check.techniques = [check_technique(entry.name, spec.task) for entry in spec.techniques]
    return check


def run(
    spec: BenchmarkSpec,
    split: Split,
    root: Path,
    *,
    iterations: int = BOOTSTRAP_RESAMPLES,
    predictor_factory: Callable[[str, Mapping[str, Any]], Callable[[str], list[TypedSpan]]] = build_span_predictor,
) -> Path:
    """Run ``spec`` on ``split`` and return the folder its results were written to."""

    check = dry_run(spec, root)
    if not check.ok or check.card is None:
        raise RunRefused("\n".join(check.all_problems()))
    if split == "test" and (earlier := earlier_test_runs(spec, root)):
        raise RunRefused(
            f"{spec.id} version {spec.version} already used its test split ({earlier[0]}). "
            f"Fix: change the spec and raise its version before testing again"
        )
    items = list(load_split(check.card, split, root))
    if not all(isinstance(item, SpanItem) for item in items):
        raise RunRefused(f"the {check.card.reader} reader does not produce span items, which {spec.task} needs")
    started = time.perf_counter()
    span_items = cast(list[SpanItem], items)
    outputs = {entry.name: _run_technique(entry.name, entry.config, entry.labels, span_items, predictor_factory)
               for entry in spec.techniques}
    seconds = round(time.perf_counter() - started, 3)
    with step(log, "analyse", benchmark=spec.id, iterations=iterations):
        analysis = analyse(spec, {name: output["rows"] for name, output in outputs.items()}, iterations=iterations)
    record = {
        "benchmark": spec.id,
        "spec_version": spec.version,
        "spec_sha256": spec.sha256,
        "spec_path": spec_path(Path(), spec.id).as_posix(),
        "split": split,
        "dataset": {
            "id": check.card.id,
            "version": check.card.version,
            "files": {key: file.model_dump() for key, file in check.card.files.items()},
            "split": check.card.split.model_dump(),
            "items": len(items),
        },
        "models": {c.name: c.models for c in check.techniques},
        "techniques": {name: {key: value for key, value in output.items() if key not in ("rows", "items")}
                       for name, output in outputs.items()},
        "seeds": {"split": check.card.split.seed, "bootstrap": analysis.seed},
        "bootstrap_iterations": iterations,
        "git": git_state(),
        "machine": machine(),
        "packages": package_versions(),
        "wall_seconds": seconds,
        "peak_memory_mb": peak_memory_mb(),
        "run_date": date.today().isoformat(),
    }
    out = _results_folder(root, spec, split)
    _write(out, spec, record, span_items, outputs, analysis)
    write_indexes(root)
    return out


def write_indexes(root: Path) -> None:
    """``reports/benchmarks/README.md`` and a ``README.md`` per benchmark, listing every run by date."""

    base = root / RESULTS
    summary = []
    for bench in sorted(path for path in base.iterdir() if path.is_dir()):
        rows, latest_test = [], "no test run yet"
        for record_path in sorted(bench.glob("*/run.json")):
            record = json.loads(record_path.read_text(encoding="utf-8"))
            decision = json.loads((record_path.parent / "results.json").read_text(encoding="utf-8"))["decision"]
            folder = record_path.parent.name
            files = f"[report]({folder}/report.md)"
            if (record_path.parent / "conclusion.md").exists():
                files += f" · [conclusion]({folder}/conclusion.md)"
            if record["split"] == "test":
                latest_test = f"v{record['spec_version']}: {decision['statement']}"
            rows.append(f"| {folder} | v{record['spec_version']} | {record['split']} | {record['dataset']['items']} | "
                        f"{decision['statement']} | {files} |")
        (bench / "README.md").write_text("\n".join([
            f"# 🏁 Benchmark runs: {bench.name}",
            "",
            f"Written by `make bench BENCH={bench.name}`, one row per run, by date. The spec is "
            f"[benchmarks/{bench.name}/spec.yaml](../../../benchmarks/{bench.name}/spec.yaml), and "
            "[benchmarks.md](../../../docs/benchmarks.md) explains how a run becomes a conclusion.",
            "",
            "| Run | Spec | Split | Items | Decision | Files |",
            "|---|---|---|---|---|---|",
            *rows,
            "",
        ]), encoding="utf-8")
        summary.append(f"| [{bench.name}]({bench.name}/README.md) | {len(rows)} | {latest_test} |")
    (base / "README.md").write_text("\n".join([
        "# 🏁 Benchmark runs",
        "",
        "Written by `make bench`. Each benchmark lists its runs; a conclusion comes only from a test run.",
        "",
        "| Benchmark | Runs | Latest test decision |",
        "|---|---|---|",
        *summary,
        "",
    ]), encoding="utf-8")


def earlier_test_runs(spec: BenchmarkSpec, root: Path) -> list[str]:
    """Folders holding a test run of this spec version."""

    found = []
    for path in sorted((root / RESULTS / spec.id).glob("*/run.json")):
        earlier = json.loads(path.read_text(encoding="utf-8"))
        if earlier.get("split") == "test" and earlier.get("spec_version") == spec.version:
            found.append(path.parent.relative_to(root).as_posix())
    return found


def _run_technique(
    name: str,
    config: Mapping[str, Any],
    labels: Mapping[str, str],
    items: list[SpanItem],
    predictor_factory: Callable[[str, Mapping[str, Any]], Callable[[str], list[TypedSpan]]],
) -> dict[str, Any]:
    gold_type = {key.casefold(): value for key, value in labels.items()}
    with step(log, f"load {name}"):
        load_started = time.perf_counter()
        predict = predictor_factory(name, config)
        predict(WARM_UP_TEXT)  # loads the model, so the first item's time is not the load time
        load_seconds = round(time.perf_counter() - load_started, 3)
    per_item: list[dict[str, Any]] = []
    with step(log, f"run {name}", items=len(items)) as running:
        started = time.perf_counter()
        for item in items:
            item_started = time.perf_counter()
            error = None
            try:
                predicted = sorted({(start, end, gold_type[kind.casefold()])
                                    for start, end, kind in predict(item.text) if kind.casefold() in gold_type})
            except Exception as exc:  # noqa: BLE001 - a failure scores zero and is counted, never dropped
                predicted, error = [], f"{type(exc).__name__}: {exc}"
            per_item.append({
                "predicted": predicted,
                "counts": list(span_match_counts(predicted, item.gold)),
                "seconds": round(time.perf_counter() - item_started, 5),
                "error": error,
            })
        seconds = time.perf_counter() - started
        failures = sum(1 for result in per_item if result["error"])
        running["failures"] = failures
    tokens = sum(len(item.text.split()) for item in items)
    return {
        "rows": [result["counts"] for result in per_item],
        "items": per_item,
        "config": dict(config),
        "labels": dict(labels),
        "load_seconds": load_seconds,
        "seconds": round(seconds, 3),
        "seconds_per_1k_tokens": round(1000 * seconds / tokens, 4) if tokens else None,
        "failures": failures,
    }


def _results_folder(root: Path, spec: BenchmarkSpec, split: Split) -> Path:
    base = root / RESULTS / spec.id / f"{date.today().isoformat()}_{split}"
    out, n = base, 1
    while out.exists():
        n += 1
        out = base.with_name(f"{base.name}_{n}")
    out.mkdir(parents=True)
    return out


def _write(
    out: Path,
    spec: BenchmarkSpec,
    record: dict[str, Any],
    items: list[SpanItem],
    outputs: dict[str, dict[str, Any]],
    analysis: Analysis,
) -> None:
    (out / "run.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    (out / "spec.yaml").write_text(yaml.safe_dump(spec.model_dump(mode="json"), sort_keys=False), encoding="utf-8")
    with (out / "items.jsonl").open("w", encoding="utf-8") as handle:
        for index, item in enumerate(items):
            line = {
                "item_id": item.item_id,
                "gold": [list(span) for span in item.gold],
                "count_columns": list(SPAN_COUNT_COLUMNS),
                "techniques": {name: output["items"][index] for name, output in outputs.items()},
            }
            handle.write(json.dumps(line) + "\n")
    (out / "results.json").write_text(json.dumps(analysis.as_dict(), indent=2) + "\n", encoding="utf-8")
    (out / "report.md").write_text(_report(spec, record, analysis), encoding="utf-8")
    if record["split"] == "test":
        (out / "conclusion.md").write_text(_conclusion(spec, record, analysis), encoding="utf-8")


def _pct(value: float) -> str:
    return f"{100 * value:.1f}"


def _range_text(interval: tuple[float, float] | list[float]) -> str:
    return f"[{_pct(interval[0])}, {_pct(interval[1])}]"


def _report(spec: BenchmarkSpec, record: dict[str, Any], analysis: Analysis) -> str:
    dataset = record["dataset"]
    lines = [
        f"# {spec.id} v{spec.version}: {record['split']} run of {record['run_date']}",
        "",
        spec.question,
        "",
        f"Data: {dataset['id']} v{dataset['version']}, {record['split']} split, {dataset['items']} items "
        f"(unit: {spec.unit}). Metric: {spec.metric}, in points, with 95% bootstrap intervals "
        f"({analysis.iterations:,} resamples). Margin ±{_pct(spec.margin)} points; α = {spec.alpha} after Holm.",
        "",
        "| Technique | " + spec.metric + " | 95% interval | Precision | Recall | Partial F1 | Failures | "
        "s per 1k tokens | Model |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for result in analysis.techniques:
        run = record["techniques"][result.name]
        models = ", ".join(f"`{repo}@{rev[:10]}`" for repo, rev in record["models"][result.name].items()) or "none"
        control = " (control)" if result.name == spec.control else ""
        lines.append(
            f"| `{result.name}`{control} | {_pct(result.estimate)} | {_range_text(result.ci95)} | "
            f"{_pct(result.scores['span_precision'])} | {_pct(result.scores['span_recall'])} | "
            f"{_pct(result.scores['partial_span_f1'])} | {run['failures']} | {run['seconds_per_1k_tokens']} | {models} |"
        )
    lines += ["", "| Comparison (a − b) | Difference | 95% interval | p | p after Holm | Significant | Equivalent |",
              "|---|---|---|---|---|---|---|"]
    for comparison in analysis.comparisons:
        paired = comparison.paired
        lines.append(
            f"| `{paired.a}` − `{paired.b}` | {_pct(paired.difference)} | {_range_text(paired.ci95)} | "
            f"{paired.p_value:.4f} | {comparison.p_holm:.4f} | {'yes' if comparison.significant else 'no'} | "
            f"{'yes' if comparison.equivalent else 'no'} |"
        )
    git = record["git"]
    lines += [
        "",
        f"**Decision ({analysis.decision.outcome}).** {analysis.decision.statement}.",
        "",
        f"Rule: {spec.decision_rule}",
        "",
        f"Run on {record['machine']['chip']} with {record['machine']['memory_gb']} GB, Python "
        f"{record['machine']['python']}, commit `{git['commit'][:12]}`"
        f"{' with uncommitted changes' if git['dirty'] else ''}; {record['wall_seconds']} s in all, "
        f"peak memory {record['peak_memory_mb']} MB. `run.json` has the full record.",
    ]
    if spec.limits:
        lines += ["", "Limits:", "", *(f"- {limit}" for limit in spec.limits)]
    return "\n".join(lines) + "\n"


def _conclusion(spec: BenchmarkSpec, record: dict[str, Any], analysis: Analysis) -> str:
    decision = analysis.decision
    best = {result.name: result for result in analysis.techniques}
    evidence = [
        f"- `{name}`: {spec.metric} {_pct(result.estimate)} {_range_text(result.ci95)}"
        for name, result in best.items()
    ]
    return "\n".join([
        f"# Conclusion: {spec.id} v{spec.version}",
        "",
        f"**Claim.** {decision.statement}.",
        "",
        f"**Scope.** {record['dataset']['id']} v{record['dataset']['version']} test split, "
        f"{record['dataset']['items']} {spec.unit}s; the models and revisions in `run.json`; "
        f"{record['machine']['chip']}.",
        "",
        "**Evidence.**",
        "",
        *evidence,
        "",
        "The paired differences, their intervals and the Holm-adjusted p-values are in `report.md`.",
        "",
        "**Limits.**",
        "",
        *(f"- {limit}" for limit in spec.limits or ["none stated in the spec"]),
        "",
        "**What would overturn it.** A test run of a newer spec version (other data, other text, tuned settings) "
        + "that reaches a different decision.",
        "",
    ])


__all__ = ["RESULTS", "DryRun", "RunRefused", "dry_run", "earlier_test_runs", "run", "write_indexes"]
