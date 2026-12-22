"""Check the claims in ``examples/fact_verification/chinook.yaml`` against the Chinook graph.

``fact_lookup_verifier`` gets each claim as subject, relation and object, and with ``--model``
``grounded_text_verifier`` gets the sentence. The counts keep apart the two ways to be wrong:
settling what the database leaves open or the wrong way (harmful), and not settling what it states.

    python scripts/check_fact_verification.py --graph /tmp/chinook.json
    python scripts/check_fact_verification.py --graph /tmp/chinook.json --model qwen3:8b
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

import yaml
from check_question_answering import DATABASE, ROOT, graph_of

from knowledge_graphs.capabilities.fact_verification.grounding import GroundedTextVerifier
from knowledge_graphs.capabilities.fact_verification.lookup import FactLookupVerifier
from knowledge_graphs.capabilities.fact_verification.port import Claim, Verdict
from knowledge_graphs.capabilities.graphrag.index import KnowledgeIndex
from knowledge_graphs.llm import LLM

CLAIMS = ROOT / "examples/fact_verification/chinook.yaml"
OUTCOMES = ("supported", "refuted", "unknown")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--database", type=Path, default=DATABASE)
    parser.add_argument("--graph", type=Path, default=None, help="keep the built graph in this JSON file and reuse it")
    parser.add_argument("--model", default="", help="also check the sentences with this Ollama model")
    args = parser.parse_args()

    given = yaml.safe_load(CLAIMS.read_text(encoding="utf-8"))
    index = KnowledgeIndex(graph_of(args.database, args.graph))
    lookup = FactLookupVerifier(index, **given["relations"])
    report("fact_lookup_verifier", lookup.verify, given)
    if args.model:
        checking = GroundedTextVerifier(lookup, LLM("ollama", args.model))
        report(f"grounded_text_verifier ({args.model})", lambda claim: checking.verify(Claim("", "", "", text=claim.text)), given)
    return 0


def report(name: str, verify: Callable[[Claim], Verdict], given: dict[str, Any]) -> None:
    counts: Counter[str] = Counter()
    for expected in OUTCOMES:
        for item in given[expected]:
            verdict = verify(Claim(**item))
            kind = "right" if verdict.outcome == expected else "left open" if verdict.outcome == "unknown" else "wrongly settled"
            counts[kind] += 1
            if kind != "right":
                print(f"  {kind}: {item['text']} is {expected}, not {verdict.outcome}: {verdict.reason[:120]}")
    print(f"{name}: {counts['right']} of {counts.total()} right; {dict(counts)}")


if __name__ == "__main__":
    raise SystemExit(main())
