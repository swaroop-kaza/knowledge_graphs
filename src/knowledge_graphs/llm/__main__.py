"""Inspect and try the LLM layer.

    python -m knowledge_graphs.llm list
    python -m knowledge_graphs.llm plan --provider openai --model gpt-4o-mini relation_type \\
        text="Ada works at Acme." source=Ada target=Acme relation_types=WORKS_AT,OWNS
    python -m knowledge_graphs.llm ask --provider ollama --model qwen3:1.7b-q4_K_M entity_type \\
        text="Ada works at Acme." mention=Acme entity_types=Person,Organization

Variables are ``name=value``; a value containing commas becomes a list, and the prompt's
list of choices (such as ``entity_types``) is always a list, even with one item.
``plan`` prints exactly what would be sent and sends nothing.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from collections.abc import Sequence
from typing import Any

from knowledge_graphs.runtime.logs import (
    add_logging_arguments,
    configure_logging_from_args,
    log_failure,
)

from .client import LLM
from .config import search_path
from .prompts import load_prompt, prompt_families, task_names
from .registry import implementation_names
from .specs import load_provider_spec, model_profiles, provider_names


def _variables(pairs: Sequence[str]) -> dict[str, Any]:
    variables: dict[str, Any] = {}
    for pair in pairs:
        name, _, value = pair.partition("=")
        variables[name] = [item.strip() for item in value.split(",")] if "," in value else value
    return variables


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m knowledge_graphs.llm", description=__doc__.splitlines()[0])
    parser.add_argument("--config-dir", action="append", default=[], help="extra YAML directory (repeatable)")
    add_logging_arguments(parser)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="providers, model families and prompt tasks")
    for name in ("plan", "ask"):
        command = commands.add_parser(name, help="show the request" if name == "plan" else "run one prompt")
        command.add_argument("--provider", default="ollama")
        command.add_argument("--model")
        command.add_argument("--family", help="force a model family")
        command.add_argument("task")
        command.add_argument("variables", nargs="*", metavar="name=value")
    args = parser.parse_args(argv)
    configure_logging_from_args(args)

    roots = search_path(args.config_dir)
    if args.command == "list":
        print("providers:")
        for name in provider_names(roots):
            spec = load_provider_spec(name, roots)
            print(f"  {name:18} [{spec.implementation}] params: {', '.join(spec.parameters)}")
        print(f"implementations: {', '.join(implementation_names())}")
        print("model families:")
        for profile in model_profiles(roots):
            print(f"  {profile.family:18} match: {', '.join(profile.match) or '(fallback)'}")
        print("prompt tasks:")
        for task in task_names(roots):
            prompt = load_prompt(task, [], roots)
            print(f"  {task:18} -> one {prompt.output.kind}; written for: {', '.join(prompt_families(task, roots))}")
        return 0

    try:
        return _run(args, roots)
    except Exception as exc:  # noqa: BLE001 - reported with its fix, then a non-zero exit
        log_failure(logging.getLogger("knowledge_graphs.llm.cli"), f"kg-llm {args.command} {args.task}", exc)
        return 1


def _run(args: argparse.Namespace, roots: Sequence[Any]) -> int:
    llm = LLM(args.provider, args.model, family=args.family, config_dirs=args.config_dir)
    variables = _variables(args.variables)
    choices = load_prompt(args.task, [], roots).output.choices
    if isinstance(choices, str) and isinstance(variables.get(choices), str):  # a str names the input holding the list
        variables[choices] = [variables[choices]]
    if args.command == "plan":
        plan = llm.plan(args.task, **variables)
        print(json.dumps(
            {
                "provider": plan.provider,
                "model": plan.model,
                "family": plan.family,
                "prompt": plan.prompt,
                "params": plan.params,
                "sent_as": plan.native_params,
                "dropped": list(plan.dropped_params),
                "messages": [{"role": m.role, "content": m.content} for m in plan.messages],
            },
            indent=2,
        ))
        return 0
    answer = llm.ask(args.task, **variables)
    print(json.dumps({"value": answer.value, "prompt": answer.prompt, "attempts": answer.attempts, "raw": answer.raw}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
