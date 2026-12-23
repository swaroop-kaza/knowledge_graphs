"""What the runner needs from a kind of benchmark, whatever is being measured.

A task splits its data into groups, opens a technique and scores what it returns. It
calls techniques through their own role's interface and takes every score from
``evaluation_metrics``; the runner only knows rows of numbers.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar, Literal, Protocol, cast, get_args, get_type_hints

from pydantic import BaseModel

from knowledge_graphs.benchmarks.spec import BenchmarkSpec, TechniqueEntry
from knowledge_graphs.capabilities.benchmark_datasets import (
    DatasetCard,
    dataset_problems,
    load_cards,
    load_split,
)
from knowledge_graphs.capabilities.evaluation_metrics.statistics import Measure
from knowledge_graphs.core import discover
from knowledge_graphs.core.registry import VariantSpec
from knowledge_graphs.runtime.model_contracts import (
    ModelNotAvailable,
    local_snapshot,
    requirement_repo,
)
from knowledge_graphs.runtime.ollama import ollama_tags
from knowledge_graphs.runtime.services import ServiceSettings

Split = Literal["dev", "test"]


@dataclass(frozen=True)
class TechniqueCheck:
    """What a dry run found for one technique: its models' revisions, or what is missing."""

    name: str
    models: dict[str, str] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Group:
    """Items that get a decision of their own, and where they come from."""

    name: str
    items: Sequence[Any]
    source: str


@dataclass(frozen=True)
class Scored:
    """One item's row of numbers, what the report keeps of the technique's output, and why it failed, if it did."""

    row: Sequence[float]
    record: Mapping[str, Any]
    error: str | None = None


Answer = Callable[[Group], list[Scored]]


class BenchmarkTask(Protocol):
    """One kind of benchmark, such as finding spans in text or matching records."""

    @property
    def name(self) -> str:
        """The name a spec gives in ``task``."""

    @property
    def measure(self) -> Measure:
        """What a row means, and the statistics a spec may choose its metric from."""

    @property
    def shown(self) -> tuple[str, ...]:
        """The statistics the report shows beside the metric."""

    @property
    def cost_label(self) -> str:
        """The unit of :meth:`cost`."""

    def problems(self, spec: BenchmarkSpec, root: Path) -> list[str]:
        """What is missing or wrong in the data, each with its fix."""

    def check(self, entry: TechniqueEntry) -> TechniqueCheck:
        """Whether the technique exists, suits the task and has its models."""

    def groups(self, spec: BenchmarkSpec, split: Split, root: Path) -> list[Group]:
        """The items of one split."""

    def open(self, entry: TechniqueEntry, spec: BenchmarkSpec) -> AbstractContextManager[Answer]:
        """The technique, loaded and warmed up, as a function from a group to one score per item, in order."""

    def cost(self, group: Group, seconds: float) -> float:
        """The time a group took, in the unit of ``cost_label``."""

    def item_record(self, item: Any) -> dict[str, Any]:
        """What the report keeps of an item: its id and gold, never the text of a dataset."""


def card_problems(spec: BenchmarkSpec, root: Path) -> list[str]:
    """Datasets without a card, of another kind than the task needs, or whose files changed."""

    cards, problems = load_cards(root), []
    if not spec.data:
        problems.append("the spec names no dataset")
    for wanted in spec.data:
        card = cards.get((wanted.id, wanted.version))
        if card is None:
            problems.append(f"no card for dataset {wanted.id!r} version {wanted.version} in benchmarks/datasets.yaml")
        elif card.task not in (spec.task, *ALSO_READS.get(spec.task, ())):
            problems.append(f"{card.id} holds {card.task} items ({card.reader}), not the {spec.task} items the spec needs")
        else:
            problems += [f"{p.path} {p.problem}. Fix: `{p.fix}`" for p in dataset_problems(card, root)]
    return problems


ALSO_READS: dict[str, tuple[str, ...]] = {"entity_type": ("entity_spans",)}
"""Tasks that ask another question about another task's items."""


def card_groups(spec: BenchmarkSpec, split: Split, root: Path) -> list[Group]:
    """One group per dataset of the spec, cut to the number of items it asks for."""

    cards, groups = load_cards(root), []
    for wanted in spec.data:
        card: DatasetCard = cards[wanted.id, wanted.version]
        items = list(load_split(card, split, root))
        groups.append(Group(card.id, spec.chosen(items, split), f"{card.id} v{card.version}"))
    return groups


def variant_for(name: str, capability: str, roles: Sequence[str]) -> VariantSpec:
    """The registered variant ``name``, if it has one of ``roles`` in ``capability``."""

    variant = discover().get(name)
    if variant.capability != capability or variant.role not in roles:
        raise ValueError(f"{name} is a {variant.capability} {variant.role}; this benchmark needs one of "
                         f"{capability} with role {' or '.join(roles)}")
    return variant


def check_variant(entry: TechniqueEntry, capability: str, roles: Sequence[str]) -> TechniqueCheck:
    """Find ``entry`` in the registry, and each model it requires in the local cache."""

    try:
        variant = variant_for(entry.registered, capability, roles)
    except (KeyError, ValueError) as exc:
        return TechniqueCheck(entry.name, problems=[str(exc.args[0])])
    models: dict[str, str] = {}
    problems: list[str] = []
    for repo in filter(None, map(requirement_repo, variant.requires)):
        try:
            models[repo] = local_snapshot(repo).name
        except ModelNotAvailable as exc:
            problems.append(str(exc))
    return TechniqueCheck(entry.name, models, problems)


IN_PROCESS = ("mlx", "transformers")
"""Providers that load a cached Hugging Face model in this process."""


def check_llm(name: str, config: Mapping[str, Any]) -> TechniqueCheck:
    """Whether the language model a config names is on this machine, and its exact revision."""

    provider, model = str(config.get("provider")), str(config.get("model"))
    try:
        if provider == "ollama":
            installed = ollama_tags(ServiceSettings.from_environment().ollama_base_url, timeout=5)
            if model not in installed:
                return TechniqueCheck(name, problems=[f"{model} is not pulled. Fix: `ollama pull {model}`"])
            revision = str(installed[model]["digest"]).removeprefix("sha256:")
        else:
            revision = local_snapshot(model).name
    except (ModelNotAvailable, OSError, ValueError) as exc:
        return TechniqueCheck(name, problems=[str(exc)])
    return TechniqueCheck(name, {f"{provider}/{model}": revision})


def llm_settings(config: Mapping[str, Any]) -> dict[str, Any]:
    """The arguments of ``LLM`` for a config, with the cached files of a model that runs in this process."""

    settings = dict(config)
    if settings["provider"] in IN_PROCESS:
        settings["connection"] = {"model_path": str(local_snapshot(settings["model"]))}
    return settings


class CardTask:
    """The part shared by tasks that compare registered variants on the datasets of a spec."""

    techniques: ClassVar[tuple[str, tuple[str, ...]]]
    """The capability the techniques come from, and the roles that suit the task."""

    def problems(self, spec: BenchmarkSpec, root: Path) -> list[str]:
        return card_problems(spec, root)

    def check(self, entry: TechniqueEntry) -> TechniqueCheck:
        return check_variant(entry, *self.techniques)

    def groups(self, spec: BenchmarkSpec, split: Split, root: Path) -> list[Group]:
        return card_groups(spec, split, root)


def construct(factory: Any, config: Mapping[str, Any]) -> Any:
    """``factory(Config(**config))`` when the factory takes a pydantic ``config``, else ``factory(**config)``."""

    hint = get_type_hints(factory.__init__).get("config")
    for candidate in (hint, *get_args(hint)):
        if isinstance(candidate, type) and issubclass(candidate, BaseModel):
            return factory(cast(type[BaseModel], candidate).model_validate(dict(config)))
    return factory(**config)


def one_by_one(
    answer: Callable[[Any], tuple[Sequence[float], Mapping[str, Any]]],
    failed: Callable[[Any], tuple[Sequence[float], Mapping[str, Any]]],
) -> Answer:
    """Ask for each item in turn and time it. A failure is scored by ``failed`` and counted, never dropped."""

    def run(group: Group) -> list[Scored]:
        scored = []
        for item in group.items:
            started, error = time.perf_counter(), None
            try:
                row, record = answer(item)
            except Exception as exc:  # noqa: BLE001 - whatever a technique raises is its failure on this item
                error = f"{type(exc).__name__}: {exc}"
                row, record = failed(item)
            scored.append(Scored(row, {**record, "seconds": round(time.perf_counter() - started, 5)}, error))
        return scored

    return run


@contextmanager
def ready(answer: Answer) -> Iterator[Answer]:
    """A technique with nothing to close."""

    yield answer


__all__ = [
    "Answer", "BenchmarkTask", "CardTask", "Group", "Scored", "Split", "TechniqueCheck", "card_groups", "card_problems",
    "check_llm", "check_variant", "construct", "llm_settings", "one_by_one", "ready", "variant_for",
]
