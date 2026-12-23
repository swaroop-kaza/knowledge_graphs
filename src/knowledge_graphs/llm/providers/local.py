"""Implementations that run the model in this process: MLX (Apple Silicon), Hugging Face Transformers, llama.cpp.

Each needs its optional package (``mlx-lm``, ``transformers`` + ``torch``,
``llama-cpp-python``); without it the call raises ``ProviderUnavailable``.
Loaded models are cached per process, keyed by the model path.

Connection keys (from the provider YAML, overridable per ``LLM``):

``model_path``         local directory / file to load instead of the model id
``local_files_only``   never download (the default); a missing path fails
``device``             transformers only: ``cpu``, ``cuda``, ``mps``; unset means the fastest there is
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, ClassVar

from knowledge_graphs.runtime.model_contracts import default_device

from ..registry import provider_implementation
from ..types import Message, ProviderUnavailable
from .base import ProviderImplementation


class _LocalProvider(ProviderImplementation):
    _cache: ClassVar[dict[str, Any]]

    def source(self, model: str) -> str:
        path = str(self.connection.get("model_path") or model)
        if self.connection.get("local_files_only", True) and not Path(path).exists():
            raise ProviderUnavailable(
                f"{self.spec.name}: {path!r} is not a local path and local_files_only is set; "
                "pass connection={'model_path': ...} or set local_files_only: false to allow downloads"
            )
        return path

    def loaded(self, key: str, load: Any) -> Any:
        cache = type(self).__dict__.get("_cache")
        if cache is None:
            cache = {}
            type(self)._cache = cache
        if key not in cache:
            cache[key] = load()
        return cache[key]


def _chat(messages: Sequence[Message]) -> list[dict[str, str]]:
    return [{"role": m.role, "content": m.content} for m in messages]


@provider_implementation("mlx")
class MlxLM(_LocalProvider):
    """``mlx_lm.generate`` with a sampler and logits processors built from the native parameters."""

    def complete(
        self,
        model: str,
        messages: Sequence[Message],
        params: Mapping[str, Any],
        *,
        template_kwargs: Mapping[str, Any] | None = None,
    ) -> str:
        try:
            import mlx.core as mx
            from mlx_lm import generate, load
            from mlx_lm.sample_utils import make_logits_processors, make_sampler
        except ImportError as exc:
            raise ProviderUnavailable("mlx: install mlx-lm (Apple Silicon only)") from exc
        path = self.source(model)
        local_only = bool(self.connection.get("local_files_only", True))
        lm, tokenizer = self.loaded(
            path,
            lambda: load(path, tokenizer_config={"local_files_only": local_only, "trust_remote_code": False})[:2],
        )
        prompt = tokenizer.apply_chat_template(
            _chat(messages), tokenize=False, add_generation_prompt=True, **dict(template_kwargs or {})
        )
        params = dict(params)
        if params.get("seed") is not None:
            mx.random.seed(int(params["seed"]))
        logits = dict(params.get("logits") or {})
        try:
            return str(
                generate(
                    lm,
                    tokenizer,
                    prompt=prompt,
                    max_tokens=int(params.get("max_tokens", 256)),
                    sampler=make_sampler(**dict(params.get("sampler") or {})),
                    logits_processors=make_logits_processors(**logits) if logits else None,
                    verbose=False,
                )
            )
        finally:
            mx.clear_cache()


@provider_implementation("transformers")
class TransformersLM(_LocalProvider):
    """``AutoModelForCausalLM.generate``; temperature 0 means greedy decoding."""

    def complete(
        self,
        model: str,
        messages: Sequence[Message],
        params: Mapping[str, Any],
        *,
        template_kwargs: Mapping[str, Any] | None = None,
    ) -> str:
        try:
            import transformers
        except ImportError as exc:
            raise ProviderUnavailable("transformers: install transformers and torch") from exc
        path = self.source(model)
        local_only = bool(self.connection.get("local_files_only", True))
        device = self.connection.get("device") or default_device()

        def load() -> tuple[Any, Any]:
            tokenizer = transformers.AutoTokenizer.from_pretrained(path, local_files_only=local_only, trust_remote_code=False)
            lm = transformers.AutoModelForCausalLM.from_pretrained(path, local_files_only=local_only, trust_remote_code=False)
            lm = lm.to(device)
            lm.eval()
            return lm, tokenizer

        lm, tokenizer = self.loaded(f"{path}@{device}", load)
        rendered = tokenizer.apply_chat_template(
            _chat(messages), tokenize=False, add_generation_prompt=True, **dict(template_kwargs or {})
        )
        inputs = {key: value.to(device) for key, value in tokenizer(rendered, return_tensors="pt").items()}
        kwargs = dict(params)
        seed = kwargs.pop("seed", None)
        if seed is not None:
            transformers.set_seed(int(seed))
        if float(kwargs.get("temperature", 0.0) or 0.0) <= 0.0:
            kwargs["do_sample"] = False
            for name in ("temperature", "top_p", "top_k", "min_p"):
                kwargs.pop(name, None)
        else:
            kwargs["do_sample"] = True
        output = lm.generate(**inputs, pad_token_id=tokenizer.eos_token_id, **kwargs)
        prompt_length = int(inputs["input_ids"].shape[-1])
        return str(tokenizer.decode(output[0][prompt_length:], skip_special_tokens=True))


@provider_implementation("llama_cpp")
class LlamaCpp(_LocalProvider):
    """llama-cpp-python ``create_chat_completion`` on a local GGUF file."""

    def complete(
        self,
        model: str,
        messages: Sequence[Message],
        params: Mapping[str, Any],
        *,
        template_kwargs: Mapping[str, Any] | None = None,
    ) -> str:
        try:
            from llama_cpp import Llama
        except ImportError as exc:
            raise ProviderUnavailable("llama_cpp: install llama-cpp-python") from exc
        path = self.source(model)
        kwargs = dict(params)
        load_options: Mapping[str, Any] = kwargs.pop("load", {}) or {}
        llm = self.loaded(
            f"{path}:{sorted(load_options.items())}",
            lambda: Llama(model_path=path, verbose=False, **dict(load_options)),
        )
        reply = llm.create_chat_completion(messages=_chat(messages), **kwargs)
        return str(reply["choices"][0]["message"]["content"] or "")


__all__ = ["LlamaCpp", "MlxLM", "TransformersLM"]
