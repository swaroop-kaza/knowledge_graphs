"""The kinds of benchmark the runner knows, by the name a spec gives in ``task``."""

from __future__ import annotations

from collections.abc import Callable

from knowledge_graphs.benchmarks.tasks.answers import QuestionAnswering
from knowledge_graphs.benchmarks.tasks.base import BenchmarkTask, Group, Scored, TechniqueCheck
from knowledge_graphs.benchmarks.tasks.matching import EntityMatching
from knowledge_graphs.benchmarks.tasks.prompts import EntityType
from knowledge_graphs.benchmarks.tasks.records import RecordToGraph
from knowledge_graphs.benchmarks.tasks.spans import EntitySpans
from knowledge_graphs.benchmarks.tasks.stores import StoreRequests

TASKS: dict[str, Callable[[], BenchmarkTask]] = {
    task.name: task for task in (EntitySpans, RecordToGraph, EntityMatching, EntityType, QuestionAnswering, StoreRequests)
}


def task_for(name: str) -> BenchmarkTask:
    return TASKS[name]()


__all__ = ["TASKS", "BenchmarkTask", "Group", "Scored", "TechniqueCheck", "task_for"]
