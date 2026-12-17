from __future__ import annotations

import io
import json
import urllib.error
from contextlib import redirect_stdout
from unittest.mock import patch

from knowledge_graphs.cli import construct, doctor
from knowledge_graphs.cli.doctor import Check, format_report, run_doctor
from knowledge_graphs.runtime.services import ServiceSettings


def _all_ok():
    names = ("python", "packages", "models", "ollama", "neo4j", "memgraph", "ladybug")
    return [Check(name, "ok", f"{name} fine") for name in names]


def test_failure_lines_carry_the_fix_command():
    report = format_report(
        [Check("ollama", "fail", "not reachable", "`ollama serve`"), Check("python", "ok", "3.12")]
    )
    assert "0 warning(s), 1 failed" in report
    assert "fix: `ollama serve`" in report


def test_unreachable_ollama_fails_with_serve_and_pull():
    with patch("knowledge_graphs.runtime.ollama.get_json", side_effect=urllib.error.URLError("refused")):
        result = doctor.check_ollama(ServiceSettings(), timeout=0.1)
    assert result.status == "fail"
    assert "ollama serve" in result.fix and "ollama pull" in result.fix


def test_missing_ollama_model_names_the_pull_command():
    with patch("knowledge_graphs.runtime.ollama.ollama_tags", return_value={"other:1b": {}}):
        result = doctor.check_ollama(ServiceSettings(ollama_model="qwen3:1.7b-q4_K_M"), timeout=0.1)
    assert result.status == "fail"
    assert result.fix.startswith("`ollama pull qwen3:1.7b-q4_K_M`")


def test_missing_model_names_the_download_command():
    from knowledge_graphs.runtime import model_contracts

    def snapshot(repo_id):
        if repo_id == "dslim/bert-base-NER":
            raise model_contracts.ModelNotAvailable(repo_id)
        return "/cache"

    with patch.object(model_contracts, "local_snapshot", side_effect=snapshot):
        result = doctor.check_models()
    assert result.status == "fail"
    assert result.fix == "hf download dslim/bert-base-NER"


def test_an_unreachable_graph_store_is_a_warning_not_a_failure():
    result = doctor.check_memgraph(ServiceSettings(memgraph_uri="bolt://localhost:1"), timeout=0.2)
    assert result.status == "warn"
    assert "docker compose" in result.fix


def test_exit_code_and_json_via_the_construct_entry_point():
    stream = io.StringIO()
    with patch.object(doctor, "run_doctor", return_value=_all_ok()), redirect_stdout(stream):
        exit_code = construct.main(["doctor", "--json"])
    assert exit_code == 0
    assert {row["name"] for row in json.loads(stream.getvalue())} >= {"ollama", "models", "neo4j"}

    failing = [*_all_ok()[:-1], Check("ladybug", "fail", "broken", "reinstall")]
    with patch.object(doctor, "run_doctor", return_value=failing), redirect_stdout(io.StringIO()):
        assert doctor.main([]) == 1


def test_run_doctor_runs_every_check_once():
    calls = []

    def record(name):
        def check(*_args, **_kwargs):
            calls.append(name)
            return Check(name, "ok", "")

        return check

    names = ("check_python", "check_packages", "check_models", "check_ollama", "check_neo4j",
             "check_memgraph", "check_ladybug")
    patches = [patch.object(doctor, name, side_effect=record(name)) for name in names]
    for item in patches:
        item.start()
    try:
        results = run_doctor(ServiceSettings())
    finally:
        for item in patches:
            item.stop()
    assert calls == list(names)
    assert len(results) == len(names)
