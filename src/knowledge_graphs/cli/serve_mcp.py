"""Serve a graph to an agent over the Model Context Protocol: ``kg-mcp graph.json``.

The agent's program starts this command and talks to it over standard input and output, so
nothing else may be printed there; messages go to standard error. In an MCP client's settings:

    {"mcpServers": {"music": {"command": "kg-mcp", "args": ["/path/to/graph.json", "--log", "/path/to/calls.jsonl"]}}}
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from knowledge_graphs.capabilities.agent_memory.memory import TemporalAgentMemory
from knowledge_graphs.capabilities.agent_tool_interface.server import GraphMcpServer
from knowledge_graphs.capabilities.agent_tool_interface.toolbox import (
    READ_ONLY,
    REMEMBER,
    GraphToolbox,
)
from knowledge_graphs.capabilities.semantic_layer_governance.audit import AuditLog
from knowledge_graphs.capabilities.semantic_layer_governance.terms import read_terms
from knowledge_graphs.domain.graph_objects import PropertyGraph
from knowledge_graphs.domain.policy import Policy, Principal
from knowledge_graphs.llm import LLM
from knowledge_graphs.runtime.logs import (
    add_logging_arguments,
    configure_logging_from_args,
    log_failure,
)

log = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kg-mcp", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("graph", type=Path, help="a property graph as JSON, as kg-construct --output writes it")
    parser.add_argument("--terms", type=Path, help="business terms as YAML; adds the tools list_terms and ask_terms")
    parser.add_argument("--policy", type=Path, action="append", help="a policy as YAML, instead of reading everything; may be repeated")
    parser.add_argument("--name", default="agent", help="who the calls are logged as")
    parser.add_argument("--role", action="append", help="a role the policies know; may be repeated (default: agent)")
    parser.add_argument("--single-valued", action="append", default=[], metavar="RELATION",
                        help="a relation of which a thing has only one, so that verify_claim can refute; may be repeated")
    parser.add_argument("--memory", type=Path, help="a file to remember conversations in; adds the tool recall")
    parser.add_argument("--memory-model", default="qwen3:8b", help="the Ollama model that reads facts out of what is remembered")
    parser.add_argument("--remember", action="store_true", help="let the agent add to the memory; adds the tool remember")
    parser.add_argument("--log", type=Path, help="write every call and decision to this file; kept in memory only when omitted")
    add_logging_arguments(parser)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    configure_logging_from_args(args, stream=sys.stderr)  # standard output belongs to the protocol
    try:
        tools = GraphToolbox(
            PropertyGraph.model_validate_json(args.graph.read_bytes()),
            principal=Principal(args.name, tuple(args.role or ["agent"])),
            policies=[*(map(Policy.from_yaml, args.policy) if args.policy else [READ_ONLY]), *([REMEMBER] if args.remember else [])],
            log=AuditLog(args.log),
            terms=read_terms(args.terms) if args.terms else (),
            single_valued=args.single_valued,
            memory=TemporalAgentMemory.with_llm(LLM("ollama", args.memory_model), path=args.memory) if args.memory else None,
        )
    except (OSError, ValueError) as exc:
        log_failure(log, "kg-mcp", exc)
        return 1
    GraphMcpServer(tools).run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
