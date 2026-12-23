"""A benchmark's spec: what is compared, on what data, and how the result is decided.

The spec is written and committed before any run (docs/benchmarks.md, "From a
question to a conclusion"); changing it afterwards means a new ``version``.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, model_validator

from knowledge_graphs.common.files import load_mapping
from knowledge_graphs.domain.models import canonical_sha256

BENCHMARKS = Path("benchmarks")
T = TypeVar("T")
Task = Literal["entity_spans", "record_to_graph", "entity_matching", "entity_type", "store_requests", "question_answering"]


class Hypothesis(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(min_length=1)
    statement: str = Field(min_length=1)


class TechniqueEntry(BaseModel):
    """One technique, the settings it runs with, and how its output types map to the gold types.

    ``variant`` is the registered name when ``name`` is not: the same variant may be entered
    twice with other settings. ``groups`` limits a technique to some of the benchmark's groups.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(min_length=1)
    variant: str | None = None
    groups: list[str] | None = None
    config: dict[str, Any] = Field(default_factory=dict)
    labels: dict[str, str] = Field(
        default_factory=dict,
        description="output type -> gold type, compared case-insensitively; an unlisted type is not scored",
    )


    @property
    def registered(self) -> str:
        return self.variant or self.name


class Limit(BaseModel):
    """A technique can only be named when the whole interval of ``statistic`` lies below ``below``."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    statistic: str = Field(min_length=1)
    below: float


class DatasetRef(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(min_length=1)
    version: str = Field(min_length=1)


class BenchmarkSpec(BaseModel):
    """Everything a run needs to be repeatable and its decision to be fixed in advance.

    The results come in groups, each with its own decision: one per dataset, or what the
    task divides its items into, such as the kinds of request to a store.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^[a-z0-9_]+$")
    version: str = Field(min_length=1)
    question: str = Field(min_length=1)
    hypotheses: list[Hypothesis] = Field(min_length=1)
    task: Task
    dataset: DatasetRef | None = None
    datasets: list[DatasetRef] | None = Field(default=None, description="more than one: each is a group of its own")
    items: dict[Literal["dev", "test"], int] | None = Field(default=None, description="use only the first items of a split")
    skip: dict[Literal["dev", "test"], int] | None = Field(default=None, description="leave out as many items at the start of a split, "
                                                           "because earlier versions used them")
    settings: dict[str, Any] | None = Field(default=None, description="what the task itself needs, such as graph sizes")
    unit: str = Field(min_length=1, description="the independent item that is resampled")
    techniques: list[TechniqueEntry] = Field(
        min_length=2, description="simplest first: the order breaks ties between equivalent techniques"
    )
    control: str
    metric: str = Field(min_length=1, description="the statistic techniques are compared on")
    margin: float = Field(gt=0, description="differences inside this margin are treated as no real difference")
    limit: Limit | None = None
    alpha: float = Field(default=0.05, gt=0, lt=1)
    comparisons: Literal["all_pairs", "with_control"] = Field(
        default="all_pairs", description="with_control asks which techniques beat the control, not which one is best")
    decision_rule: str = Field(min_length=1)
    limits: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _consistent(self) -> BenchmarkSpec:
        names = [entry.name for entry in self.techniques]
        if len(names) != len(set(names)):
            raise ValueError(f"{self.id}: each technique appears once")
        if self.control not in names:
            raise ValueError(f"{self.id}: the control {self.control!r} must be one of the techniques")
        if self.dataset and self.datasets:
            raise ValueError(f"{self.id}: give either dataset or datasets")
        return self

    def technique(self, name: str) -> TechniqueEntry:
        return next(entry for entry in self.techniques if entry.name == name)

    def chosen(self, items: Sequence[T], split: Literal["dev", "test"]) -> list[T]:
        """The items of a split that this spec uses."""

        first = (self.skip or {}).get(split, 0)
        return list(items[first: first + (self.items or {}).get(split, len(items))])

    @property
    def data(self) -> list[DatasetRef]:
        return [self.dataset] if self.dataset else list(self.datasets or [])

    @property
    def sha256(self) -> str:
        """The hash of what the spec says; a field it leaves out does not change it, so old specs keep theirs."""

        return canonical_sha256(self.model_dump(mode="json", exclude_none=True))


def spec_path(root: Path, benchmark_id: str) -> Path:
    return root / BENCHMARKS / benchmark_id / "spec.yaml"


def load_spec(root: Path, benchmark_id: str) -> BenchmarkSpec:
    """The committed spec of ``benchmark_id``; its id must match its folder."""

    spec = BenchmarkSpec.model_validate(load_mapping(spec_path(root, benchmark_id), required=True))
    if spec.id != benchmark_id:
        raise ValueError(f"{spec_path(root, benchmark_id)} declares id {spec.id!r}")
    return spec


__all__ = ["BENCHMARKS", "BenchmarkSpec", "DatasetRef", "Hypothesis", "Limit", "TechniqueEntry", "load_spec", "spec_path"]
