"""Tell ``temporal_agent_memory`` the conversations in ``examples/agent_memory/`` and compare what it knows with what was said.

A fact that is missing and one that is wrong are counted apart, because an agent repeats what it is told.

    python scripts/check_agent_memory.py --model qwen3:8b
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import yaml

from knowledge_graphs.capabilities.agent_memory.memory import ONE_AT_A_TIME, TemporalAgentMemory
from knowledge_graphs.llm import LLM

CONVERSATIONS = Path(__file__).resolve().parents[1] / "examples/agent_memory/conversations.yaml"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default="qwen3:8b")
    args = parser.parse_args()

    given = yaml.safe_load(CONVERSATIONS.read_text(encoding="utf-8"))
    memory = TemporalAgentMemory.with_llm(LLM("ollama", args.model))
    for episode in given["episodes"]:
        memory.add_episode(**episode)
    counts: Counter[str] = Counter()
    for item in given["facts"]:
        facts = memory.facts.as_of(item["as_of"])
        for relation in ONE_AT_A_TIME:
            known = [memory.entities[fact.object].properties["name"] for fact in facts
                     if fact.predicate == relation and memory.entities[fact.subject].properties["name"] == item["who"]]
            expected = [item[relation]] if item[relation] else []
            kind = "right" if known == expected else "wrong" if known else "missing"
            counts[kind] += 1
            if kind != "right":
                print(f"  {kind}: on {item['as_of']} {item['who']} {relation} {expected or 'nothing'}, not {known or 'nothing'}")
    print(f"temporal_agent_memory ({args.model}): {counts['right']} of {counts.total()} right; {dict(counts)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
