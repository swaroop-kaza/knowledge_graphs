"""Call any LLM through a provider plugin, with prompts that each return one answer.

    from knowledge_graphs.llm import LLM

    llm = LLM("ollama", "qwen3:1.7b")            # or "mlx", "openai", "anthropic", "gemini", ...
    llm.ask("relation_type", text="Ada works at Acme.", source="Ada", target="Acme",
            relation_types=["WORKS_AT", "OWNS"]).value      # -> "WORKS_AT" (or None for NONE)

Three kinds of YAML decide every call (packaged under ``resources/llm``;
override or extend them with ``LLM(config_dirs=...)`` or ``KG_LLM_CONFIG_PATH``):

``providers/<provider>.yaml``     which implementation runs it and how that API spells
                                  each sampling parameter (temperature, top_k, top_p, ...)
``models/<family>.yaml``          how a model family is recognised and must be prompted
                                  (system role, thinking control, recommended sampling)
``prompts/<task>/<family>.yaml``  the task's messages for that family plus task sampling;
                                  ``default.yaml`` serves families without their own file

``python -m knowledge_graphs.llm`` lists providers, families and tasks, and
shows exactly what a call would send.
"""

from .client import LLM, LLMConfig
from .prompts import OutputSpec, PromptSpec, load_prompt, task_names
from .registry import (
    ENTRY_POINT_GROUP,
    get_implementation,
    implementation_names,
    provider_implementation,
)
from .specs import (
    ModelProfile,
    ProviderSpec,
    load_provider_spec,
    model_profiles,
    profile_for,
    provider_names,
)
from .types import (
    CANONICAL_PARAMS,
    Answer,
    CallPlan,
    ConfigError,
    LLMError,
    Message,
    OutputError,
    ProviderUnavailable,
)

__all__ = [
    "CANONICAL_PARAMS",
    "ENTRY_POINT_GROUP",
    "LLM",
    "Answer",
    "CallPlan",
    "ConfigError",
    "LLMConfig",
    "LLMError",
    "Message",
    "ModelProfile",
    "OutputError",
    "OutputSpec",
    "PromptSpec",
    "ProviderSpec",
    "ProviderUnavailable",
    "get_implementation",
    "implementation_names",
    "load_prompt",
    "load_provider_spec",
    "model_profiles",
    "profile_for",
    "provider_implementation",
    "provider_names",
    "task_names",
]
