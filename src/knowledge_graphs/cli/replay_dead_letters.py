"""Replay dead-lettered graph ingestion batches."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from knowledge_graphs.capabilities.construction_pipeline.dead_letter import (
    DeadLetterQueue,
    DeadLetterReplayTool,
    DeadLetterWriter,
)
from knowledge_graphs.capabilities.graph_storage.ingestion import (
    LadybugIngestionAdapter,
    LadybugIngestionConfig,
    Neo4jIngestionAdapter,
    Neo4jIngestionConfig,
)
from knowledge_graphs.runtime.logs import add_logging_arguments, configure_logging_from_args
from knowledge_graphs.runtime.services import ServiceSettings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Replay pending graph ingestion dead letters.")
    parser.add_argument("--dead-letter-path", required=True, help="Path to dead-letter JSONL file.")
    parser.add_argument(
        "--store",
        required=True,
        choices=["neo4j_ingestion_adapter", "ladybug_ingestion_adapter"],
    )
    parser.add_argument("--limit", type=int, default=None, help="Maximum pending records to replay.")
    parser.add_argument("--dry-run", action="store_true", help="Inspect replay candidates without writing.")
    parser.add_argument(
        "--ladybug-database",
        default="data/processed/ladybug_graph",
    )
    add_logging_arguments(parser)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    configure_logging_from_args(args)
    runtime = ServiceSettings.from_environment()
    queue = DeadLetterQueue(Path(args.dead_letter_path))
    writers: dict[str, DeadLetterWriter] = {}
    if not args.dry_run:
        if args.store == "neo4j_ingestion_adapter":
            writers[args.store] = Neo4jIngestionAdapter(
                Neo4jIngestionConfig(
                    uri=runtime.neo4j_uri,
                    user=runtime.neo4j_user,
                    password=runtime.neo4j_password,
                    database=runtime.neo4j_database,
                )
            )
        else:
            writers[args.store] = LadybugIngestionAdapter(
                LadybugIngestionConfig(database_path=args.ladybug_database)
            )

    report = DeadLetterReplayTool(queue).replay(
        writers,
        store_name=args.store,
        limit=args.limit,
        dry_run=args.dry_run,
    )
    print(json.dumps(report.model_dump(mode="json"), indent=2, sort_keys=True))
    return 0 if report.failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
