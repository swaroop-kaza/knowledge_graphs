"""Did a change help? The same techniques on the same items, in a run before the change and in one after it.

A run says how techniques differ from each other. This says how each one differs from
its earlier self, with the same paired tests, so that an improvement is kept because
its number moved and not because two averages look different.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from knowledge_graphs.benchmarks.analysis import SEED
from knowledge_graphs.benchmarks.report import (
    BETTER,
    OPEN,
    SAME,
    WORSE,
    mark,
    plural,
    shown,
    shown_range,
    signed_difference,
    title,
)
from knowledge_graphs.benchmarks.spec import BenchmarkSpec
from knowledge_graphs.capabilities.evaluation_metrics.statistics import (
    BOOTSTRAP_RESAMPLES,
    Measure,
    holm_adjust,
    paired_comparison,
)

Rows = dict[str, dict[str, dict[str, list[float]]]]
"""Per group and technique, each item's row of numbers."""


class NotComparable(ValueError):
    """The two runs do not have the same items."""


def stored_rows(folder: Path) -> Rows:
    rows: Rows = defaultdict(lambda: defaultdict(dict))
    for line in (folder / "items.jsonl").read_text(encoding="utf-8").splitlines():
        item = json.loads(line)
        for name, answered in item["techniques"].items():
            rows[item["group"]][name][item["item_id"]] = answered["row"]
    return rows


def write_comparison(before: Path, after: Path, spec: BenchmarkSpec, measure: Measure, *,
                     iterations: int = BOOTSTRAP_RESAMPLES) -> Path:
    """Write ``changes.md`` beside the results of ``after``: each technique against itself in ``before``."""

    old, new = stored_rows(before), stored_rows(after)
    about = [json.loads((folder / "run.json").read_text(encoding="utf-8")) for folder in (before, after)]
    unit = measure.unit(spec.metric)
    limit = spec.limit.statistic if spec.limit else None
    lines = [
        f"# {spec.id}: what changed since {before.name}", "",
        (f"The same techniques on the same {plural(spec.unit)} of the {about[1]['split']} split, before (`{before.name}`, "
         f"v{about[0]['spec_version']}, commit `{about[0]['git']['commit'][:12]}`) and after (`{after.name}`, "
         f"v{about[1]['spec_version']}, commit `{about[1]['git']['commit'][:12]}`"
         f"{' with uncommitted changes' if about[1]['git']['dirty'] else ''})."), "",
        (f"Each difference is after − before in {title(spec.metric)}, paired by {spec.unit}, with its 95% interval and "
         f"its p-value after Holm's correction within the group ({iterations:,} resamples)."), "",
        f"{BETTER} better than before · {WORSE} worse · {SAME} exactly the same · {OPEN} too close to call",
    ]
    for group in new:
        shared = [name for name in new[group] if name in old.get(group, {})]
        if not shared:
            continue
        cells: dict[str, Any] = {}
        for name in shared:
            items = list(new[group][name])
            if set(items) != set(old[group][name]):
                raise NotComparable(f"{group}: {before.name} and {after.name} did not ask {name} about the same {plural(spec.unit)}")
            earlier, later = ([rows[group][name][item] for item in items] for rows in (old, new))
            cells[name] = (paired_comparison(later, earlier, measure.statistics[spec.metric], names=("after", "before"),
                                             iterations=iterations, seed=SEED), earlier, later)
        adjusted = holm_adjust({name: paired.p_value for name, (paired, *_) in cells.items()})
        header = ["Technique", "Before", "After", "Difference", "95% interval", "p after Holm",
                  *([f"{title(limit)}, before → after"] if limit else [])]
        lines += ["", f"## {group}", "", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
        for name, (paired, earlier, later) in cells.items():
            low, high = (signed_difference(value, unit) for value in paired.ci95)
            colour = mark(paired.difference, significant=adjusted[name] < spec.alpha, equivalent=not any(paired.ci95),
                          lower_is_better=spec.metric in measure.lower_is_better)
            row = [f"`{name}`", shown(paired.estimate_b, unit), shown(paired.estimate_a, unit),
                   f"{colour}\u00a0{signed_difference(paired.difference, unit)}", f"[{low}, {high}]", f"{adjusted[name]:.4f}"]
            if limit:
                interval = measure.interval(limit, later, iterations=iterations, seed=SEED)
                was, now = (shown(measure.estimates(rows)[limit], measure.unit(limit)) for rows in (earlier, later))
                row.append(f"{was} → {now} {shown_range(interval, measure.unit(limit))}")
            lines.append("| " + " | ".join(row) + " |")
        if fresh := [name for name in new[group] if name not in shared]:
            lines += ["", f"Not in the earlier run: {', '.join(f'`{name}`' for name in fresh)}."]
    out = after / "changes.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


__all__ = ["NotComparable", "stored_rows", "write_comparison"]
