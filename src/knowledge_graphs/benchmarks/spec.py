"""A benchmark's spec: what is compared, on what data, and how the result is decided.

The spec is written and committed before any run (docs/benchmarks.md, "From a
question to a conclusion"); changing it afterwards means a new ``version``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from knowledge_graphs.common.files import load_mapping
from knowledge_graphs.domain.models import canonical_sha256

BENCHMARKS = Path("benchmarks")
Task = Literal["entity_spans"]


class Hypothesis(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(min_length=1)
    statement: str = Field(min_length=1)


class TechniqueEntry(BaseModel):
    """One registered technique, the settings it runs with, and how its output types map to the gold types."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(min_length=1)
    config: dict[str, Any] = Field(default_factory=dict)
    labels: dict[str, str] = Field(
        default_factory=dict,
        description="output type -> gold type, compared case-insensitively; an unlisted type is not scored",
    )


class DatasetRef(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(min_length=1)
    version: str = Field(min_length=1)


class BenchmarkSpec(BaseModel):
    """Everything a run needs to be repeatable and its decision to be fixed in advance."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^[a-z0-9_]+$")
    version: str = Field(min_length=1)
    question: str = Field(min_length=1)
    hypotheses: list[Hypothesis] = Field(min_length=1)
    task: Task
    dataset: DatasetRef
    unit: str = Field(min_length=1, description="the independent item that is resampled")
    techniques: list[TechniqueEntry] = Field(
        min_length=2, description="simplest first: the order breaks ties between equivalent techniques"
    )
    control: str
    metric: str = Field(min_length=1, description="the statistic techniques are compared on")
    margin: float = Field(gt=0, description="differences inside this margin are treated as no real difference")
    alpha: float = Field(default=0.05, gt=0, lt=1)
    comparisons: Literal["all_pairs"] = "all_pairs"
    decision_rule: str = Field(min_length=1)
    limits: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _consistent(self) -> BenchmarkSpec:
        names = [entry.name for entry in self.techniques]
        if len(names) != len(set(names)):
            raise ValueError(f"{self.id}: each technique appears once")
        if self.control not in names:
            raise ValueError(f"{self.id}: the control {self.control!r} must be one of the techniques")
        return self

    def technique(self, name: str) -> TechniqueEntry:
        return next(entry for entry in self.techniques if entry.name == name)

    @property
    def sha256(self) -> str:
        return canonical_sha256(self.model_dump(mode="json"))


def spec_path(root: Path, benchmark_id: str) -> Path:
    return root / BENCHMARKS / benchmark_id / "spec.yaml"


def load_spec(root: Path, benchmark_id: str) -> BenchmarkSpec:
    """The committed spec of ``benchmark_id``; its id must match its folder."""

    spec = BenchmarkSpec.model_validate(load_mapping(spec_path(root, benchmark_id), required=True))
    if spec.id != benchmark_id:
        raise ValueError(f"{spec_path(root, benchmark_id)} declares id {spec.id!r}")
    return spec


__all__ = ["BENCHMARKS", "BenchmarkSpec", "DatasetRef", "Hypothesis", "TechniqueEntry", "load_spec", "spec_path"]
