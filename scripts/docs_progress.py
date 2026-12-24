"""How far the work is: ``docs/progress.md`` and the numbers on the Plan page, written by ``make docs``.

Two kinds of progress, from two kinds of source:

- **the implementations**, computed: a technique of the taxonomy is *built* when the registry has a
  variant of it, and *measured* when one of its variants took part in a benchmark's test run
  (``reports/benchmarks/``). Nobody writes this down, so it cannot fall behind;
- **the plan's pieces of work**, from ``catalog/progress.yaml``. A piece is done only with a date and a
  link to what shows it, and waits only for something it names.

``build_docs.py`` calls this module. The atlas shows the page like any other, and draws the same
numbers on its Plan view from ``atlas/data/docs.json``.
"""

from __future__ import annotations

import datetime
import json
import os
import re
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

PAGE = Path("docs/progress.md")
SOURCE = Path("catalog/progress.yaml")
CAPABILITIES = Path("src/knowledge_graphs/capabilities")
QUESTIONS = Path("docs/benchmarks.md")
BLOCK = re.compile(r"<!-- progress -->\n.*?<!-- /progress -->", re.S)
"""Where the Plan page wants the summary."""

State = Literal["done", "now", "next", "waiting", "open"]
STATES: dict[str, tuple[str, str]] = {
    "now": ("🚧", "under way"),
    "next": ("🔜", "next"),
    "done": ("✅", "done"),
    "open": ("⏳", "not started"),
    "waiting": ("🔒", "waiting"),
}
"""Each state's icon and name, in the order a list of pieces shows them."""
MEASURED, BUILT, MISSING = "🟩", "🟦", "⬜"
_HEADING = re.compile(r"^### ([A-Z]\d) (.+)$", re.M)


class Piece(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    what: str = Field(min_length=1)
    state: State
    area: str | None = None
    date: datetime.date | None = None
    see: str | None = None
    needs: str | None = None
    note: str | None = None
    count: int = Field(default=1, ge=1)

    @model_validator(mode="after")
    def _says_enough(self) -> Piece:
        if self.state == "done" and not (self.date and self.see):
            raise ValueError(f"{self.what!r} is done: say when (date) and where that shows (see)")
        if (self.state == "waiting") != bool(self.needs):
            raise ValueError(f"{self.what!r}: a piece that is waiting says what it needs, and only such a piece does")
        return self


class Phase(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: int
    name: str
    plan: str
    pieces: tuple[Piece, ...] = Field(min_length=1)

    def total(self, *states: str) -> int:
        """How many pieces are in one of ``states``, or all of them."""

        return sum(piece.count for piece in self.pieces if not states or piece.state in states)


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    benchmark: str | None = None
    state: State | None = None
    needs: str | None = None

    @model_validator(mode="after")
    def _one_source(self) -> Question:
        if (self.benchmark is None) == (self.state is None):
            raise ValueError("a question has a benchmark, whose runs give its state, or a state of its own")
        return self


class Plan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    phases: tuple[Phase, ...]
    questions: dict[str, Question]


def load_plan(root: Path) -> Plan:
    return Plan.model_validate(yaml.safe_load((root / SOURCE).read_text(encoding="utf-8")))


def measured_in(root: Path, variants: Sequence[Any]) -> dict[str, dict[str, Path]]:
    """For each implementation, the benchmarks that measured it on test data, with the latest such run of each."""

    from knowledge_graphs.benchmarks.report import valid_test_runs

    known = {variant.name for variant in variants}
    found: dict[str, dict[str, Path]] = {}
    for folder in (run for benchmark in sorted((root / "reports/benchmarks").glob("*/")) for run in valid_test_runs(benchmark)):
        for entry in yaml.safe_load((folder / "spec.yaml").read_text(encoding="utf-8"))["techniques"]:
            name = entry.get("variant") or entry["name"]
            if name in known:
                found.setdefault(name, {})[folder.parent.name] = folder.relative_to(root)
    return found


def coverage(taxonomy: Mapping[str, Any], variants: Sequence[Any], measured: Mapping[str, Mapping[str, Path]]) -> list[dict[str, Any]]:
    """Every capability with the state of each of its techniques, in the taxonomy's order."""

    rows = []
    for capability in taxonomy["capabilities"]:
        mine = [variant for variant in variants if variant.capability == capability["id"]]
        techniques = [technique["id"] for technique in capability.get("techniques", [])]
        built = {variant.technique for variant in mine} & set(techniques)
        shown = {variant.technique for variant in mine if variant.name in measured} & built
        runs: dict[str, Path] = {}
        for variant in mine:
            runs.update(measured.get(variant.name, {}))
        rows.append({
            "id": capability["id"], "name": capability["name"], "layer": capability["layer"],
            "techniques": len(techniques), "built": len(built), "measured": len(shown),
            "variants": len(mine), "variants_measured": sum(variant.name in measured for variant in mine), "runs": runs,
        })
    return rows


def squares(measured: int, built: int, total: int, width: int | None = None) -> str:
    """Green for measured, blue for built, white for the rest: one square each, or ``width`` squares in proportion."""

    if width is None:
        return MEASURED * measured + BUILT * (built - measured) + MISSING * (total - built)
    # What there is any of gets a square, and the bar is full only when everything is done.
    def share(part: int) -> int:
        return 0 if not part else width if part == total else min(width - 1, max(1, round(width * part / total)))

    filled, first = share(built), share(measured)
    return MEASURED * min(first, filled) + BUILT * (filled - min(first, filled)) + MISSING * (width - filled)


def drawn(text: str) -> str:
    """The squares in a piece of HTML as the atlas draws them: boxes of the page's own colours, whatever fonts there are."""

    kinds = {MEASURED: "measured", BUILT: "built", MISSING: "missing"}

    def boxes(run: re.Match[str]) -> str:
        marks = "".join(f'<i class="{kinds[square]}"></i>' for square in run.group())
        label = "" if len(run.group()) == 1 else ' role="img" aria-label="' + ", ".join(
            f"{run.group().count(square)} {name}" for square, name in kinds.items() if square in run.group()) + '"'
        return f'<span class="squares"{label}>{marks}</span>'

    return re.sub(f"[{MEASURED}{BUILT}{MISSING}]+", boxes, text)


def _named(state: str) -> str:
    """A state with its icon, kept on one line of a table."""

    return "&nbsp;".join([STATES[state][0], *STATES[state][1].split()])


def _table(headers: Sequence[str], rows: Sequence[Sequence[object]], align: str) -> list[str]:
    from knowledge_graphs.research.markdown import table

    return table(headers, rows, align)


class Progress:
    """Everything the page and the Plan view show, computed once."""

    def __init__(self, root: Path, taxonomy: Mapping[str, Any], variants: Sequence[Any]) -> None:
        self.plan = load_plan(root)
        self.taxonomy = taxonomy
        self.names = {capability["id"]: capability["name"] for capability in taxonomy["capabilities"]}
        unknown = {piece.area for phase in self.plan.phases for piece in phase.pieces if piece.area} - set(self.names)
        if unknown:
            raise ValueError(f"{SOURCE}: no capability is called {', '.join(sorted(unknown))}")
        self.measured = measured_in(root, variants)
        self.capabilities = coverage(taxonomy, variants, self.measured)
        titles = dict(_HEADING.findall((root / QUESTIONS).read_text(encoding="utf-8")))
        if set(titles) != set(self.plan.questions):
            raise ValueError(f"{SOURCE} and {QUESTIONS} do not have the same questions")
        self.questions = [self._question(root, key, title) for key, title in titles.items()]

    def _question(self, root: Path, key: str, title: str) -> dict[str, Any]:
        from knowledge_graphs.benchmarks.report import valid_test_runs

        question = self.plan.questions[key]
        runs = []
        for folder in valid_test_runs(root / "reports/benchmarks" / str(question.benchmark)):
            record = json.loads((folder / "run.json").read_text(encoding="utf-8"))
            runs.append((record["spec_version"], record["run_date"], folder.relative_to(root)))
        spec = root / "benchmarks" / str(question.benchmark) / "spec.yaml"
        version = str(yaml.safe_load(spec.read_text(encoding="utf-8"))["version"]) if question.benchmark else None
        return {"id": key, "title": title, "benchmark": question.benchmark, "needs": question.needs,
                "state": question.state or ("done" if runs else "now"), "runs": runs,
                "to_come": version if runs and version != runs[-1][0] else None}

    # ------------------------------------------------------------ numbers

    def sums(self, layer: str | None = None) -> dict[str, int]:
        rows = [row for row in self.capabilities if layer in (None, row["layer"])]
        return {key: sum(row[key] for row in rows) for key in ("techniques", "built", "measured", "variants", "variants_measured")} | {
            "capabilities": len(rows), "started": sum(row["variants"] > 0 for row in rows)}

    def data(self, route: Callable[[str], str]) -> dict[str, Any]:
        """What the atlas's Plan view draws; ``route`` turns a repository path into a link of the atlas."""

        from knowledge_graphs.research.icons import LAYER

        def piece(phase: Phase, item: Piece) -> dict[str, Any]:
            icon, name = STATES[item.state]
            return {"what": item.what, "icon": icon, "state": name, "phase": phase.id, "note": item.note or "",
                    "link": route(item.see) if item.see else ""}

        return {
            "page": route(PAGE.as_posix()),
            "totals": self.sums(),
            "answered": sum(bool(question["runs"]) for question in self.questions),
            "questions": len(self.questions),
            "phases": [{"id": phase.id, "name": phase.name, "done": phase.total("done"), "total": phase.total(),
                        "waiting": phase.total("waiting"), "link": route(f"{PAGE.as_posix()}#{self._anchor(phase)}")}
                       for phase in self.plan.phases],
            "layers": [{"name": layer["name"], "icon": LAYER.get(layer["id"], ""), **self.sums(layer["id"])}
                       for layer in self.taxonomy["layers"]],
            "current": [piece(phase, item) for state in ("now", "next") for phase in self.plan.phases
                        for item in phase.pieces if item.state == state],
        }

    # ------------------------------------------------------------ Markdown

    def _anchor(self, phase: Phase) -> str:
        from check_markdown_docs import _github_slug

        return _github_slug(self._phase_title(phase))

    @staticmethod
    def _phase_title(phase: Phase) -> str:
        return f"Phase {phase.id}: {phase.name[0].lower()}{phase.name[1:]}"

    def _phase_rows(self, page: Path) -> list[str]:
        return _table(
            ["Phase", "Progress", "Done", "Under way or next", "Waiting for something", "Not started"],
            [(f"[{phase.id}. {phase.name}]({_href(page, PAGE)}#{self._anchor(phase)})" if page != PAGE
              else f"[{phase.id}. {phase.name}](#{self._anchor(phase)})",
              squares(phase.total("done"), phase.total("done"), phase.total(), 10), f"{phase.total('done')} of {phase.total()}",
              phase.total("now", "next"), phase.total("waiting"), phase.total("open")) for phase in self.plan.phases], "llrrrr")

    def _layer_rows(self) -> list[str]:
        from knowledge_graphs.research.icons import LAYER, with_icon

        rows = []
        for layer in [*self.taxonomy["layers"], None]:
            sums = self.sums(layer["id"] if layer else None)
            name = with_icon(LAYER.get(layer["id"], ""), layer["name"]) if layer else "**All layers**"
            rows.append((name, squares(sums["measured"], sums["built"], sums["techniques"], 10), sums["techniques"], sums["built"],
                         sums["measured"], f"{sums['started']} of {sums['capabilities']}"))
        return _table(["Layer", "Progress", "Techniques", "Built", "Measured", "Capabilities started"], rows, "llrrrr")

    def _current_rows(self, page: Path) -> list[str]:
        rows = []
        for state in ("now", "next"):
            for phase in self.plan.phases:
                rows += [(_named(state), _linked(item, page), phase.id, item.note or "") for item in phase.pieces if item.state == state]
        return _table(["State", "Piece of work", "Phase", "What is left"], rows, "llrl")

    def summary(self, page: Path) -> str:
        """The part the Plan page shows: what is worked on, the phases, and the techniques by layer."""

        sums = self.sums()
        return "\n".join([
            f"[The progress page]({_href(page, PAGE)}) has every piece of work and every capability. In short: "
            + f"**{sums['built']} of {sums['techniques']} techniques are built, {sums['measured']} of them measured** on test data, and "
            + f"**{sum(bool(q['runs']) for q in self.questions)} of {len(self.questions)} questions** have a first answer.",
            "", *self._current_rows(page), "", *self._phase_rows(page), "", LEGEND, "", *self._layer_rows()])

    def markdown(self) -> str:
        """``docs/progress.md``."""

        from knowledge_graphs.research.icons import LAYER, with_icon

        sums, answered = self.sums(), sum(bool(question["runs"]) for question in self.questions)
        pieces = [(sum(phase.total("done") for phase in self.plan.phases)), sum(phase.total() for phase in self.plan.phases)]
        lines = [
            "# 🚀 Progress: what is built, measured and next",
            "",
            "Where every implementation and every piece of the plan stands. The atlas shows this same page, and its Plan page the short form.",
            "",
            "- **Computed:** what is built comes from the registry, and what is measured from the "
            + "[test runs](../reports/benchmarks/README.md). Nobody has to keep it up to date.",
            f"- **Written by hand:** the pieces of work, in [`{SOURCE}`](../{SOURCE}). One counts as done only with a date and a link to "
            + "what shows it.",
            "- **Generated:** `make docs` writes this page, and CI fails when it is out of date. Do not edit it.",
            "",
            "- [At a glance](#-at-a-glance)",
            "- [Now and next](#-now-and-next)",
            "- [The implementations](#️-the-implementations)",
            "- [The questions](#-the-questions)",
            "- [The plan, piece by piece](#️-the-plan-piece-by-piece)",
            "",
            "## 👀 At a glance",
            "",
            *_table(["What", "Progress", "So far"], [
                ("Pieces of the plan", squares(pieces[0], pieces[0], pieces[1], 10), f"{pieces[0]} of {pieces[1]} done"),
                ("Capabilities", squares(0, sums["started"], sums["capabilities"], 10),
                 f"{sums['started']} of {sums['capabilities']} have at least one implementation"),
                ("Techniques", squares(sums["measured"], sums["built"], sums["techniques"], 10),
                 f"{sums['built']} of {sums['techniques']} built, {sums['measured']} of them measured"),
                ("Implementations", squares(sums["variants_measured"], sums["variants"], sums["variants"], 10),
                 f"{sums['variants']} built ([the list](techniques.md)), {sums['variants_measured']} of them measured"),
                ("Questions", squares(answered, answered, len(self.questions), 10), f"{answered} of {len(self.questions)} have a first answer"),
            ], "lll"),
            "",
            LEGEND,
            "",
            "## 🔦 Now and next",
            "",
            *self._current_rows(PAGE),
            "",
            "## 🛠️ The implementations",
            "",
            "- **Built:** the library has at least one implementation of the technique.",
            "- **Measured:** one of them took part in a test run. That says there is a number, not that it is a good one: the "
            + "[findings](../catalog/generated/findings.md) have the numbers.",
            "- **Not every technique will be built:** the taxonomy lists what the research describes, and `make next` what is worth building first.",
            "",
            "### By layer",
            "",
            *self._layer_rows(),
            "",
            "### By capability",
            "",
            "One square is one technique. A capability's name opens its folder; in the atlas, its page.",
            "",
            "| Capability | Techniques | Built | Measured | Implementations | Measured in |",
            "|---|---|---:|---:|---:|---|",
        ]
        for layer in self.taxonomy["layers"]:
            rows = [row for row in self.capabilities if row["layer"] == layer["id"]]
            started = [row for row in rows if row["variants"]]
            if not started:
                continue
            lines.append(f"| **{with_icon(LAYER.get(layer['id'], ''), layer['name'])}** | | | | | |")
            for row in started:
                runs = ", ".join(f"[{name}](../{folder.as_posix()}/report.md)" for name, folder in sorted(row["runs"].items()))
                lines.append(f"| [{row['name']}](../{CAPABILITIES.as_posix()}/{row['id']}/) | {squares(row['measured'], row['built'], row['techniques'])} "
                             f"| {row['built']} of {row['techniques']} | {row['measured']} | {row['variants']} | {runs or 'not yet'} |")
        waiting = [(layer, [row["name"] for row in self.capabilities if row["layer"] == layer["id"] and not row["variants"]])
                   for layer in self.taxonomy["layers"]]
        lines += ["", "### Not started", "",
                  *_table(["Layer", "Capabilities without an implementation"],
                          [(with_icon(LAYER.get(layer["id"], ""), layer["name"]), ", ".join(names)) for layer, names in waiting if names], "ll"),
                  "", "## ❓ The questions", "",
                  f"The ten questions of the [benchmark plan]({QUESTIONS.name}). A first answer covers one part of its question.", ""]
        rows = []
        for question in self.questions:
            state = "✅&nbsp;first&nbsp;answer" if question["runs"] else _named(question["state"])
            latest = "–"
            if question["runs"]:
                version, day, folder = question["runs"][-1]
                latest = f"[{question['benchmark']} v{version}, {day}](../{folder.as_posix()}/conclusion.md)"
            to_come = f"the test run of version {question['to_come']}" if question["to_come"] else question["needs"] or ""
            anchor = _slug(f"{question['id']} {question['title']}")
            rows.append((f"[{question['id']}]({QUESTIONS.name}#{anchor})", question["title"], state, latest, len(question["runs"]) or "–", to_come))
        lines += [*_table(["ID", "Question", "State", "Latest test run", "Test runs", "Waits for"], rows, "llllrl"), "",
                  "## 🗺️ The plan, piece by piece", "", *self._phase_rows(PAGE)]
        for phase in self.plan.phases:
            lines += ["", f"### {self._phase_title(phase)}", "", f"[Why and how]({_href(PAGE, Path(phase.plan))})", ""]
            order = list(STATES)
            ranked = sorted(phase.pieces, key=lambda item: (order.index(item.state), -item.date.toordinal() if item.date else 0))
            lines += _table(["State", "Piece of work", "Capability", "Since, or what it needs"],
                            [(_named(item.state), _linked(item, PAGE) + (f" ({item.count} pieces)" if item.count > 1 else ""),
                              f"[{self.names[item.area]}](../{CAPABILITIES.as_posix()}/{item.area}/)" if item.area else "",
                              item.date.isoformat() if item.date else item.needs or item.note or "") for item in ranked], "llll")
        return "\n".join(lines) + "\n"


LEGEND = f"{MEASURED} measured, or done · {BUILT} built, not measured yet · {MISSING} not there yet"


def _slug(heading: str) -> str:
    from check_markdown_docs import _github_slug

    return _github_slug(heading)


def _href(page: Path, target: Path) -> str:
    return Path(os.path.relpath(target, page.parent)).as_posix()


def _linked(piece: Piece, page: Path) -> str:
    """A piece's name, as a link to what shows it."""

    if not piece.see:
        return piece.what
    target, separator, anchor = piece.see.partition("#")
    label = piece.what.replace("`", "")
    return f"[{label}]({_href(page, Path(target))}{separator}{anchor})"
