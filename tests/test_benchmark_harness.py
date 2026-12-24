"""The benchmark harness: it only orchestrates, applies the decision rule as written, and records every run."""

from __future__ import annotations

import ast
import json
import os
import re
from pathlib import Path

import pytest
import yaml

from knowledge_graphs.benchmarks.analysis import analyse
from knowledge_graphs.benchmarks.compare import NotComparable, write_comparison
from knowledge_graphs.benchmarks.report import (
    earlier_test_runs,
    head_to_head,
    read_note,
    read_results,
    valid_test_runs,
    write_indexes,
)
from knowledge_graphs.benchmarks.runner import RunRefused, dry_run, run
from knowledge_graphs.benchmarks.spec import BenchmarkSpec, TechniqueEntry, load_spec
from knowledge_graphs.benchmarks.tasks import TASKS, TechniqueCheck
from knowledge_graphs.benchmarks.tasks.answers import MODEL_ALONE
from knowledge_graphs.benchmarks.tasks.matching import LEFT_ALONE
from knowledge_graphs.benchmarks.tasks.spans import EntitySpans
from knowledge_graphs.benchmarks.tasks.stores import STORES
from knowledge_graphs.capabilities.evaluation_metrics.accuracy_metrics import SPAN_MEASURE
from knowledge_graphs.capabilities.evaluation_metrics.entity_resolution_metrics import MATCH_MEASURE
from knowledge_graphs.capabilities.evaluation_metrics.operational_metrics import LATENCY_MEASURE
from knowledge_graphs.common.files import file_digest
from knowledge_graphs.core import discover
from knowledge_graphs.llm import LLM
from knowledge_graphs.runtime.gpu_watch import GpuCalculationLost, gpu_watch

ROOT = Path(__file__).resolve().parents[1]
HARNESS = ROOT / "src" / "knowledge_graphs" / "benchmarks"
MODEL_LIBRARIES = {
    "torch", "transformers", "spacy", "gliner", "sentence_transformers", "sklearn", "numpy", "scipy",
    "ollama", "mlx", "mlx_lm", "pykeen", "torch_geometric", "huggingface_hub",
}
SCORING_NAME = re.compile(r"f1|precision|recall|accuracy|score|bootstrap|permutation|interval|p_value|holm")


def test_the_harness_imports_no_model_library_and_defines_no_scoring_function():
    for path in sorted(HARNESS.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots = {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                roots = {(node.module or "").split(".")[0]}
            else:
                roots = set()
            assert not roots & MODEL_LIBRARIES, f"{path.name} imports {roots & MODEL_LIBRARIES}"
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                assert not SCORING_NAME.search(node.name), (
                    f"{path.name} defines {node.name}(); scores and statistics live in evaluation_metrics"
                )


def _spec(names: list[str], *, margin: float = 0.02, **changes: object) -> BenchmarkSpec:
    data: dict[str, object] = {
        "id": "tiny",
        "version": "1",
        "question": "which is best?",
        "hypotheses": [{"id": "H1", "statement": "one is"}],
        "task": "entity_spans",
        "dataset": {"id": "tiny", "version": "1"},
        "unit": "sentence",
        "techniques": [{"name": name, "labels": {"Person": "PER"}} for name in names],
        "control": names[0],
        "metric": "strict_span_f1",
        "margin": margin,
        "decision_rule": "as C1",
        **changes,
    }
    return BenchmarkSpec.model_validate(data)


def test_a_spec_needs_its_control_among_its_techniques_and_each_technique_once():
    with pytest.raises(ValueError, match="control"):
        _spec(["a", "b"], control="c")
    with pytest.raises(ValueError, match="once"):
        _spec(["a", "a"])


COMMITTED = sorted(path.parent.name for path in (ROOT / "benchmarks").glob("*/spec.yaml"))


@pytest.mark.parametrize("name", COMMITTED)
def test_a_committed_spec_names_known_statistics_datasets_and_techniques(name: str):
    spec = load_spec(ROOT, name)
    task = TASKS[spec.task]()
    assert spec.metric in task.measure.statistics and set(task.shown) <= set(task.measure.statistics)
    assert spec.limit is None or spec.limit.statistic in task.measure.statistics
    missing = [problem for problem in task.problems(spec, ROOT) if "is missing" not in problem]  # not downloaded here
    assert missing == []
    for entry in spec.techniques:
        if spec.task == "entity_type":
            LLM(**entry.config).prompt("entity_type")  # a known provider, model family and prompt; nothing is loaded
        elif entry.registered not in (LEFT_ALONE, MODEL_ALONE):
            discover().get(entry.registered)
        assert spec.task != "store_requests" or entry.registered in STORES


def test_the_spec_of_a_published_run_keeps_the_hash_it_was_run_with():
    """New spec fields must not change it, or the record of an earlier run could no longer be checked."""

    for path in sorted((ROOT / "reports" / "benchmarks").glob("*/*_test*/run.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        spec = load_spec(ROOT, record["benchmark"])
        if spec.version == record["spec_version"]:
            assert spec.sha256 == record["spec_sha256"], path


def test_a_dry_run_names_unregistered_and_unsuitable_techniques():
    check = EntitySpans().check
    assert "no variant named" in check(TechniqueEntry(name="no_such_technique")).problems[0]
    assert "needs one of entity_extraction with role" in check(TechniqueEntry(name="direct_table_mapper")).problems[0]


def _rows(tp: list[int]) -> list[list[int]]:
    """One gold and one predicted span per item; ``tp`` says whether the prediction was right."""

    return [[hit, hit, 1, 1] for hit in tp]


def test_a_technique_ahead_of_every_other_after_holm_is_named_best():
    n = 200
    spec = _spec(["c", "b", "a"])
    rows = {"a": _rows([1] * n), "b": _rows([1, 0] * (n // 2)), "c": _rows([0] * n)}
    analysis = analyse(spec, SPAN_MEASURE, rows, iterations=2000)
    assert (analysis.decision.outcome, analysis.decision.named) == ("best", "a")
    assert all(comparison.significant for comparison in analysis.comparisons)


def test_equivalent_leaders_name_the_simplest():
    rows = _rows([1, 0, 1, 1] * 50)
    analysis = analyse(_spec(["simple", "complex"]), SPAN_MEASURE, {"simple": rows, "complex": rows}, iterations=2000)
    assert (analysis.decision.outcome, analysis.decision.named) == ("equivalent", "simple")


def test_a_small_unclear_difference_is_reported_as_no_difference_detected():
    spec = _spec(["a", "b"])
    rows = {"a": _rows([1] * 6 + [0] * 4), "b": _rows([1] * 4 + [0] * 6)}
    decision = analyse(spec, SPAN_MEASURE, rows, iterations=2000).decision
    assert (decision.outcome, decision.named) == ("no_difference_detected", None)
    assert "no difference detected at this sample size" in decision.statement


def test_the_lower_value_leads_when_lower_is_better():
    spec = _spec(["slow", "fast"], metric="typical_ms", margin=0.1)
    rows = {"slow": [[2.0 + n / 100, 100.0, 0.0] for n in range(40)], "fast": [[1.0 + n / 100, 10.0, 0.0] for n in range(40)]}
    decision = analyse(spec, LATENCY_MEASURE, rows, iterations=2000).decision
    assert (decision.outcome, decision.named) == ("best", "fast")


def test_a_technique_outside_the_limit_is_not_named_however_well_it_does():
    limit = {"statistic": "over_merge_rate", "below": 0.05}
    spec = _spec(["careful", "careless"], metric="b3_f1", limit=limit)
    careful, careless = [1.0, 0.6, 1.0, 0.0, 0.0, 0.0, 0.0], [1.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0]
    rows = {"careful": [careful] * 200, "careless": [careless] * 170 + [[0.9, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0]] * 30}
    analysis = analyse(spec, MATCH_MEASURE, rows, iterations=500)
    assert [result.within_limit for result in analysis.techniques] == [True, False]
    assert (analysis.decision.outcome, analysis.decision.named) == ("only_one", "careful")
    assert "careless could not be named" in analysis.decision.statement
    neither = analyse(spec, MATCH_MEASURE, {name: rows["careless"] for name in rows}, iterations=500).decision
    assert (neither.outcome, neither.named) == ("none_within_limit", None)


def test_with_a_control_only_the_control_is_compared_and_the_best_that_beats_it_is_named():
    n = 200
    spec = _spec(["good", "plain", "better", "bad", "same"], control="plain", comparisons="with_control")
    rows = {"good": _rows([1, 1, 1, 0] * (n // 4)), "plain": _rows([1, 0] * (n // 2)), "better": _rows([1] * n),
            "bad": _rows([0] * n), "same": _rows([1, 0] * (n // 2))}
    analysis = analyse(spec, SPAN_MEASURE, rows, iterations=2000)
    assert [(test.paired.a, test.paired.b) for test in analysis.comparisons] == [
        (name, "plain") for name in ("good", "better", "bad", "same")]
    assert (analysis.decision.outcome, analysis.decision.named) == ("better_than_control", "better")
    assert analysis.decision.statement == (
        "better than plain: good, better; worse than plain: bad; no real difference to plain (inside ±0.02): same")
    grid = "\n".join(head_to_head(analysis.as_dict(), "±2.0 points"))
    assert "| 1 | `better` | 100.0 | 🟢\u00a0+50.0 |" in grid and "| 5 | `bad` | 0.0 | 🔴\u00a0−50.0 |" in grid
    lost = analyse(spec, SPAN_MEASURE, {name: rows[name] for name in ("plain", "bad")}, iterations=2000).decision
    assert (lost.outcome, lost.named) == ("none_better_than_control", None)


@pytest.fixture
def tiny_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    import pandas as pd

    data = tmp_path / "data" / "rows.parquet"
    data.parent.mkdir()
    rows = 30
    pd.DataFrame(
        {"tokens": [["Ada", "spoke", str(index)] for index in range(rows)], "ner_tags": [[1, 0, 0]] * rows}
    ).to_parquet(data)
    digest, size = file_digest(data)
    card = {
        "id": "tiny", "version": "1", "name": "tiny", "source_url": "local", "licence": "test fixture",
        "reader": "wikiann_parquet",
        "files": {"rows": {"path": "data/rows.parquet", "sha256": digest, "bytes": size}},
        "split": {"seed": 3, "dev": 10, "test": 20}, "fetch": "rebuild the fixture",
    }
    (tmp_path / "benchmarks").mkdir()
    (tmp_path / "benchmarks" / "datasets.yaml").write_text(yaml.safe_dump({"datasets": [card]}), encoding="utf-8")
    monkeypatch.setattr(
        EntitySpans, "check", lambda self, entry: TechniqueCheck(entry.name, {"stand-in/model": "0123456789abcdef"})
    )
    return tmp_path


def _predictor(name: str, config: object):
    def predict(text: str) -> list[tuple[int, int, str]]:
        if name == "crashes" and text != "Ada Lovelace worked in London .":
            raise RuntimeError("model failed")
        return [(0, 3, "Person"), (4, 9, "Verb")] if name == "right" else [(0, 9, "Person")]

    return predict


def test_a_run_scores_every_item_counts_failures_and_records_everything(tiny_root: Path):
    spec = _spec(["crashes", "partial", "right"])
    out = run(spec, "dev", tiny_root, iterations=500, task=EntitySpans(_predictor))

    record = json.loads((out / "run.json").read_text())
    assert record["groups"] == [{"name": "tiny", "items": 10, "source": "tiny v1"}] and record["split"] == "dev"
    assert record["techniques"]["crashes"]["groups"]["tiny"]["failures"] == 10
    assert record["models"]["right"] == {"stand-in/model": "0123456789abcdef"}
    assert {"commit", "dirty"} <= set(record["git"]) and record["machine"]["chip"]

    items = [json.loads(line) for line in (out / "items.jsonl").read_text().splitlines()]
    assert len(items) == 10 and "text" not in items[0]
    assert items[0]["techniques"]["right"]["row"] == [1, 1, 1, 1]  # the unmapped "Verb" is not scored
    assert items[0]["techniques"]["partial"]["row"] == [0, 1, 1, 1]
    assert items[0]["techniques"]["crashes"]["row"] == [0, 0, 0, 1]

    (group,) = read_results(out)[1]
    assert group["decision"]["named"] == "right" and group["items"] == 10
    assert all(technique["cost"] >= 0 for technique in group["techniques"])
    assert "| `right` |" in (out / "report.md").read_text()
    assert not (out / "conclusion.md").exists()


def test_a_run_whose_gpu_gave_up_on_a_calculation_is_stopped_and_records_nothing(tiny_root: Path, monkeypatch: pytest.MonkeyPatch,
                                                                                capfd: pytest.CaptureFixture[str]):
    """The system only prints a line, below Python, and the model goes on with numbers that mean nothing."""

    monkeypatch.setattr("knowledge_graphs.runtime.gpu_watch.APPLE", True)
    said = b"Error: command buffer exited with error status.\n\tInsufficient Memory (00000008:kIOGPUCommandBufferCallbackErrorOutOfMemory)\n"

    def predictor(name: str, config: object):
        def predict(text: str) -> list[tuple[int, int, str]]:
            if name == "partial":
                os.write(2, said)
            return [(0, 3, "Person")]

        return predict

    with pytest.raises(GpuCalculationLost, match="nothing was recorded"):
        run(_spec(["partial", "right"]), "test", tiny_root, iterations=500, task=EntitySpans(predictor))
    assert not (tiny_root / "reports").exists()  # and so the test split is still unused
    assert "Insufficient Memory" in capfd.readouterr().err  # what is printed still reaches the reader
    assert run(_spec(["partial", "right"]), "test", tiny_root, iterations=500, task=EntitySpans(_predictor)).exists()


@pytest.mark.parametrize("descriptor", [1, 2])
def test_the_gpu_watch_notices_the_line_however_it_arrives(descriptor: int, monkeypatch: pytest.MonkeyPatch,
                                                          capfd: pytest.CaptureFixture[str]):
    monkeypatch.setattr("knowledge_graphs.runtime.gpu_watch.APPLE", True)
    with gpu_watch() as check:
        os.write(descriptor, b"command buffer committed\n")
        check()
    with pytest.raises(GpuCalculationLost), gpu_watch():
        os.write(descriptor, b"Error: command buffer exi")  # in two pieces, and after the last check
        os.write(descriptor, b"ted with error status.\n")
    os.write(descriptor, b"after\n")
    shown = capfd.readouterr()
    assert (shown.out, shown.err)[descriptor - 1] == (
        "command buffer committed\nError: command buffer exited with error status.\nafter\n")


def test_a_spec_whose_dataset_holds_another_kind_of_item_is_refused_before_anything_runs(tiny_root: Path):
    path = tiny_root / "benchmarks" / "datasets.yaml"
    cards = yaml.safe_load(path.read_text(encoding="utf-8"))
    cards["datasets"][0]["reader"] = "csv_rows"
    path.write_text(yaml.safe_dump(cards), encoding="utf-8")
    with pytest.raises(RunRefused, match="holds record_to_graph items"):
        run(_spec(["partial", "right"]), "dev", tiny_root, iterations=500, task=EntitySpans(_predictor))


def test_a_run_is_compared_with_an_earlier_one_item_by_item(tiny_root: Path):
    better = {"partial": "right", "right": "right"}
    spec = _spec(["partial", "right"], limit={"statistic": "span_precision", "below": 0.9})
    before = run(spec, "dev", tiny_root, iterations=500, task=EntitySpans(_predictor))
    after = run(spec, "dev", tiny_root, iterations=500, task=EntitySpans(lambda name, config: _predictor(better[name], config)))
    text = write_comparison(before, after, spec, EntitySpans.measure, iterations=500).read_text(encoding="utf-8")
    changed, same = (line.split(" | ") for line in text.splitlines() if line.startswith(("| `partial`", "| `right`")))
    assert changed[1:4] == ["0.0", "100.0", "🟢\u00a0+100.0"] and float(changed[5]) < 0.05 and changed[6].startswith("0.0 → 100.0")
    assert same[1:6] == ["100.0", "100.0", "⚪\u00a00.0", "[0.0, 0.0]", "1.0000"]
    write_indexes(tiny_root)
    assert "[changes](" in (tiny_root / "reports" / "benchmarks" / "tiny" / "README.md").read_text()

    other_items = run(spec.model_copy(update={"items": {"dev": 4}}), "dev", tiny_root, iterations=500, task=EntitySpans(_predictor))
    with pytest.raises(NotComparable, match="did not ask partial about the same"):
        write_comparison(before, other_items, spec, EntitySpans.measure, iterations=500)


def test_the_test_split_is_used_once_per_spec_version(tiny_root: Path):
    spec = _spec(["partial", "right"])
    out = run(spec, "test", tiny_root, iterations=500, task=EntitySpans(_predictor))
    assert (out / "conclusion.md").exists()
    with pytest.raises(RunRefused, match="already used its test split"):
        run(spec, "test", tiny_root, iterations=500, task=EntitySpans(_predictor))
    assert run(_spec(["partial", "right"], version="2"), "test", tiny_root, iterations=500,
               task=EntitySpans(_predictor)).exists()
    index = (tiny_root / "reports" / "benchmarks" / "tiny" / "README.md").read_text()
    assert index.count("| test |") == 2 and "[conclusion](" in index
    assert "| [tiny](tiny/README.md) | 2 | v2: " in (tiny_root / "reports" / "benchmarks" / "README.md").read_text()


def test_a_run_refuses_to_start_when_a_check_fails(tiny_root: Path):
    (tiny_root / "data" / "rows.parquet").write_bytes(b"changed")
    spec = _spec(["partial", "right"])
    assert not dry_run(spec, tiny_root).ok
    with pytest.raises(RunRefused, match="rebuild the fixture"):
        run(spec, "dev", tiny_root, iterations=500, task=EntitySpans(_predictor))


def test_a_technique_runs_only_on_the_groups_it_names_and_each_group_gets_its_own_decision(tiny_root: Path):
    path = tiny_root / "benchmarks" / "datasets.yaml"
    cards = yaml.safe_load(path.read_text(encoding="utf-8"))
    cards["datasets"].append({**cards["datasets"][0], "id": "other"})
    path.write_text(yaml.safe_dump(cards), encoding="utf-8")
    datasets = [{"id": "tiny", "version": "1"}, {"id": "other", "version": "1"}]
    techniques = [{"name": "partial", "labels": {"Person": "PER"}},
                  {"name": "right", "labels": {"Person": "PER"}, "groups": ["other"]}]
    spec = _spec(["partial", "right"], dataset=None, datasets=datasets, items={"dev": 6}, techniques=techniques)
    out = run(spec, "dev", tiny_root, iterations=500, task=EntitySpans(_predictor))
    _record, groups = read_results(out)
    assert [(group["group"], group["items"], group["decision"]["outcome"], group["decision"]["named"]) for group in groups] == [
        ("tiny", 6, "only_one", "partial"), ("other", 6, "best", "right")]
    assert "**other**: right (best)" in (tiny_root / "reports" / "benchmarks" / "tiny" / "README.md").read_text()

    techniques[1]["groups"] = ["elsewhere"]
    with pytest.raises(RunRefused, match="no group called elsewhere"):
        run(_spec(["partial", "right"], techniques=techniques), "dev", tiny_root, iterations=500, task=EntitySpans(_predictor))


def test_a_test_run_waits_for_its_spec_to_be_committed(tiny_root: Path):
    import subprocess

    def git(*arguments: str) -> None:
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *arguments],
                       cwd=tiny_root, check=True, capture_output=True)

    spec = _spec(["partial", "right"])
    path = tiny_root / "benchmarks" / "tiny" / "spec.yaml"
    path.parent.mkdir()
    path.write_text(yaml.safe_dump(spec.model_dump(mode="json", exclude_none=True)), encoding="utf-8")
    git("init", "-q")
    with pytest.raises(RunRefused, match="is not committed as it stands"):
        run(spec, "test", tiny_root, iterations=500, task=EntitySpans(_predictor))
    git("add", "benchmarks/tiny/spec.yaml")
    git("commit", "-q", "-m", "spec")
    assert (run(spec, "test", tiny_root, iterations=500, task=EntitySpans(_predictor)) / "conclusion.md").exists()


def test_a_note_written_after_a_run_stands_beside_its_decision(tmp_path: Path):
    folder = tmp_path / "reports" / "benchmarks" / "x1" / "2026-12-23_test"
    folder.mkdir(parents=True)
    decision = {"outcome": "best", "named": "a", "statement": "a is ahead"}
    (folder / "run.json").write_text(json.dumps({"split": "test", "spec_version": "1", "techniques": {},
                                                 "groups": [{"name": "g", "items": 3, "source": "g v1"}]}))
    (folder / "results.json").write_text(json.dumps({"groups": [{"group": "g", "techniques": [], "decision": decision}]}))
    pages = [folder.parents[1] / "README.md", folder.parent / "README.md"]
    write_indexes(tmp_path)
    assert all("a is ahead |" in page.read_text() for page in pages) and read_note(folder) == ""
    (folder / "note.txt").write_text("It won only\nbecause nobody else ran.\n")
    write_indexes(tmp_path)
    assert all("a is ahead<br>⚠️ It won only because nobody else ran. |" in page.read_text() for page in pages)


def test_a_run_that_measured_wrongly_stays_listed_and_decides_nothing(tmp_path: Path):
    bench = tmp_path / "reports" / "benchmarks" / "x1"
    for name, version, ahead in (("2026-12-22_test", "1", "a"), ("2026-12-23_test", "2", "b")):
        (bench / name).mkdir(parents=True)
        decision = {"outcome": "best", "named": ahead, "statement": f"{ahead} is ahead"}
        (bench / name / "run.json").write_text(json.dumps({"split": "test", "spec_version": version, "techniques": {},
                                                           "groups": [{"name": "g", "items": 3, "source": "g v1"}]}))
        (bench / name / "results.json").write_text(json.dumps({"groups": [{"group": "g", "techniques": [], "decision": decision}]}))
    assert [folder.name for folder in valid_test_runs(bench)] == ["2026-12-22_test", "2026-12-23_test"]

    (bench / "2026-12-23_test" / "not_valid.txt").write_text("The memory\nwas full.\n")
    write_indexes(tmp_path)
    assert [folder.name for folder in valid_test_runs(bench)] == ["2026-12-22_test"]
    runs = (bench / "README.md").read_text()
    assert "| ❌ not valid, decides nothing: The memory was full. |" in runs and "b is ahead" not in runs
    assert "| 2 | v1: a is ahead |" in (bench.parent / "README.md").read_text()  # the last run that counts

    (bench / "2026-12-22_test" / "not_valid.txt").write_text("So was this one.")
    write_indexes(tmp_path)
    assert "| 2 | no valid test run yet |" in (bench.parent / "README.md").read_text()
    # The version has still used its test split.
    assert earlier_test_runs(_spec(["a", "b"], id="x1", version="2", control="a"), tmp_path) == ["reports/benchmarks/x1/2026-12-23_test"]


def test_results_from_before_benchmarks_had_groups_still_read(tmp_path: Path):
    old = tmp_path / "reports" / "benchmarks" / "old" / "2026-12-17_test"
    old.mkdir(parents=True)
    (old / "run.json").write_text(json.dumps({
        "split": "test", "spec_version": "1", "dataset": {"id": "d", "version": "1", "items": 5},
        "techniques": {"a": {"seconds_per_1k_tokens": 0.5}}}), encoding="utf-8")
    (old / "results.json").write_text(json.dumps({
        "metric": "strict_span_f1", "techniques": [{"name": "a", "estimate": 0.5}],
        "decision": {"outcome": "best", "named": "a", "statement": "a is ahead"}}), encoding="utf-8")
    (group,) = read_results(old)[1]
    assert (group["group"], group["items"], group["source"], group["techniques"][0]["cost"]) == ("d", 5, "d v1", 0.5)
    write_indexes(tmp_path)
    assert "v1: a is ahead" in (tmp_path / "reports" / "benchmarks" / "README.md").read_text()


def _compared(pairs: list[tuple[str, str, float, bool, bool]], **group: object) -> dict:
    tests = [{"a": a, "b": b, "difference": difference, "ci95": [difference - 0.01, difference + 0.02], "p_holm": 0.01,
              "significant": significant, "equivalent": equivalent} for a, b, difference, significant, equivalent in pairs]
    return {"group": "g", "metric": "b3_f1", "unit": "points", "lower_is_better": False, "comparisons": tests, **group}


def test_head_to_head_ranks_the_techniques_and_reads_along_a_row():
    found = _compared([("low", "high", -0.30, True, False), ("low", "mid", -0.01, False, True), ("high", "mid", 0.29, False, False)],
                      techniques=[{"name": "low", "estimate": 0.5}, {"name": "high", "estimate": 0.8, "within_limit": False},
                                  {"name": "mid", "estimate": 0.51}])
    text = "\n".join(head_to_head(found, "±2.0 points")).replace("\u00a0", " ")
    assert "| 1 | `high` ✗ | 80.0 | – | 🟡 +29.0 | 🟢 +30.0 |" in text
    assert "| 3 | `low` | 50.0 | 🔴 −30.0 | ⚪ −1.0 | – |" in text
    assert "| `high` | `low` | 30.0 | [28.0, 31.0] | 0.0100 | 🟢 better |" in text, "turned, so that better comes first"


def test_head_to_head_says_times_as_factors_and_a_shorter_time_is_better():
    found = _compared([("slow", "fast", 2.0, True, False), ("slow", "near", 0.0, False, True)], unit="log10 ms", lower_is_better=True,
                      metric="typical_ms", techniques=[{"name": "slow", "estimate": 2.0}, {"name": "fast", "estimate": 0.0},
                                                       {"name": "near", "estimate": 2.0}])
    text = "\n".join(head_to_head(found, "a ratio of ×1.26")).replace("\u00a0", " ")
    assert "| # | Technique | Typical time, ms | vs 2 |" in text, "only slow was compared with every other"
    assert "| 1 | `fast` | 1 | 🟢 ÷100 |" in text and "| 3 | `near` | 100 | ⚪ ×1.00 |" in text
    assert "| `fast` | `slow` | 100× | [98×, 105×] | 0.0100 | 🟢 better |" in text
