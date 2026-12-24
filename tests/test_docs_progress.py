"""The progress page: what counts as built, measured and done, and that a piece of work cannot claim more than it shows."""

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from pydantic import ValidationError
from scripts import build_docs
from scripts.docs_progress import (
    BLOCK,
    PAGE,
    SOURCE,
    Phase,
    Piece,
    coverage,
    load_plan,
    measured_in,
    squares,
)

ROOT = Path(__file__).resolve().parents[1]
TAXONOMY = {"capabilities": [
    {"id": "matching", "name": "Matching", "layer": "curate", "techniques": [{"id": "rules"}, {"id": "models"}, {"id": "people"}]},
    {"id": "search", "name": "Search", "layer": "store", "techniques": [{"id": "text"}]},
]}
VARIANTS = [SimpleNamespace(name="exact", capability="matching", technique="rules"),
            SimpleNamespace(name="fuzzy", capability="matching", technique="rules"),
            SimpleNamespace(name="neural", capability="matching", technique="models")]


def _run(root: Path, name: str, split: str, techniques: list[dict[str, str]]) -> None:
    folder = root / "reports/benchmarks/e1" / name
    folder.mkdir(parents=True)
    (folder / "run.json").write_text(json.dumps({"split": split}), encoding="utf-8")
    (folder / "spec.yaml").write_text(yaml.safe_dump({"techniques": techniques}), encoding="utf-8")


def test_a_piece_is_done_only_with_a_date_and_something_that_shows_it():
    assert Piece(what="x", state="done", date="2026-12-23", see="docs/a.md").count == 1
    for missing in ({"date": "2026-12-23"}, {"see": "docs/a.md"}, {}):
        with pytest.raises(ValidationError, match="say when"):
            Piece(what="x", state="done", **missing)


def test_a_piece_waits_for_something_it_names_and_only_then():
    assert Piece(what="x", state="waiting", needs="a download").needs
    for wrong in ({"state": "waiting"}, {"state": "open", "needs": "a download"}):
        with pytest.raises(ValidationError, match="says what it needs"):
            Piece(what="x", **wrong)


def test_a_line_can_stand_for_several_pieces():
    phase = Phase(id=0, name="p", plan="docs/a.md", pieces=[
        {"what": "many", "count": 14, "state": "done", "date": "2026-12-23", "see": "docs/a.md"}, {"what": "one", "state": "open"}])
    assert (phase.total("done"), phase.total("open"), phase.total()) == (14, 1, 15)


def test_only_a_valid_test_run_measures_an_implementation(tmp_path):
    _run(tmp_path, "2026-12-22_dev", "dev", [{"name": "neural"}])
    _run(tmp_path, "2026-12-22_test", "test", [{"name": "exact"}, {"name": "nothing_registered"}])
    _run(tmp_path, "2026-12-23_test", "test", [{"name": "exact_strict", "variant": "exact"}])
    _run(tmp_path, "2026-12-24_test", "test", [{"name": "neural"}])
    (tmp_path / "reports/benchmarks/e1/2026-12-24_test/not_valid.txt").write_text("The memory was full.", encoding="utf-8")
    measured = measured_in(tmp_path, VARIANTS)
    assert measured == {"exact": {"e1": Path("reports/benchmarks/e1/2026-12-23_test")}}  # the latest run, by either name

    matching, search = coverage(TAXONOMY, VARIANTS, measured)
    assert (matching["techniques"], matching["built"], matching["measured"]) == (3, 2, 1)
    assert (matching["variants"], matching["variants_measured"]) == (3, 1)
    assert (search["techniques"], search["built"], search["variants"]) == (1, 0, 0)


def test_a_bar_is_full_only_when_everything_is_done_and_shows_the_smallest_start():
    assert squares(1, 2, 4) == "🟩🟦⬜⬜"
    assert squares(0, 199, 200, 10) == "🟦" * 9 + "⬜"
    assert squares(1, 1, 200, 10) == "🟩" + "⬜" * 9
    assert squares(200, 200, 200, 10) == "🟩" * 10
    assert squares(0, 0, 5, 10) == "⬜" * 10


def test_the_atlas_draws_the_squares_itself_so_that_no_emoji_font_is_needed():
    page = Path("docs/progress.md")
    html = build_docs.render_page(page, "# X\n\n| a | b |\n|---|---|\n| R&D | 🟩🟦⬜⬜ |\n", {page: "plan"})["html"]
    assert '<span class="squares" role="img" aria-label="1 measured, 1 built, 2 missing"><i class="measured"></i><i class="built"></i>' in html
    assert "R&amp;D" in html and "🟩" not in html


def test_the_page_the_plan_view_and_the_atlas_say_the_same():
    built = build_docs.build()
    page, plan = built[PAGE], built[build_docs.PLAN]
    data = json.loads(built[build_docs.OUTPUT])["progress"]
    totals = data["totals"]
    assert f"{totals['built']} of {totals['techniques']} built, {totals['measured']} of them measured" in page
    assert f"**{totals['built']} of {totals['techniques']} techniques are built, {totals['measured']} of them measured**" in plan
    assert BLOCK.search(plan)
    for phase in data["phases"]:
        for text in (page, plan):
            assert re.search(rf"\| \[{phase['id']}\. {phase['name']}\]\S+ \| \S+ \| {phase['done']} of {phase['total']} \|", text)
    for layer in data["layers"]:
        row = f"{layer['techniques']} | {layer['built']} | {layer['measured']} | {layer['started']} of {layer['capabilities']} |"
        assert row in page and row in plan
    for piece in data["current"]:
        assert piece["what"] in page and piece["what"] in plan and piece["link"].startswith("#/")


def test_every_piece_that_is_under_way_or_done_links_to_a_file_that_exists():
    for phase in load_plan(ROOT).phases:
        for target in [phase.plan, *(piece.see for piece in phase.pieces if piece.see)]:
            assert (ROOT / target.partition("#")[0]).exists(), f"{SOURCE}: {target}"


def test_the_technique_list_says_where_each_implementation_was_measured():
    text = build_docs.techniques_markdown({"probabilistic_resolver": {"e1_matching": Path("reports/benchmarks/e1_matching/r")}})
    row = next(line for line in text.splitlines() if line.startswith("| [`probabilistic_resolver`]"))
    assert row.endswith("| [e1_matching](../reports/benchmarks/e1_matching/r/report.md) |")
    assert next(line for line in text.splitlines() if line.startswith("| [`transe_embedder`]")).endswith("| not yet |")
