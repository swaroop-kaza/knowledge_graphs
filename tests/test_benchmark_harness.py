"""The benchmark harness: it only orchestrates, applies the decision rule as written, and records every run."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import pytest
import yaml

from knowledge_graphs.benchmarks.analysis import analyse
from knowledge_graphs.benchmarks.runner import RunRefused, dry_run, run
from knowledge_graphs.benchmarks.spec import BenchmarkSpec, load_spec
from knowledge_graphs.benchmarks.tasks import TechniqueCheck, check_technique, variant_for
from knowledge_graphs.common.files import file_digest

ROOT = Path(__file__).resolve().parents[1]
HARNESS = ROOT / "src" / "knowledge_graphs" / "benchmarks"
MODEL_LIBRARIES = {
    "torch", "transformers", "spacy", "gliner", "sentence_transformers", "sklearn", "numpy", "scipy",
    "ollama", "mlx", "mlx_lm", "pykeen", "torch_geometric", "huggingface_hub",
}
SCORING_NAME = re.compile(r"f1|precision|recall|accuracy|score|bootstrap|permutation|interval|p_value|holm")


def test_the_harness_imports_no_model_library_and_defines_no_scoring_function():
    for path in sorted(HARNESS.glob("*.py")):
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


def test_every_committed_spec_loads_and_names_registered_techniques_for_its_task():
    for path in sorted((ROOT / "benchmarks").glob("*/spec.yaml")):
        spec = load_spec(ROOT, path.parent.name)
        for entry in spec.techniques:
            variant_for(entry.name, spec.task)  # raises for an unknown or unsuitable technique


def test_a_dry_run_names_unregistered_and_unsuitable_techniques():
    assert "no variant named" in check_technique("no_such_technique", "entity_spans").problems[0]
    assert "needs an entity_extraction" in check_technique("direct_table_mapper", "entity_spans").problems[0]


def _rows(tp: list[int]) -> list[list[int]]:
    """One gold and one predicted span per item; ``tp`` says whether the prediction was right."""

    return [[hit, hit, 1, 1] for hit in tp]


def test_a_technique_ahead_of_every_other_after_holm_is_named_best():
    n = 200
    spec = _spec(["c", "b", "a"])
    rows = {"a": _rows([1] * n), "b": _rows([1, 0] * (n // 2)), "c": _rows([0] * n)}
    analysis = analyse(spec, rows, iterations=2000)
    assert (analysis.decision.outcome, analysis.decision.named) == ("best", "a")
    assert all(comparison.significant for comparison in analysis.comparisons)


def test_equivalent_leaders_name_the_simplest():
    rows = _rows([1, 0, 1, 1] * 50)
    analysis = analyse(_spec(["simple", "complex"]), {"simple": rows, "complex": rows}, iterations=2000)
    assert (analysis.decision.outcome, analysis.decision.named) == ("equivalent", "simple")


def test_a_small_unclear_difference_is_reported_as_no_difference_detected():
    spec = _spec(["a", "b"])
    rows = {"a": _rows([1] * 6 + [0] * 4), "b": _rows([1] * 4 + [0] * 6)}
    decision = analyse(spec, rows, iterations=2000).decision
    assert (decision.outcome, decision.named) == ("no_difference_detected", None)
    assert "no difference detected at this sample size" in decision.statement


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
        "knowledge_graphs.benchmarks.runner.check_technique",
        lambda name, task: TechniqueCheck(name, {"stand-in/model": "0123456789abcdef"}),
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
    out = run(spec, "dev", tiny_root, iterations=500, predictor_factory=_predictor)

    record = json.loads((out / "run.json").read_text())
    assert record["dataset"]["items"] == 10 and record["split"] == "dev"
    assert record["techniques"]["crashes"]["failures"] == 10
    assert record["models"]["right"] == {"stand-in/model": "0123456789abcdef"}
    assert {"commit", "dirty"} <= set(record["git"]) and record["machine"]["chip"]

    items = [json.loads(line) for line in (out / "items.jsonl").read_text().splitlines()]
    assert len(items) == 10 and "text" not in items[0]
    assert items[0]["techniques"]["right"]["counts"] == [1, 1, 1, 1]  # the unmapped "Verb" is not scored
    assert items[0]["techniques"]["partial"]["counts"] == [0, 1, 1, 1]
    assert items[0]["techniques"]["crashes"]["counts"] == [0, 0, 0, 1]

    results = json.loads((out / "results.json").read_text())
    assert results["decision"]["named"] == "right"
    assert "| `right` |" in (out / "report.md").read_text()
    assert not (out / "conclusion.md").exists()


def test_a_spec_whose_dataset_holds_another_kind_of_item_is_refused_before_anything_runs(tiny_root: Path):
    path = tiny_root / "benchmarks" / "datasets.yaml"
    cards = yaml.safe_load(path.read_text(encoding="utf-8"))
    cards["datasets"][0]["reader"] = "csv_rows"
    path.write_text(yaml.safe_dump(cards), encoding="utf-8")
    with pytest.raises(RunRefused, match="holds record_to_graph items"):
        run(_spec(["partial", "right"]), "dev", tiny_root, iterations=500, predictor_factory=_predictor)


def test_the_test_split_is_used_once_per_spec_version(tiny_root: Path):
    spec = _spec(["partial", "right"])
    out = run(spec, "test", tiny_root, iterations=500, predictor_factory=_predictor)
    assert (out / "conclusion.md").exists()
    with pytest.raises(RunRefused, match="already used its test split"):
        run(spec, "test", tiny_root, iterations=500, predictor_factory=_predictor)
    assert run(_spec(["partial", "right"], version="2"), "test", tiny_root, iterations=500,
               predictor_factory=_predictor).exists()
    index = (tiny_root / "reports" / "benchmarks" / "tiny" / "README.md").read_text()
    assert index.count("| test |") == 2 and "[conclusion](" in index
    assert "| [tiny](tiny/README.md) | 2 | v2: " in (tiny_root / "reports" / "benchmarks" / "README.md").read_text()


def test_a_run_refuses_to_start_when_a_check_fails(tiny_root: Path):
    (tiny_root / "data" / "rows.parquet").write_bytes(b"changed")
    spec = _spec(["partial", "right"])
    assert not dry_run(spec, tiny_root).ok
    with pytest.raises(RunRefused, match="rebuild the fixture"):
        run(spec, "dev", tiny_root, iterations=500, predictor_factory=_predictor)
