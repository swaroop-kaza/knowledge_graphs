import os
import shutil
import subprocess
import sys

import yaml

from knowledge_graphs.research.catalog import build, build_backlog, validate_conclusions

from ..conftest import ROOT, TAXONOMY
from .docx_builder import write_appendix

CONCLUSIONS = ROOT / "catalog" / "conclusions.yaml"


def test_every_conclusion_is_backed_by_live_evidence(generated_insights, catalog_ids):
    conclusions = yaml.safe_load(CONCLUSIONS.read_text())
    assert conclusions["conclusions"], "the atlas needs conclusions to explain"
    assert validate_conclusions(conclusions, generated_insights, catalog_ids) == []


def test_validate_conclusions_catches_drift(generated_insights, catalog_ids):
    broken = {"conclusions": [{
        "id": "x", "title": "t", "claim": "c", "implication": "i",
        "evidence": [{"path": ["capabilities", "no_such_capability", "trend"], "label": "l", "format": "x"},
                     {"path": ["totals", "sources"], "label": "l", "format": "percent"}],
        "sources": ["s00000000000"],
    }]}
    problems = validate_conclusions(broken, generated_insights, catalog_ids)
    assert any("does not resolve" in p for p in problems)
    assert any("not pct|int|x" in p for p in problems)
    assert any("unknown source ids" in p for p in problems)


def test_backlog_unblocks_dependents_once_dependencies_are_implemented(taxonomy, generated_insights):
    planned = {c.id: {"status": "planned", "techniques_done": []} for c in taxonomy.capabilities}
    rows = {r["capability"]: r for r in build_backlog(taxonomy, generated_insights, planned)}
    roots = {c.id for c in taxonomy.capabilities if not c.data.get("depends_on")}
    assert {cid for cid, r in rows.items() if r["ready"]} == roots
    assert "graph_data_model" in rows["ontology_schema"]["blocked_by"]

    done = dict(planned, graph_data_model={"status": "implemented", "techniques_done": []})
    rows = {r["capability"]: r for r in build_backlog(taxonomy, generated_insights, done)}
    assert not rows["graph_data_model"]["ready"], "implemented capabilities leave the ready list"
    assert rows["ontology_schema"]["ready"]


def _project(tmp_path):
    """A throwaway project root: the real taxonomy, no conclusions, one tiny appendix."""
    (tmp_path / "catalog").mkdir(parents=True)
    shutil.copy(TAXONOMY, tmp_path / "catalog" / "taxonomy.yaml")
    (tmp_path / "catalog" / "conclusions.yaml").write_text("conclusions: []\n")
    write_appendix(tmp_path / "research" / "Appendix A1  Papers.docx", [
        ("title", "Papers"),
        ("heading", "2019 (2 papers)"),
        ("entry", "A Re-evaluation of Knowledge Graph Completion Methods · ACL · 198 citations", "https://doi.org/1"),
        ("entry", "Knowledge graph embedding with RotatE · ICLR · 900 citations", "https://doi.org/2"),
        ("heading", "2026 (3 papers)"),
        ("entry", "GraphRAG for multi-hop question answering · arXiv", "https://doi.org/3"),
        ("entry", "LLM-based knowledge graph construction from documents · arXiv", "https://doi.org/4"),
        # Fits no capability: its word pairs all tie at one, which exposes any hash-order dependence.
        ("entry", "Agritech carbon-neutral genetech ai-safety startup roundup · arXiv", "https://doi.org/5"),
    ])
    return tmp_path


def _outputs(root):
    paths = [*sorted((root / "catalog" / "generated").rglob("*")), *sorted((root / "atlas" / "data").iterdir())]
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in paths if p.is_file()}


def test_build_is_deterministic_and_reports_new_research(tmp_path):
    root = _project(tmp_path)
    first = build(root)
    assert first["diff"]["baseline"] is True
    assert first["manifest"]["sources"] == 5
    baseline_run = _outputs(root)

    second = build(root)
    assert second["diff"]["new"] == 0 and second["diff"]["compared_with"] == "previous build"
    diffed_run = _outputs(root)
    # Only the intake section changes once a baseline exists...
    changed = {name for name in baseline_run if baseline_run[name] != diffed_run[name]}
    assert changed <= {"catalog/generated/intake_report.md", "atlas/data/atlas.json"}
    # ...and from then on unchanged inputs give byte-identical outputs.
    build(root)
    assert _outputs(root) == diffed_run

    write_appendix(root / "research" / "Appendix B  Repos.docx", [
        ("title", "Repos"),
        ("heading", "Most starred (1)"),
        ("entry", "pykeen/pykeen · 2,055 stars · Python — knowledge graph embeddings", "https://github.com/pykeen/pykeen"),
    ])
    third = build(root)
    assert third["diff"]["new"] == 1
    assert third["diff"]["by_capability"].get("kg_embedding") == 1
    report = (root / "catalog" / "generated" / "intake_report.md").read_text()
    assert "1 new sources" in report and "Knowledge graph embeddings" in report


def test_intake_diff_counts_new_removed_and_retagged(taxonomy):
    from knowledge_graphs.research.catalog import intake_diff
    from knowledge_graphs.research.classify import classify_all

    from .test_classify import src

    kept = src("A Unified Framework for Rank-based Evaluation Metrics for Link Prediction")
    added = src("GraphRAG over enterprise documents")
    results = classify_all(taxonomy, [kept, added])
    previous = {
        # Same capabilities as now, but before the taxonomy learned the ranking_metrics technique for it.
        kept.id: {"id": kept.id, "capabilities": results[kept.id].capabilities, "techniques": []},
        "s00000000000": {"id": "s00000000000", "capabilities": ["graphrag"]},
    }
    status = {c.id: {"status": "planned"} for c in taxonomy.capabilities}
    diff = intake_diff(previous, [kept, added], results, taxonomy, status)
    assert (diff["new"], diff["removed"], diff["reclassified"]) == (1, 1, 1)
    assert diff["by_capability"] == {"graphrag": 1}
    assert "graphrag" in diff["planned_with_new_evidence"]


def test_build_output_does_not_depend_on_the_hash_seed(tmp_path):
    outputs = []
    for seed in ("1", "2"):
        root = _project(tmp_path / seed)
        env = {**os.environ, "PYTHONHASHSEED": seed, "PYTHONPATH": str(ROOT / "src")}
        subprocess.run([sys.executable, "-m", "knowledge_graphs.research", "build", "--root", str(root)],
                       env=env, check=True, capture_output=True)
        outputs.append(_outputs(root))
    insights = outputs[0]["catalog/generated/insights.json"].decode()
    assert '"agritech carbon-neutral",\n   1' in insights, "fixture should produce tied unmatched terms"
    assert outputs[0] == outputs[1]


def test_next_prints_ready_capabilities_with_their_missing_techniques(capsys):
    from knowledge_graphs.research.__main__ import main

    assert main(["next", "--limit", "2"]) == 0
    out = capsys.readouterr().out
    assert "unfinished capabilities are ready to work on" in out
    assert out.count("still to implement:") == 2


def test_next_explains_how_to_fix_missing_insights(tmp_path, capsys):
    from knowledge_graphs.research.__main__ import main

    (tmp_path / "catalog").mkdir()
    shutil.copy(TAXONOMY, tmp_path / "catalog" / "taxonomy.yaml")
    assert main(["next", "--root", str(tmp_path)]) == 1
    assert "make research" in capsys.readouterr().err
