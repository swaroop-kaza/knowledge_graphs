"""What the source of a record says about it.

A shop lists each product once, so two of its records are two products, however alike they
look. That is worth more than a stricter threshold: the more records there are, the more
of them look alike, and no threshold tells those from true pairs. Some sources do repeat
things, as a search engine that collects papers does; their own names show it.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterator, Mapping, Sequence

from knowledge_graphs.capabilities.entity_resolution.common import (
    current_canonical_name,
    resolution_key,
)
from knowledge_graphs.capabilities.graph_data_model.knowledge_view import RECORD_PROPERTIES
from knowledge_graphs.domain.models import EntityCandidate

Pair = tuple[str, str]
Listed = Mapping[str, Mapping[str, str]]
"""For each record, the sources it comes from that list each thing once, and what the record says there."""

ENOUGH_RECORDS = 50
"""Fewer records than this say too little about whether their source repeats things."""
FEW_REPEATS = 0.08
"""A source lists each thing once when fewer of its records than this share their name with another one of its own.

On development data, sources that do had 0 to 4% and the one that does not, Google Scholar, 14 to 17%.
"""


def listed_once(entities: Sequence[EntityCandidate], one_per_source: bool | None = None) -> dict[str, dict[str, str]]:
    """The records whose source lists each thing once; a record that is missing here can be the same as any other.

    With ``one_per_source`` unset this is read from the records, for the rows of tables only:
    a type needs two sources, as one table alone is searched for its own duplicates, and
    each source needs enough records and few repeated names. ``True`` holds for every source.
    """

    if one_per_source is False:
        return {}
    held: dict[str, dict[str, list[EntityCandidate]]] = defaultdict(lambda: defaultdict(list))
    for entity in entities:
        if one_per_source or all(item.location.get("kind") == "row" for item in entity.evidence):
            for source in {item.source_id for item in entity.evidence}:
                held[entity.entity_type][source].append(entity)
    listed: dict[str, dict[str, str]] = defaultdict(dict)
    for sources in held.values():
        for source, records in sources.items():
            if one_per_source or (len(sources) > 1 and len(records) >= ENOUGH_RECORDS and _repeated(records) < FEW_REPEATS):
                for record in records:
                    listed[record.candidate_id][source] = _says(record)
    return dict(listed)


def known_different(left: str, right: str, listed: Listed) -> bool:
    """Whether one source lists both records; two that say exactly the same are one thing entered twice."""

    theirs = listed.get(right, {})
    return any(theirs.get(source, says) != says for source, says in listed.get(left, {}).items())


def unrivalled(pairs: Mapping[Pair, float], listed: Listed, margin: float) -> dict[Pair, float]:
    """The pairs that are the best of both records, by more than ``margin``.

    Of the records in a source that lists each thing once, at most one is the same as a
    given record. When two are about equally like it, choosing one would be a guess.
    """

    best: dict[Pair, dict[str, float]] = defaultdict(dict)
    for pair, score in pairs.items():
        for place, says in _places(pair, listed):
            best[place][says] = max(score, best[place].get(says, 0.0))
    needed = {}
    for place, scores in best.items():
        first, second = (*sorted(scores.values(), reverse=True), -1.0)[:2]
        needed[place] = first if first - second > margin else 2.0
    return {pair: score for pair, score in pairs.items() if all(score >= needed[place] for place, _ in _places(pair, listed))}


def _places(pair: Pair, listed: Listed) -> Iterator[tuple[Pair, str]]:
    """Each record of a pair with each source that lists the other one once, and what that other one says there."""

    for one, other in (pair, pair[::-1]):
        for source, says in listed.get(other, {}).items():
            if source not in listed.get(one, {}):
                yield (one, source), says


def _repeated(records: Sequence[EntityCandidate]) -> float:
    names = Counter(resolution_key(current_canonical_name(record)) for record in records)
    return sum(count for count in names.values() if count > 1) / len(records)


def _says(record: EntityCandidate) -> str:
    fields = sorted((name, str(value)) for name, value in record.properties.items()
                    if name not in RECORD_PROPERTIES and not name.startswith("_") and value not in (None, ""))
    return repr((resolution_key(current_canonical_name(record)), fields))


__all__ = ["ENOUGH_RECORDS", "FEW_REPEATS", "Listed", "Pair", "known_different", "listed_once", "unrivalled"]
