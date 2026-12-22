"""Ask the questions in ``examples/question_answering/`` and compare the answers with SQL.

It builds the Chinook graph (about two minutes; ``--graph FILE`` keeps it for the next run), asks
every question through ``text_to_query_answerer``, or with ``--terms`` through the business terms
of ``semantic_layer_answerer``, and runs each gold query on the SQLite file. A wrong answer
counts apart when ``reason`` warned about it, because an unnoticed one does the harm.

    python scripts/check_question_answering.py --model qwen3:8b --language cypher --graph /tmp/chinook.json
    python scripts/check_question_answering.py --questions business.yaml --terms --graph /tmp/chinook.json

It needs Ollama with the model, and the database: python scripts/download_experiment_datasets.py
"""

from __future__ import annotations

import argparse
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

from knowledge_graphs.capabilities.construction_pipeline.api import construct_kg
from knowledge_graphs.capabilities.graph_query.knowledge import QueryableGraph
from knowledge_graphs.capabilities.kgqa.port import Answer, QuestionAnswerer
from knowledge_graphs.capabilities.kgqa.text_to_query import TextToQueryAnswerer
from knowledge_graphs.capabilities.semantic_layer_governance.questions import SemanticLayerAnswerer
from knowledge_graphs.capabilities.semantic_layer_governance.terms import (
    BusinessSemanticLayer,
    read_terms,
)
from knowledge_graphs.domain.graph_objects import PropertyGraph
from knowledge_graphs.llm import LLM

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "data/external/experiment_datasets/chinook/Chinook_Sqlite.sqlite"
QUESTIONS = ROOT / "examples/question_answering"
TERMS = ROOT / "examples/semantic_layer/music_shop.yaml"


def graph_of(database: Path, kept: Path | None) -> PropertyGraph:
    if kept is not None and kept.exists():
        return PropertyGraph.model_validate_json(kept.read_text(encoding="utf-8"))
    graph = construct_kg(database, source_type="sql").property_graph
    if kept is not None:
        kept.write_text(graph.model_dump_json(), encoding="utf-8")
    return graph


def written(value: Any) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value).strip().casefold()


def matches(gold: list[tuple[Any, ...]], answer: Answer) -> bool:
    """Every gold row is in one answer row of its own and none is left over. More columns and repeats are fine."""

    left = list(dict.fromkeys(" ".join(map(written, row)) for row in answer.rows))
    for row in gold:
        found = next((item for item in left if all(f" {written(value)} " in f" {item} " for value in row)), None)
        if found is None:
            return False
        left.remove(found)
    return not left


def verdict(gold: list[tuple[Any, ...]] | None, answer: Answer) -> str:
    if answer.status != "answered":
        return "right" if gold is None else "no answer"
    if gold is not None and matches(gold, answer):
        return "right"
    return "wrong, with a warning" if answer.reason else "wrong, unnoticed"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default="qwen3:8b")
    parser.add_argument("--language", choices=("cypher", "sparql"), default="cypher")
    parser.add_argument("--questions", default="chinook.yaml", help="a file in examples/question_answering")
    parser.add_argument("--terms", action="store_true", help="answer through the terms in examples/semantic_layer/music_shop.yaml")
    parser.add_argument("--database", type=Path, default=DATABASE)
    parser.add_argument("--graph", type=Path, help="read the built graph from this file, or write it there")
    args = parser.parse_args()
    if not args.database.exists():
        raise SystemExit(f"{args.database} is missing. Fix: python scripts/download_experiment_datasets.py")

    graph, llm = graph_of(args.database, args.graph), LLM("ollama", args.model)
    answering: QuestionAnswerer = (
        SemanticLayerAnswerer(BusinessSemanticLayer(graph, read_terms(TERMS)), llm) if args.terms
        else TextToQueryAnswerer(QueryableGraph.of(graph, args.language), llm))
    database = sqlite3.connect(f"file:{args.database}?mode=ro", uri=True)
    for name, questions in yaml.safe_load((QUESTIONS / args.questions).read_text(encoding="utf-8")).items():
        counts: Counter[str] = Counter()
        for item in questions:
            gold = None if item["gold"] is None else database.execute(item["gold"]).fetchall()
            answer = answering.answer(item["question"])
            counts[result := verdict(gold, answer)] += 1
            if result != "right":
                print(f"  {result}: {item['question']} -> {answer.text[:120]}")
        print(f"{name} ({args.model}, {'terms' if args.terms else args.language}): {counts['right']} of {len(questions)} right; {dict(counts)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
