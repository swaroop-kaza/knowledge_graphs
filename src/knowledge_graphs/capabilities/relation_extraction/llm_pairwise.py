"""Pairwise relation typing with an LLM: one single-answer question per mention pair.

For every two mentions that share a sentence, the model is asked the
``relation_statement`` prompt: pick the one statement ``"<A> <TYPE> <B>"`` or
``"<B> <TYPE> <A>"`` (every allowed type, both directions) that the text makes,
or NONE. Spelling the direction out in each choice is what small models need;
asking "which type from A to B" separately per direction made them ignore it.

The evidence for a relation is cut from the source text by code (the span from
the first mention to the second), never quoted by the model, so it is grounded
by construction.

Used by the GLiNER + LLM relation typer and by the LLM graph extractor.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from itertools import combinations

from knowledge_graphs.common.text import sentence_spans
from knowledge_graphs.llm import LLM, OutputError
from knowledge_graphs.llm.types import Answer


@dataclass(frozen=True)
class MentionSpan:
    """A mention located in the text."""

    name: str
    start: int
    end: int


@dataclass(frozen=True)
class TypedRelation:
    """One relation the model asserted, with code-cut evidence."""

    source: str
    relation_type: str
    target: str
    evidence_text: str
    prompt: str
    attempts: int


@dataclass
class PairwiseStats:
    """What happened to the mention pairs offered to the model: found, asked, NONE, unparseable."""

    pairs: int = 0
    asked: int = 0
    none: int = 0
    unparseable: int = 0
    errors: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        return {"pairs": self.pairs, "asked": self.asked, "none": self.none, "unparseable": self.unparseable}


def sentence_pairs(text: str, mentions: Sequence[MentionSpan]) -> list[tuple[MentionSpan, MentionSpan, int, int]]:
    """Mention pairs (in text order) that share a sentence, with that sentence's bounds."""
    pairs: list[tuple[MentionSpan, MentionSpan, int, int]] = []
    for start, end in sentence_spans(text):
        inside: dict[str, MentionSpan] = {}
        for mention in sorted(mentions, key=lambda m: m.start):
            if mention.start >= start and mention.end <= end:
                inside.setdefault(mention.name.casefold(), mention)
        pairs.extend((a, b, start, end) for a, b in combinations(list(inside.values()), 2))
    return pairs


def statements(first: str, second: str, relation_types: Sequence[str]) -> dict[str, tuple[str, str, str]]:
    """Every allowed statement about two mentions, both directions: text -> (source, type, target)."""
    choices: dict[str, tuple[str, str, str]] = {}
    for relation_type in relation_types:
        for source, target in ((first, second), (second, first)):
            choices[f"{source} {relation_type} {target}"] = (source, relation_type, target)
    return choices


def ask_statement(
    llm: LLM,
    text: str,
    choices: Mapping[str, tuple[str, str, str]],
    stats: PairwiseStats,
) -> tuple[tuple[str, str, str], Answer] | None:
    """Ask ``relation_statement`` once and count the outcome in ``stats``.

    Returns the chosen ``(source, relation, target)`` and the answer, or ``None``
    when the model answered NONE or its reply could not be parsed.
    """

    stats.asked += 1
    try:
        answer = llm.ask("relation_statement", text=text, statements=list(choices))
    except OutputError as exc:
        stats.unparseable += 1
        stats.errors.append(str(exc))
        return None
    if answer.value is None:
        stats.none += 1
        return None
    return choices[str(answer.value)], answer


def type_relations(
    llm: LLM,
    text: str,
    mentions: Sequence[MentionSpan],
    relation_types: Sequence[str],
    *,
    max_pairs: int = 200,
) -> tuple[list[TypedRelation], PairwiseStats]:
    """Ask ``relation_statement`` for each pair (up to ``max_pairs``) and keep every non-NONE answer."""
    stats = PairwiseStats()
    relations: list[TypedRelation] = []
    pairs = sentence_pairs(text, mentions)
    stats.pairs = len(pairs)
    for first, second, start, end in pairs[:max_pairs]:
        asked = ask_statement(llm, text[start:end], statements(first.name, second.name, relation_types), stats)
        if asked is None:
            continue
        (source, relation_type, target), answer = asked
        low, high = min(first.start, second.start), max(first.end, second.end)
        relations.append(
            TypedRelation(
                source=source,
                relation_type=relation_type,
                target=target,
                evidence_text=text[low:high],
                prompt=answer.prompt,
                attempts=answer.attempts,
            )
        )
    return relations, stats


__all__ = [
    "MentionSpan",
    "PairwiseStats",
    "TypedRelation",
    "ask_statement",
    "sentence_pairs",
    "statements",
    "type_relations",
]
