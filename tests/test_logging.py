"""The one logging setup: step timing, single failure lines with fix hints, redaction."""

from __future__ import annotations

import io
import json
import logging

import pytest

from knowledge_graphs.capabilities.privacy_federation.pii import PIIRedactionPolicy
from knowledge_graphs.runtime.logs import configure_logging, fix_hint, step
from knowledge_graphs.runtime.model_contracts import ModelNotAvailable


@pytest.fixture
def stream():
    buffer = io.StringIO()
    configure_logging("INFO", fmt="text", stream=buffer)
    yield buffer
    configure_logging("WARNING", stream=io.StringIO())


def test_step_logs_start_and_finish_with_the_counts(stream):
    log = logging.getLogger("knowledge_graphs.test")
    with step(log, "extract mentions", provider="gliner") as counts:
        counts["mentions"] = 3
    lines = stream.getvalue().splitlines()
    assert "extract mentions ..." in lines[0] and "provider=gliner" in lines[0]
    assert "extract mentions done in" in lines[1] and "mentions=3" in lines[1]


def test_a_failure_is_logged_once_with_its_fix_and_enclosing_steps_only_note_it(stream):
    log = logging.getLogger("knowledge_graphs.test")

    def load_a_model_that_is_not_cached():
        with step(log, "run"), step(log, "load model"):
            raise ModelNotAvailable("x/y is not cached. Fix: `hf download x/y`")

    pytest.raises(ModelNotAvailable, load_a_model_that_is_not_cached)
    text = stream.getvalue()
    assert text.count("fix: `hf download x/y`") == 1
    assert "load model failed: ModelNotAvailable: x/y is not cached." in text
    assert "run stopped (cause logged above)" in text


def test_known_failures_have_fix_hints():
    class ProviderUnavailable(Exception):
        pass

    assert "ollama serve" in fix_hint(ProviderUnavailable("connection refused"))
    assert "pip install -e ." in fix_hint(ModuleNotFoundError("No module named 'gliner'", name="gliner"))
    assert fix_hint(ValueError("plain")) is None


def test_json_format_redacts_personal_data_but_keeps_identifiers():
    buffer = io.StringIO()
    configure_logging("INFO", fmt="json", stream=buffer, pii_policy=PIIRedactionPolicy())
    try:
        logging.getLogger("knowledge_graphs.test").info(
            "run", extra={"run_id": "run_85251d356e1234567890", "contact": "asha@example.com", "count": 4}
        )
    finally:
        configure_logging("WARNING", stream=io.StringIO())
    payload = json.loads(buffer.getvalue())
    assert payload["run_id"] == "run_85251d356e1234567890"
    assert payload["contact"] == "[REDACTED]"
    assert payload["count"] == 4


def test_configure_logging_rejects_unknown_levels():
    with pytest.raises(ValueError, match="unknown log level"):
        configure_logging("LOUD", stream=io.StringIO())


def test_a_wrapper_of_logged_failures_is_not_logged_again(stream):
    from knowledge_graphs.runtime.model_contracts import MandatoryProviderError

    log = logging.getLogger("knowledge_graphs.test")

    def extract_claims_after_the_llm_fails():
        with step(log, "extract claims"):
            failures = {}
            try:
                with step(log, "claims from llm"):
                    raise RuntimeError("model 'x' not found")
            except RuntimeError as exc:
                failures["llm"] = exc
            raise MandatoryProviderError("claim extraction", failures)

    pytest.raises(MandatoryProviderError, extract_claims_after_the_llm_fails)
    text = stream.getvalue()
    assert text.count("model 'x' not found") == 1
    assert "extract claims stopped (cause logged above)" in text


def test_a_missing_ollama_model_says_to_pull_it():
    from knowledge_graphs.common.http import HTTPError
    from knowledge_graphs.llm import LLM
    from knowledge_graphs.llm.types import ProviderUnavailable

    def transport(url, payload, headers, timeout):
        raise HTTPError(url, 404, '{"error":"model \'qwen3:none\' not found"}')

    llm = LLM("ollama", "qwen3:none", transport=transport)
    with pytest.raises(ProviderUnavailable, match=r"Fix: `ollama pull qwen3:none`"):
        llm.ask("entity_type", text="Ada", mention="Ada", entity_types=["Person"])
