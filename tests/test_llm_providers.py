"""The LLM layer: provider plugins, per-provider parameter YAML, per-family prompts, single answers."""

from __future__ import annotations

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from knowledge_graphs.llm import (
    CANONICAL_PARAMS,
    LLM,
    ConfigError,
    Message,
    OutputError,
    ProviderUnavailable,
    get_implementation,
    load_prompt,
    load_provider_spec,
    model_profiles,
    provider_implementation,
    provider_names,
    task_names,
)
from knowledge_graphs.llm.__main__ import main as llm_cli
from knowledge_graphs.llm.config import search_path
from knowledge_graphs.llm.prompts import OUTPUT_KINDS, OutputSpec, prompt_families
from knowledge_graphs.llm.providers.base import ProviderImplementation
from knowledge_graphs.llm.testing import ScriptedProvider, scripted_llm, sequence_reply

ROOTS = search_path()
RELATION = {
    "text": "INCIDENT-1042 affected Recommendation API on 2026-07-09.",
    "source": "INCIDENT-1042",
    "target": "Recommendation API",
    "relation_types": ["AFFECTED", "OWNS"],
}
SAMPLE_INPUTS: dict[str, dict[str, Any]] = {
    "relation_type": RELATION,
    "entity_type": {"text": RELATION["text"], "mention": "Recommendation API", "entity_types": ["Incident", "System"]},
    "entity_label": {"text": RELATION["text"], "seed_labels": ["Person", "System"], "proposed": ["Incident"]},
    "next_entity": {"text": RELATION["text"], "found": ["INCIDENT-1042"]},
    "relation_statement": {
        "text": RELATION["text"],
        "statements": ["INCIDENT-1042 AFFECTED Recommendation API", "Recommendation API AFFECTED INCIDENT-1042"],
    },
    "community_summary": {"facts": ["INCIDENT-1042 affected Recommendation API."]},
    "text_to_query": {
        "language": "Cypher", "graph": "Incident: name (text)", "stored": ["'INCIDENT-1042' is Incident.name"],
        "examples": "MATCH (a:Incident) RETURN a.name", "feedback": "", "question": "Which incidents are there?",
    },
    "answer_from_memory": {"question": "What was affected?"},
    "answer_from_context": {"context": "[1] INCIDENT-1042 affected Recommendation API.", "question": "What was affected?"},
    "term_request": {"measures": ["revenue: what customers paid"], "dimensions": ["genre: the style of a track"], "stored": "(none)",
                     "examples": ["revenue by genre top 3"], "feedback": "", "question": "Which genre earns most?"},
    "claim_verdict": {"context": "Ada works at Acme.", "single_valued": "works at", "claim": "Ada works at Beta."},
    "fact_still_true": {"text": "Ada left Acme.", "statement": "Ada works at Acme"},
}
KEYS = {
    "OPENAI_API_KEY": "k-openai",
    "AZURE_OPENAI_API_KEY": "k-azure",
    "AZURE_OPENAI_ENDPOINT": "https://res.openai.azure.com",
    "ANTHROPIC_API_KEY": "k-anthropic",
    "GEMINI_API_KEY": "k-gemini",
    "CO_API_KEY": "k-cohere",
    "MISTRAL_API_KEY": "k-mistral",
}


class Capture:
    """A transport that records the request and returns a canned reply."""

    def __init__(self, reply: Any) -> None:
        self.reply = reply
        self.url = ""
        self.payload: dict[str, Any] = {}
        self.headers: dict[str, str] = {}

    def __call__(self, url: str, payload: dict[str, Any], headers: dict[str, str], timeout: float) -> Any:
        self.url, self.payload, self.headers = url, payload, headers
        return self.reply


def _openai_reply(text: str) -> dict[str, Any]:
    return {"choices": [{"message": {"content": text}, "finish_reason": "stop"}]}


class ConfigFilesTests(unittest.TestCase):
    def test_every_provider_yaml_loads_and_names_a_registered_implementation(self) -> None:
        names = provider_names(ROOTS)
        for expected in ("ollama", "mlx", "transformers", "llama_cpp", "openai", "anthropic", "gemini", "bedrock"):
            self.assertIn(expected, names)
        for name in names:
            with self.subTest(provider=name):
                spec = load_provider_spec(name, ROOTS)
                self.assertTrue(issubclass(get_implementation(spec.implementation), ProviderImplementation))
                self.assertLessEqual(set(spec.parameters) | set(spec.emulated), set(CANONICAL_PARAMS))
                self.assertIn("temperature", spec.parameters, "every provider can set a temperature")

    def test_every_model_family_file_is_valid_and_there_is_a_default(self) -> None:
        families = [profile.family for profile in model_profiles(ROOTS)]
        self.assertIn("default", families)
        self.assertEqual(len(families), len(set(families)))

    def test_a_choice_prompt_that_shows_examples_shows_one_where_nothing_fits(self) -> None:
        """Without one, the default model said "none" to 5 questions in 100 whose answer it was (M1, development data)."""
        for task in task_names(ROOTS):
            for family in prompt_families(task, ROOTS):
                prompt = load_prompt(task, [family], ROOTS)
                shown = [message.content.strip() for message in prompt.render(SAMPLE_INPUTS[task]) if message.role == "assistant"]
                if prompt.output.kind == "label" and shown:
                    with self.subTest(task=task, family=family):
                        self.assertIn(prompt.output.none, shown)
                        self.assertGreater(len(set(shown)), 1, "and one where something does")

    def test_every_prompt_renders_for_every_family_and_asks_for_one_value_not_json(self) -> None:
        self.assertEqual(set(task_names(ROOTS)), set(SAMPLE_INPUTS))
        for task in task_names(ROOTS):
            for family in prompt_families(task, ROOTS):
                with self.subTest(task=task, family=family):
                    prompt = load_prompt(task, [family], ROOTS)
                    self.assertEqual(prompt.family, family)
                    self.assertIn(prompt.output.kind, OUTPUT_KINDS)
                    messages = prompt.render(SAMPLE_INPUTS[task])
                    self.assertEqual(messages[-1].role, "user")
                    for message in messages:
                        self.assertNotIn("{", message.content, "every placeholder is filled")
                        self.assertNotIn("json", message.content.lower(), "single answers, not structured output")


class ModelFamilyTests(unittest.TestCase):
    def test_model_ids_resolve_to_their_family(self) -> None:
        cases = {
            "qwen3:1.7b-q4_K_M": "qwen3",
            "mlx-community/Qwen3-1.7B-4bit": "qwen3",
            "deepseek-r1:7b": "deepseek_r1",
            "deepseek-ai/DeepSeek-R1-Distill-Qwen-7B": "deepseek_r1",
            "llama3.1:8b": "llama3",
            "google/gemma-3-4b-it": "gemma",
            "gpt-4o-mini": "gpt",
            "o3-mini": "openai_reasoning",
            "gpt-5": "openai_reasoning",
            "claude-sonnet-4-5": "claude",
            "gemini-2.5-flash": "gemini",
            "granite3.3:8b": "default",
        }
        for model, family in cases.items():
            with self.subTest(model=model):
                self.assertEqual(scripted_llm(lambda _m: "", model=model).profile.family, family)

    def test_prompt_file_is_chosen_per_family(self) -> None:
        self.assertEqual(scripted_llm(lambda _m: "", model="qwen3:1.7b").plan("relation_type", **RELATION).prompt, "relation_type@1/qwen3")
        self.assertEqual(scripted_llm(lambda _m: "", model="claude-sonnet-4-5", provider="anthropic").plan("relation_type", **RELATION).prompt, "relation_type@1/claude")
        self.assertEqual(scripted_llm(lambda _m: "", model="llama3.1:8b").plan("relation_type", **RELATION).prompt, "relation_type@1/default")

    def test_gemma_has_no_system_turn(self) -> None:
        plan = scripted_llm(lambda _m: "", model="gemma3:4b").plan("entity_type", **SAMPLE_INPUTS["entity_type"])
        self.assertEqual([m.role for m in plan.messages], ["user"])
        self.assertIn("You classify entity mentions", plan.messages[0].content)

    def test_qwen3_turns_thinking_off_the_way_each_provider_needs(self) -> None:
        plan = scripted_llm(lambda _m: "", model="qwen3:1.7b").plan("relation_type", **RELATION)
        self.assertTrue(plan.messages[-1].content.endswith("/no_think"))
        self.assertFalse(plan.native_params["think"])
        self.assertEqual(plan.native_params["options"]["top_k"], 20)

    def test_reasoning_model_answer_is_read_after_its_thinking(self) -> None:
        llm = scripted_llm(lambda _m: "<think>Incident affects the API...</think>\nLet me answer.\nAFFECTED", model="deepseek-r1:7b")
        answer = llm.ask("relation_type", **RELATION)
        self.assertEqual(answer.value, "AFFECTED")
        self.assertEqual(answer.params["max_tokens"], 2048, "reasoning needs room: forced by the family")

    def test_openai_reasoning_models_drop_sampling_they_reject(self) -> None:
        plan = scripted_llm(lambda _m: "", provider="openai", model="o3-mini").plan("relation_type", **RELATION)
        self.assertNotIn("temperature", plan.native_params)
        self.assertIn("temperature", plan.dropped_params)
        self.assertEqual(plan.native_params["max_completion_tokens"], 4096)


class ProviderPayloadTests(unittest.TestCase):
    def _llm(self, provider: str, model: str, reply: Any, **kwargs: Any) -> tuple[LLM, Capture]:
        capture = Capture(reply)
        return LLM(provider, model, transport=capture, **kwargs), capture

    def test_ollama_sends_options_and_one_unstreamed_reply(self) -> None:
        llm, capture = self._llm("ollama", "qwen3:1.7b-q4_K_M", {"message": {"content": "AFFECTED"}})
        self.assertEqual(llm.ask("relation_type", **RELATION).value, "AFFECTED")
        self.assertEqual(capture.url, "http://localhost:11434/api/chat")
        self.assertEqual(capture.payload["options"]["num_predict"], 16)
        self.assertEqual(capture.payload["options"]["num_ctx"], 4096, "prompt-level ollama override")
        self.assertFalse(capture.payload["stream"])
        self.assertNotIn("format", capture.payload, "no structured output")

    @patch.dict(os.environ, KEYS)
    def test_openai_spells_max_tokens_its_way_and_drops_top_k(self) -> None:
        llm, capture = self._llm("openai", "gpt-4o-mini", _openai_reply("AFFECTED"), sampling={"top_k": 5})
        answer = llm.ask("relation_type", **RELATION)
        self.assertEqual(capture.url, "https://api.openai.com/v1/chat/completions")
        self.assertEqual(capture.headers["Authorization"], "Bearer k-openai")
        self.assertEqual(capture.payload["max_completion_tokens"], 16)
        self.assertEqual(capture.payload["n"], 1)
        self.assertNotIn("top_k", capture.payload)
        self.assertIn("top_k", answer.dropped_params)
        self.assertNotIn("response_format", capture.payload)

    @patch.dict(os.environ, KEYS)
    def test_azure_puts_the_deployment_in_the_url(self) -> None:
        _llm, capture = self._llm("azure_openai", "my-gpt4o", _openai_reply("AFFECTED"))
        _llm.ask("relation_type", **RELATION)
        self.assertEqual(
            capture.url, "https://res.openai.azure.com/openai/deployments/my-gpt4o/chat/completions?api-version=2024-10-21"
        )
        self.assertEqual(capture.headers["api-key"], "k-azure")

    @patch.dict(os.environ, KEYS)
    def test_anthropic_takes_system_separately_and_one_of_temperature_or_top_p(self) -> None:
        llm, capture = self._llm(
            "anthropic", "claude-sonnet-4-5", {"content": [{"type": "text", "text": "AFFECTED"}]}, sampling={"top_p": 0.9}
        )
        answer = llm.ask("relation_type", **RELATION)
        self.assertEqual(capture.url, "https://api.anthropic.com/v1/messages")
        self.assertEqual(capture.headers["x-api-key"], "k-anthropic")
        self.assertEqual(capture.headers["anthropic-version"], "2023-06-01")
        self.assertIn("You label relationships", capture.payload["system"])
        self.assertEqual([m["role"] for m in capture.payload["messages"]], ["user"])
        self.assertIn("<relation_types>", capture.payload["messages"][0]["content"])
        self.assertNotIn("top_p", capture.payload)
        self.assertIn("top_p", answer.dropped_params)

    @patch.dict(os.environ, KEYS)
    def test_gemini_uses_generation_config_and_one_candidate(self) -> None:
        reply = {"candidates": [{"content": {"parts": [{"text": "thinking", "thought": True}, {"text": "AFFECTED"}]}}]}
        llm, capture = self._llm("gemini", "gemini-2.5-flash", reply, sampling={"top_k": 7})
        self.assertEqual(llm.ask("relation_type", **RELATION).value, "AFFECTED")
        self.assertTrue(capture.url.endswith("/models/gemini-2.5-flash:generateContent"))
        config = capture.payload["generationConfig"]
        self.assertEqual((config["candidateCount"], config["topK"], config["maxOutputTokens"]), (1, 7, 2048))
        self.assertIn("systemInstruction", capture.payload)

    @patch.dict(os.environ, KEYS)
    def test_cohere_and_mistral_use_their_own_parameter_names(self) -> None:
        llm, capture = self._llm(
            "cohere", "command-r", {"message": {"content": [{"type": "text", "text": "AFFECTED"}]}}, sampling={"top_p": 0.5, "top_k": 3}
        )
        llm.ask("relation_type", **RELATION)
        self.assertEqual((capture.payload["p"], capture.payload["k"]), (0.5, 3))
        llm, capture = self._llm("mistral", "mistral-small-latest", _openai_reply("AFFECTED"), sampling={"seed": 7})
        llm.ask("relation_type", **RELATION)
        self.assertEqual(capture.payload["random_seed"], 7)

    def test_bedrock_converse_request_shape(self) -> None:
        reply = {"output": {"message": {"content": [{"text": "AFFECTED"}]}}, "stopReason": "end_turn"}
        llm, capture = self._llm("bedrock", "anthropic.claude-3-5-haiku-20241022-v1:0", reply, sampling={"top_k": 10})
        self.assertEqual(llm.ask("relation_type", **RELATION).value, "AFFECTED")
        self.assertEqual(capture.url, "bedrock:converse")
        self.assertEqual(capture.payload["inferenceConfig"]["maxTokens"], 16)
        self.assertEqual(capture.payload["additionalModelRequestFields"]["top_k"], 10)
        self.assertEqual(capture.payload["system"][0]["text"][:21], "You label relationshi")

    def test_missing_api_key_is_reported_not_sent(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            llm = LLM("openai", "gpt-4o-mini", transport=Capture(_openai_reply("x")))
            with self.assertRaises(ProviderUnavailable):
                llm.ask("relation_type", **RELATION)

    def test_out_of_range_and_unknown_parameters_fail_loudly(self) -> None:
        with self.assertRaises(ConfigError):
            LLM("anthropic", "claude-sonnet-4-5", sampling={"temperature": 1.5}).plan("relation_type", **RELATION)
        with self.assertRaises(ConfigError):
            LLM("ollama", "qwen3:1.7b", sampling={"temprature": 0.1})
        with self.assertRaises(ConfigError):
            LLM("openai", "gpt-4o-mini", sampling={"top_k": 5}, strict_params=True).plan("relation_type", **RELATION)

    def test_local_provider_refuses_to_download_by_default(self) -> None:
        with self.assertRaises(ProviderUnavailable):
            LLM("mlx", "not/a-local-path").generate([Message("user", "hi")])

    def test_emulated_stop_cuts_the_reply(self) -> None:
        llm = LLM("mlx", "local-model", implementation=ScriptedProvider(lambda _m: "Person<END>ignored"))
        self.assertEqual(llm.generate([Message("user", "x")], sampling={"stop": ["<END>"]}), "Person")
        self.assertNotIn("stop", llm.plan("entity_type", **SAMPLE_INPUTS["entity_type"]).native_params)


class SingleAnswerParsingTests(unittest.TestCase):
    def test_labels_are_matched_loosely_and_returned_canonically(self) -> None:
        for raw in ("affected", "Answer: AFFECTED.", "- `AFFECTED`", '"Affected"'):
            with self.subTest(raw=raw):
                self.assertEqual(scripted_llm(lambda _m, r=raw: r).ask("relation_type", **RELATION).value, "AFFECTED")
        self.assertIsNone(scripted_llm(lambda _m: "NONE").ask("relation_type", **RELATION).value)

    def test_span_answers_are_returned_exactly_as_written_in_the_text(self) -> None:
        answer = scripted_llm(lambda _m: "recommendation api").ask("next_entity", **SAMPLE_INPUTS["next_entity"])
        self.assertEqual(answer.value, "Recommendation API")
        with self.assertRaises(OutputError):
            scripted_llm(lambda _m: "Payments API").ask("next_entity", **SAMPLE_INPUTS["next_entity"])

    def test_invalid_answer_is_retried_then_rejected(self) -> None:
        llm = scripted_llm(sequence_reply(["I think it is AFFECTED because", "AFFECTED"]))
        answer = llm.ask("relation_type", **RELATION)
        self.assertEqual((answer.value, answer.attempts), ("AFFECTED", 2))
        retry_turn = llm.implementation.calls[1][0][-1]  # type: ignore[attr-defined]
        self.assertIn("Reply with exactly one of: AFFECTED, OWNS, or NONE", retry_turn.content)
        with self.assertRaises(OutputError):
            scripted_llm(lambda _m: "maybe").ask("relation_type", **RELATION)

    def test_the_name_of_an_unlisted_type_means_that_none_fits(self) -> None:
        for replies, value, unlisted, attempts in (
            (["Event", "Event"], None, "Event", 2),
            (["Work of Art.", "I cannot choose one of these types here"], None, "Work of Art", 2),
            (["Event", "System"], "System", None, 2),  # the second question still comes first
            (["NONE"], None, None, 1),
        ):
            with self.subTest(replies=replies):
                answer = scripted_llm(sequence_reply(replies)).ask("entity_type", **SAMPLE_INPUTS["entity_type"])
                self.assertEqual((answer.value, answer.unlisted, answer.attempts), (value, unlisted, attempts))

    def test_a_reply_that_names_no_other_type_is_still_no_answer(self) -> None:
        asked = SAMPLE_INPUTS["entity_type"]
        for reply in (str(asked["mention"]), "a System, probably", "it does not say what this is", ""):
            with self.subTest(reply=reply), self.assertRaises(OutputError):
                scripted_llm(lambda _m, r=reply: r).ask("entity_type", **asked)

    def test_only_a_prompt_that_says_so_reads_an_unlisted_label_as_none(self) -> None:
        with self.assertRaises(OutputError) as raised:
            scripted_llm(lambda _m: "MANAGES").ask("relation_type", **RELATION)
        self.assertIn("MANAGES", str(raised.exception))
        with self.assertRaises(ConfigError):
            OutputSpec.from_mapping({"kind": "boolean", "unlisted": "none"}, where="here")

    def test_text_answers_are_bounded(self) -> None:
        self.assertEqual(scripted_llm(lambda _m: "Error Code").ask("entity_label", **SAMPLE_INPUTS["entity_label"]).value, "Error Code")
        with self.assertRaises(OutputError):
            scripted_llm(lambda _m: "a very long label with many words").ask("entity_label", **SAMPLE_INPUTS["entity_label"])


class PluginTests(unittest.TestCase):
    def test_a_project_can_add_a_provider_family_prompt_and_implementation(self) -> None:
        @provider_implementation("echo_first_choice")
        class EchoFirstChoice(ProviderImplementation):
            def complete(self, model, messages, params, *, template_kwargs=None):  # type: ignore[no-untyped-def]
                self.last_params = params
                return "AFFECTED"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "providers").mkdir()
            (root / "providers" / "acme.yaml").write_text(
                "provider: acme\nimplementation: echo_first_choice\nparameters:\n  temperature: sampling.temp\n",
                encoding="utf-8",
            )
            (root / "models").mkdir()
            (root / "models" / "acme_lm.yaml").write_text("family: acme_lm\nmatch: ['^acme-']\npriority: 50\n", encoding="utf-8")
            (root / "prompts" / "relation_type").mkdir(parents=True)
            (root / "prompts" / "relation_type" / "acme_lm.yaml").write_text(
                "extends: default\nsampling: {temperature: 0.3}\n", encoding="utf-8"
            )
            llm = LLM("acme", "acme-1", config_dirs=[root])
            answer = llm.ask("relation_type", **RELATION)
        self.assertEqual((answer.value, answer.prompt, answer.family), ("AFFECTED", "relation_type@1/acme_lm", "acme_lm"))
        self.assertEqual(llm.implementation.last_params, {"sampling": {"temp": 0.3}})  # type: ignore[attr-defined]
        self.assertIn("max_tokens", answer.dropped_params, "acme has no max_tokens parameter")

    def test_two_implementations_cannot_share_a_name(self) -> None:
        with self.assertRaises(ConfigError):
            provider_implementation("ollama")(type("Other", (ProviderImplementation,), {"complete": lambda *a, **k: ""}))

    def test_cli_lists_and_plans_without_calling_a_model(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(llm_cli(["list"]), 0)
            self.assertEqual(
                llm_cli(["plan", "--provider", "gemini", "--model", "gemma-3-27b-it", "entity_type",
                         "text=Ada works at Acme.", "mention=Acme", "entity_types=Person,Organization"]),
                0,
            )
        text = out.getvalue()
        self.assertIn("anthropic", text)
        self.assertIn('"family": "gemma"', text)
        self.assertIn('"topK": 64', text)


if __name__ == "__main__":
    unittest.main()
