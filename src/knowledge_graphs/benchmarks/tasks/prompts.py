"""``entity_type``: which local model answers a prompt best (M1).

The gold comes from texts whose entities are already marked. Every mention is asked
about twice: with its type among the choices, and with that type taken away, where the
only right answer is that none fits. A model that always picks something passes the
first and fails the second, and would fill a graph with wrong types.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from knowledge_graphs.benchmarks.spec import BenchmarkSpec, TechniqueEntry
from knowledge_graphs.benchmarks.tasks.base import (
    Answer,
    Group,
    Scored,
    Split,
    TechniqueCheck,
    card_groups,
    card_problems,
    ready,
)
from knowledge_graphs.capabilities.benchmark_datasets import SpanItem
from knowledge_graphs.capabilities.evaluation_metrics.accuracy_metrics import ANSWER_MEASURE
from knowledge_graphs.llm import LLM
from knowledge_graphs.runtime.model_contracts import (
    ModelNotAvailable,
    default_device,
    local_snapshot,
)
from knowledge_graphs.runtime.ollama import ollama_tags
from knowledge_graphs.runtime.services import ServiceSettings

IN_PROCESS = ("mlx", "transformers")
"""Providers that load a cached Hugging Face model in this process."""

TYPES = {"PER": "Person", "ORG": "Organization", "LOC": "Location"}


@dataclass(frozen=True)
class TypeQuestion:
    item_id: str
    text: str
    mention: str
    choices: tuple[str, ...]
    right: str | None


class EntityType:
    name = "entity_type"
    measure = ANSWER_MEASURE
    shown = ("unusable_answers", "median_ms", "p95_ms")
    cost_label = "s per question"

    def __init__(self, model: Callable[..., Any] = LLM) -> None:
        self._model = model

    def problems(self, spec: BenchmarkSpec, root: Path) -> list[str]:
        return card_problems(spec, root)

    def check(self, entry: TechniqueEntry) -> TechniqueCheck:
        provider, model = str(entry.config.get("provider")), str(entry.config.get("model"))
        try:
            if provider == "ollama":
                installed = ollama_tags(ServiceSettings.from_environment().ollama_base_url, timeout=5)
                if model not in installed:
                    return TechniqueCheck(entry.name, problems=[f"{model} is not pulled. Fix: `ollama pull {model}`"])
                revision = str(installed[model]["digest"]).removeprefix("sha256:")
            else:
                revision = local_snapshot(model).name
        except (ModelNotAvailable, OSError, ValueError) as exc:
            return TechniqueCheck(entry.name, problems=[str(exc)])
        return TechniqueCheck(entry.name, {f"{provider}/{model}": revision})

    def groups(self, spec: BenchmarkSpec, split: Split, root: Path) -> list[Group]:
        (texts,) = card_groups(spec.model_copy(update={"items": None}), split, root)
        asked = [_mention(item) for item in texts.items if item.gold][: (spec.items or {}).get(split)]
        return [Group(name, [TypeQuestion(f"{item.item_id}:{start}", item.text, item.text[start:end],
                                          _choices(kind, listed), TYPES[kind] if listed else None)
                             for item, (start, end, kind) in asked], texts.source)
                for name, listed in (("type_listed", True), ("type_not_listed", False))]

    def open(self, entry: TechniqueEntry, spec: BenchmarkSpec) -> AbstractContextManager[Answer]:
        config = dict(entry.config)
        if config["provider"] in IN_PROCESS:
            config["connection"] = {"model_path": str(local_snapshot(config["model"]))}
        if config["provider"] == "transformers":
            config["connection"]["device"] = default_device()  # the provider itself would stay on the CPU
        llm = self._model(**config)

        def ask(question: TypeQuestion) -> Any:
            return llm.ask("entity_type", text=question.text, mention=question.mention, entity_types=list(question.choices))

        ask(TypeQuestion("warm-up", "Ada Lovelace worked in London.", "London", ("Person", "Location"), "Location"))

        def answer(question: TypeQuestion) -> Scored:
            started, error, said, usable = time.perf_counter(), None, None, True
            try:
                said = ask(question).value
            except Exception as exc:  # noqa: BLE001 - no usable answer, whatever the reason
                error, usable = f"{type(exc).__name__}: {exc}"[:300], False
            ms = 1000 * (time.perf_counter() - started)
            return Scored((float(usable and said == question.right), float(not usable), ms), {"said": said}, error)

        return ready(lambda group: [answer(question) for question in group.items])

    def cost(self, group: Group, seconds: float) -> float:
        return seconds / max(1, len(group.items))

    def item_record(self, item: TypeQuestion) -> dict[str, Any]:
        return {"item_id": item.item_id, "right": item.right}


def _mention(item: SpanItem) -> tuple[SpanItem, tuple[int, int, str]]:
    """The item and one of its mentions, chosen by its id so that the first of a text is not always the one."""

    return item, item.gold[sum(item.item_id.encode()) % len(item.gold)]


def _choices(kind: str, listed: bool) -> tuple[str, ...]:
    return tuple(name for key, name in TYPES.items() if listed or key != kind)


__all__ = ["TYPES", "EntityType", "TypeQuestion"]
