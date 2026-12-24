"""What a run leaves behind, in ``reports/benchmarks/<id>/<date>_<split>/``.

``run.json`` is the run record, ``spec.yaml`` the spec as run (its hash is in ``run.json``),
``items.jsonl`` every item's row and output, so any statistic can be recomputed,
``results.json`` the estimates, intervals, comparisons and decisions, and ``report.md``
and, for a test run, ``conclusion.md`` say it in words. Item text is not written, so a
report never redistributes a dataset.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path
from typing import Any

import yaml

from knowledge_graphs.benchmarks.analysis import Analysis, TechniqueResult
from knowledge_graphs.benchmarks.spec import BenchmarkSpec
from knowledge_graphs.benchmarks.tasks import BenchmarkTask, Group, Scored
from knowledge_graphs.capabilities.evaluation_metrics.statistics import Measure

RESULTS = Path("reports/benchmarks")


def new_folder(root: Path, spec: BenchmarkSpec, split: str) -> Path:
    base = root / RESULTS / spec.id / f"{date.today().isoformat()}_{split}"
    out, n = base, 1
    while out.exists():
        n += 1
        out = base.with_name(f"{base.name}_{n}")
    out.mkdir(parents=True)
    return out


def earlier_test_runs(spec: BenchmarkSpec, root: Path) -> list[str]:
    """Folders holding a test run of this spec version."""

    found = []
    for path in sorted((root / RESULTS / spec.id).glob("*/run.json")):
        earlier = json.loads(path.read_text(encoding="utf-8"))
        if earlier.get("split") == "test" and earlier.get("spec_version") == spec.version:
            found.append(path.parent.relative_to(root).as_posix())
    return found


def valid_test_runs(benchmark: Path) -> list[Path]:
    """The folders of a benchmark's test runs, oldest first, without those that measured wrongly."""

    return [run.parent for run in sorted(benchmark.glob("*/run.json"))
            if json.loads(run.read_text(encoding="utf-8")).get("split") == "test" and not why_not_valid(run.parent)]


def read_results(folder: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """A run's record, and its results per group with each technique's ``cost``.

    Runs from before benchmarks had groups are one unnamed group.
    """

    record = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    results = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    if "groups" not in results:
        dataset = record["dataset"]
        record["cost_label"] = "s per 1k tokens"
        record["groups"] = [{"name": dataset["id"], "items": dataset["items"],
                             "source": f"{dataset['id']} v{dataset['version']}"}]
        for run in record["techniques"].values():
            run["groups"] = {dataset["id"]: {"cost": run["seconds_per_1k_tokens"]}}
        results = {"groups": [{"group": dataset["id"], "unit": "points", "lower_is_better": False, **results}]}
    about = {group["name"]: group for group in record["groups"]}
    groups = [{**group, "items": about[group["group"]]["items"], "source": about[group["group"]]["source"],
               "techniques": [{**technique, "cost": record["techniques"][technique["name"]]["groups"][group["group"]]["cost"]}
                              for technique in group["techniques"]]}
              for group in results["groups"]]
    return record, groups


def write_run(
    out: Path,
    spec: BenchmarkSpec,
    task: BenchmarkTask,
    record: Mapping[str, Any],
    groups: Sequence[Group],
    scored: Mapping[str, Mapping[str, Sequence[Scored]]],
    analyses: Sequence[Analysis],
) -> None:
    (out / "run.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    (out / "spec.yaml").write_text(yaml.safe_dump(spec.model_dump(mode="json", exclude_none=True), sort_keys=False),
                                   encoding="utf-8")
    with (out / "items.jsonl").open("w", encoding="utf-8") as handle:
        for group in groups:
            for index, item in enumerate(group.items):
                handle.write(json.dumps({
                    "group": group.name,
                    **task.item_record(item),
                    "columns": list(task.measure.columns),
                    "techniques": {name: {"row": list(items[index].row), **items[index].record, "error": items[index].error}
                                   for name, items in scored[group.name].items()},
                }) + "\n")
    (out / "results.json").write_text(json.dumps({"groups": [analysis.as_dict() for analysis in analyses]}, indent=2) + "\n",
                                      encoding="utf-8")
    (out / "report.md").write_text(_report(spec, task, record, analyses), encoding="utf-8")
    if record["split"] == "test":
        (out / "conclusion.md").write_text(_conclusion(spec, task.measure, record, analyses), encoding="utf-8")


# ---------------------------------------------------------------- numbers in words


def shown(value: float, unit: str) -> str:
    """A statistic as people read it: a share as points, a time in milliseconds."""

    if unit == "points":
        return f"{100 * value:.1f}"
    ms = 10**value if unit == "log10 ms" else value
    return f"{ms:.3g}" if ms < 100 else f"{ms:,.0f}"


def shown_range(interval: Sequence[float], unit: str) -> str:
    return f"[{shown(interval[0], unit)}, {shown(interval[1], unit)}]"


def shown_difference(value: float, unit: str) -> str:
    """A difference in points or milliseconds; between logarithms it is a ratio."""

    return f"×{10**value:.2f}" if unit == "log10 ms" else shown(value, unit)


def signed_difference(value: float, unit: str) -> str:
    """How far one is from another: +3.4 points, or for times ÷19 (a 19th of the time) and ×19 (19 times as long)."""

    if unit == "log10 ms":
        factor = _factor(abs(value))
        return f"{'÷' if value < 0 and factor != '1.00' else '×'}{factor}"
    text = shown(abs(value), unit)
    return text if not text.strip("0.") else f"{'+' if value > 0 else '−'}{text}"


def _factor(logarithm: float) -> str:
    factor = 10**logarithm
    return f"{factor:.2f}" if factor < 2 else f"{factor:.1f}" if factor < 10 else f"{factor:,.0f}"


def title(statistic: str) -> str:
    words = statistic.replace("_", " ").replace("f1", "F1").replace("b3", "B³").replace(" ms", " time, ms")
    return words[:1].upper() + words[1:]


def plural(unit: str) -> str:
    return f"{unit[:-1]}ies" if unit.endswith("y") else f"{unit}s"


# ---------------------------------------------------------------- techniques against each other

BETTER, WORSE, SAME, OPEN = "🟢", "🔴", "⚪", "🟡"


def mark(difference: float, *, significant: bool, equivalent: bool = False, lower_is_better: bool = False) -> str:
    """The colour of a difference. One that is significant counts, however small; the number beside it says how small."""

    if significant:
        return BETTER if (difference < 0) == lower_is_better else WORSE
    return SAME if equivalent else OPEN


def head_to_head(group: Mapping[str, Any], margin: str) -> list[str]:
    """Every technique against every other, from a group of ``results.json``: a grid to read, then the tests folded away."""

    unit, lower, comparisons = group["unit"], group["lower_is_better"], group["comparisons"]
    ranked = sorted(group["techniques"], key=lambda technique: technique["estimate"], reverse=not lower)
    names = [technique["name"] for technique in ranked]
    place = {name: number for number, name in enumerate(names, start=1)}
    cells = {}
    for test in comparisons:
        for row, column, difference in ((test["a"], test["b"], test["difference"]), (test["b"], test["a"], -test["difference"])):
            colour = mark(difference, significant=test["significant"], equivalent=test["equivalent"], lower_is_better=lower)
            cells[row, column] = f"{colour}\u00a0{signed_difference(difference, unit)}"
    # When only the control was compared with the others, it is the only column.
    against = [name for name in names if all((other, name) in cells for other in names if other != name)]
    times = unit == "log10 ms"
    means = " ÷19 is a 19th of the time, ×19 is 19 times as long." if times else ""
    lines = [
        f"**Head to head,** best first. Read along a row: how that technique does against number {place[against[0]]}"
        f"{', number ' + str(place[against[1]]) + ' and so on' if len(against) > 1 else ''}, in "
        f"{'time' if times else unit + ' of ' + title(group['metric'])}.{means}",
        "",
        f"{BETTER} better · {WORSE} worse · {SAME} no real difference (inside {margin}) · {OPEN} too close to call",
        "",
        "| # | Technique | " + " | ".join([title(group["metric"]), *(f"vs\u00a0{place[name]}" for name in against)]) + " |",
        "|---:|---|---:|" + "---|" * len(against),
        *("| " + " | ".join([str(place[technique["name"]]),
                             f"`{technique['name']}`" + ("" if technique.get("within_limit", True) else " ✗"),
                             shown(technique["estimate"], unit),
                             *(cells.get((technique["name"], name), "–") for name in against)]) + " |" for technique in ranked),
        "",
        f"<details><summary>The tests behind it: {len(comparisons)} paired comparisons with their intervals and p-values</summary>",
        "",
        f"| {'Faster' if times else 'Better'} | Than | By | 95% interval | p after Holm | Verdict |",
        "|---|---|---:|---|---:|---|",
    ]
    for test in sorted(comparisons, key=lambda test: sorted((place[test["a"]], place[test["b"]]))):
        first, second = sorted((test["a"], test["b"]), key=place.__getitem__)
        # Turned so that the leading technique comes first and a positive number means "better".
        turn = (1 if first == test["a"] else -1) * (-1 if lower else 1)
        by, low, high = (f"{_factor(turn * value)}×" if times else shown(turn * value, unit).replace("-", "−")
                         for value in (test["difference"], *test["ci95"]))
        if turn < 0:
            low, high = high, low
        verdict = {BETTER: "better", WORSE: "worse", SAME: "no real difference", OPEN: "too close to call"}
        colour = mark(turn * test["difference"], significant=test["significant"], equivalent=test["equivalent"])
        small = ", but inside the margin" if test["significant"] and test["equivalent"] else ""
        lines.append(f"| `{first}` | `{second}` | {by} | [{low}, {high}] | {test['p_holm']:.4f} | {colour} {verdict[colour]}{small} |")
    return [*lines, "", "</details>"]


# ---------------------------------------------------------------- the pages


def _tables(spec: BenchmarkSpec, task: BenchmarkTask, record: Mapping[str, Any], analysis: Analysis) -> list[str]:
    measure, unit = task.measure, task.measure.unit(spec.metric)
    limit = [f"95% interval of {title(spec.limit.statistic).lower()}"] if spec.limit else []
    header = ["Technique", title(spec.metric), "95% interval", *map(title, task.shown), *limit, "Failures",
              record["cost_label"].capitalize()]

    def line(result: TechniqueResult) -> str:
        run = record["techniques"][result.name]["groups"][analysis.group]
        control = " (control)" if result.name == spec.control else ""
        cells = [f"`{result.name}`{control}", shown(result.estimate, unit), shown_range(result.ci95, unit),
                 *(shown(result.scores[name], measure.unit(name)) for name in task.shown)]
        if spec.limit and result.limit_ci95:
            cells.append(shown_range(result.limit_ci95, measure.unit(spec.limit.statistic))
                         + ("" if result.within_limit else " ✗"))
        return "| " + " | ".join([*cells, str(run["failures"]), f"{run['cost']:.3g}"]) + " |"

    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header), *map(line, analysis.techniques)]
    if analysis.comparisons:
        lines += ["", *head_to_head(analysis.as_dict(), _margin(spec.margin, unit))]
    return [*lines, "", f"**Decision ({analysis.decision.outcome.replace('_', ' ')}).** {analysis.decision.statement}."]


def _report(spec: BenchmarkSpec, task: BenchmarkTask, record: Mapping[str, Any], analyses: Sequence[Analysis]) -> str:
    unit = task.measure.unit(spec.metric)
    git, where = record["git"], record["machine"]
    direction = "lower is better" if spec.metric in task.measure.lower_is_better else "higher is better"
    lines = [
        f"# {spec.id} v{spec.version}: {record['split']} run of {record['run_date']}",
        "",
        spec.question,
        "",
        f"Metric: {title(spec.metric)}, {direction}, with 95% intervals ({record['bootstrap_iterations']:,} resamples of one "
        f"{spec.unit}). Margin {_margin(spec.margin, unit)}; α = {spec.alpha} after Holm, within each group.",
    ]
    if spec.limit:
        lines += ["", f"Only a technique whose whole interval of {title(spec.limit.statistic).lower()} is below "
                      f"{shown(spec.limit.below, task.measure.unit(spec.limit.statistic))} "
                      f"{task.measure.unit(spec.limit.statistic)} can be named; ✗ marks the others."]
    about = {group["name"]: group for group in record["groups"]}
    for analysis in analyses:
        group = about[analysis.group]
        lines += ["", f"## {analysis.group}", "",
                  f"{group['items']:,} {plural(spec.unit)} from {group['source']}, {record['split']} split.", "",
                  *_tables(spec, task, record, analysis)]
    lines += ["", "## How it was run", "", f"Rule: {spec.decision_rule}", "", "| Technique | Variant | Model | Load, s |",
              "|---|---|---|---|"]
    for name, run in record["techniques"].items():
        models = ", ".join(f"`{model}@{revision[:10]}`" for model, revision in record["models"][name].items()) or "none"
        lines.append(f"| `{name}` | `{run['variant']}` | {models} | {run['load_seconds']} |")
    lines += [
        "",
        f"Run on {where['chip']} with {where['memory_gb']} GB, Python {where['python']}, commit `{git['commit'][:12]}`"
        f"{' with uncommitted changes' if git['dirty'] else ''}; {record['wall_seconds']} s in all, "
        f"peak memory {record['peak_memory_mb']} MB. `run.json` has the full record.",
    ]
    if spec.limits:
        lines += ["", "## Limits", "", *(f"- {limit}" for limit in spec.limits)]
    return "\n".join(lines) + "\n"


def _margin(margin: float, unit: str) -> str:
    return f"a ratio of {shown_difference(margin, unit)}" if unit == "log10 ms" else f"±{shown(margin, unit)} {unit}"


def _conclusion(spec: BenchmarkSpec, measure: Measure, record: Mapping[str, Any], analyses: Sequence[Analysis]) -> str:
    unit = measure.unit(spec.metric)
    about = {group["name"]: group for group in record["groups"]}
    lines = [f"# Conclusion: {spec.id} v{spec.version}", ""]
    for analysis in analyses:
        group = about[analysis.group]
        lines += [
            f"## {analysis.group}", "",
            f"**Claim.** {analysis.decision.statement}.", "",
            f"**Scope.** {group['source']}, test split, {group['items']:,} {plural(spec.unit)}; the models and revisions in "
            f"`run.json`; {record['machine']['chip']}.", "",
            "**Evidence.**", "",
            *(f"- `{result.name}`: {title(spec.metric)} {shown(result.estimate, unit)} {shown_range(result.ci95, unit)}"
              for result in analysis.techniques), "",
        ]
    return "\n".join([
        *lines,
        "The paired differences, their intervals and the Holm-adjusted p-values are in `report.md`.",
        "",
        "## Limits",
        "",
        *(f"- {limit}" for limit in spec.limits or ["none stated in the spec"]),
        "",
        ("**What would overturn it.** A test run of a newer spec version (other data, other text, tuned settings) "
         "that reaches a different decision."),
        "",
    ])


def _decisions(groups: Sequence[Mapping[str, Any]]) -> str:
    if len(groups) == 1:
        return str(groups[0]["decision"]["statement"])
    return "<br>".join(f"**{group['group']}**: {group['decision']['named'] or 'nothing named'} "
                       f"({group['decision']['outcome'].replace('_', ' ')})" for group in groups)


def read_note(folder: Path) -> str:
    """What a reader must know to read this run's decision rightly, written by hand after it; empty for most runs.

    The rule in the spec decides, even when it turns out to have been a poor one. The note
    says so beside the decision, and nothing in the results is changed.
    """

    return _written(folder / "note.txt")


def why_not_valid(folder: Path) -> str:
    """Why a run measured wrongly, written by hand after it; empty for every sound run.

    Such a run stays on record and has used its test split, but it decides nothing: a
    conclusion needs a test run of a newer spec version.
    """

    return _written(folder / "not_valid.txt")


def _written(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split()) if path.exists() else ""


def write_indexes(root: Path) -> None:
    """``reports/benchmarks/README.md`` and a ``README.md`` per benchmark, listing every run by date."""

    base = root / RESULTS
    summary = []
    for bench in sorted(path for path in base.iterdir() if path.is_dir()):
        rows, latest_test = [], "no valid test run yet" if any(map(why_not_valid, bench.glob("*/"))) else "no test run yet"
        for record_path in sorted(bench.glob("*/run.json")):
            record, groups = read_results(record_path.parent)
            folder = record_path.parent.name
            files = f"[report]({folder}/report.md)"
            if (record_path.parent / "conclusion.md").exists():
                files += f" · [conclusion]({folder}/conclusion.md)"
            if (record_path.parent / "changes.md").exists():
                files += f" · [changes]({folder}/changes.md)"
            note, fault = read_note(record_path.parent), why_not_valid(record_path.parent)
            decision = f"❌ not valid, decides nothing: {fault}" if fault else _decisions(groups) + (f"<br>⚠️ {note}" if note else "")
            if record["split"] == "test" and not fault:
                latest_test = f"v{record['spec_version']}: {decision}"
            rows.append(f"| {folder} | v{record['spec_version']} | {record['split']} | "
                        f"{sum(group['items'] for group in groups)} | {decision} | {files} |")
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


__all__ = [
    "RESULTS", "earlier_test_runs", "head_to_head", "mark", "new_folder", "read_note", "read_results", "signed_difference",
    "valid_test_runs", "why_not_valid", "write_indexes", "write_run",
]
