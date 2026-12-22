"""Turn what was retrieved into text for a prompt: numbered, within a token budget, in a chosen form."""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from itertools import zip_longest
from typing import Literal, get_args

from knowledge_graphs.capabilities.graphrag.port import Context, Fact, Passage, Summary

FactStyle = Literal["triples", "table", "sentences", "json"]
"""How facts are written: ``(Ada, leads, Search)``; one line per subject; plain sentences; or JSON."""

_Item = Fact | Passage | Summary


@dataclass(frozen=True, slots=True)
class PromptContext:
    """``citations`` maps each number in ``text`` to the id of the fact, passage or summary it marks.

    ``left_out`` counts the retrieved items the budget had no room for.
    """

    text: str
    tokens: int
    citations: Mapping[int, str]
    left_out: int


def estimated_tokens(text: str) -> int:
    """About how many tokens a text takes: a quarter of its characters. Give a model's own tokenizer for exact counts."""

    return math.ceil(len(text) / 4)


def write_context(
    context: Context, *, style: FactStyle = "triples", max_tokens: int = 1500,
    count_tokens: Callable[[str], int] = estimated_tokens,
) -> PromptContext:
    """The best summaries, passages and facts that fit in ``max_tokens``.

    The three kinds take turns, best first, so a long list of one cannot push out the best of
    another. An item that does not fit is skipped and a shorter one after it may still get in;
    nothing is ever cut in the middle.
    """

    if style not in get_args(FactStyle):
        raise ValueError(f"unknown style {style!r}; expected one of {get_args(FactStyle)}")
    offered = [item for turn in zip_longest(context.summaries, context.passages, context.facts) for item in turn if item]
    chosen: list[_Item] = []
    text = ""
    for item in offered:
        longer = _written([*chosen, item], style)
        if count_tokens(longer) <= max_tokens:
            chosen, text = [*chosen, item], longer
    citations = {number: _id(item) for number, item in enumerate(_in_order(chosen), start=1)}
    return PromptContext(text, count_tokens(text), citations, len(offered) - len(chosen))


def _in_order(items: list[_Item]) -> list[_Item]:
    """Summaries, then passages, then facts with those about one subject together, as they are printed."""

    facts = [item for item in items if isinstance(item, Fact)]
    first = {subject: place for place, subject in reversed(list(enumerate(fact.subject_id for fact in facts)))}
    return [*(item for item in items if isinstance(item, Summary)), *(item for item in items if isinstance(item, Passage)),
            *sorted(facts, key=lambda fact: first[fact.subject_id])]


def _written(items: list[_Item], style: FactStyle) -> str:
    blocks: list[str] = []
    numbered = list(enumerate(_in_order(items), start=1))
    for title, kind in (("Overview", Summary), ("Passages", Passage)):
        if lines := [f"[{number}] {item.text}" for number, item in numbered if isinstance(item, kind)]:
            blocks.append("\n".join([f"{title}:", *lines]))
    if facts := [(number, item) for number, item in numbered if isinstance(item, Fact)]:
        blocks.append("\n".join(["Facts:", *_facts(facts, style)]))
    return "\n\n".join(blocks)


def _facts(facts: list[tuple[int, Fact]], style: FactStyle) -> list[str]:
    if style == "triples":
        return [f"[{number}] ({fact.subject}, {fact.predicate}, {fact.object})" for number, fact in facts]
    if style == "sentences":
        return [f"[{number}] {fact.sentence()}." for number, fact in facts]
    if style == "json":
        rows = [{"n": number, "subject": fact.subject, "predicate": fact.predicate, "object": fact.object}
                for number, fact in facts]
        return [json.dumps(rows, ensure_ascii=False)]
    lines: dict[str, list[str]] = {}
    for number, fact in facts:
        lines.setdefault(fact.subject_id, [f"{fact.subject}:"]).append(f"{fact.predicate} {fact.object} [{number}];")
    return [" ".join(parts).rstrip(";") for parts in lines.values()]


def _id(item: _Item) -> str:
    if isinstance(item, Fact):
        return item.fact_id
    return item.passage_id if isinstance(item, Passage) else item.summary_id


__all__ = ["FactStyle", "PromptContext", "estimated_tokens", "write_context"]
