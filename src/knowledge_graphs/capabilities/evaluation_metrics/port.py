"""Port of ``evaluation_metrics``: compute(predictions, gold) -> named values with confidence intervals.

Every variant of this capability implements :class:`MetricSuite`, so callers (and
the shared contract suite in ``tests/capabilities``) treat all metrics alike.
:class:`ConstructionEvaluator` is the batch-level form used by the construction
pipeline's quality evaluators (predicted batch vs optional expected batch).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from knowledge_graphs.domain.models import ConstructionBatch


@dataclass(frozen=True)
class MetricValue:
    """One metric over ``n`` observations, with a 95% interval when ``n`` allows one."""

    name: str
    value: float
    n: int
    ci95: tuple[float, float] | None = None


@runtime_checkable
class MetricSuite(Protocol):
    """A family of related metrics computed together from one pass over the data."""

    @property
    def metric_names(self) -> tuple[str, ...]:
        """The names of the metrics ``compute`` returns."""

    def compute(self, predictions: Any, gold: Any) -> dict[str, MetricValue]:
        """Return one :class:`MetricValue` per name in :attr:`metric_names`.

        Raises ``ValueError`` on empty or inconsistent inputs rather than
        returning a number that looks valid.
        """


@runtime_checkable
class ConstructionEvaluator(Protocol):
    """Evaluate KG construction quality, cost, latency, and retrieval readiness."""

    name: str

    def evaluate(self, predicted: ConstructionBatch, expected: ConstructionBatch | None = None) -> dict[str, float]:
        """Return evaluation metrics."""
