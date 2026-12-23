"""Facts with two times: when a fact was true, and when it was known."""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass, replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, overload

from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode
from knowledge_graphs.domain.models import stable_id, utc_now

_EARLY, _LATE = datetime.min.replace(tzinfo=UTC), datetime.max.replace(tzinfo=UTC)

Time = datetime | date | str


@dataclass(frozen=True, slots=True)
class FactVersion:
    """A fact as it was believed from ``recorded_at`` until ``replaced_at``.

    It holds from ``valid_from`` up to, not including, ``valid_to``; ``None`` means that the
    start is not known, or that no end is known. ``is_value`` marks an object that is a plain
    value rather than an entity.
    """

    version_id: str
    subject: str
    predicate: str
    object: str
    is_value: bool
    valid_from: datetime | None
    valid_to: datetime | None
    recorded_at: datetime
    replaced_at: datetime | None = None
    sources: tuple[str, ...] = ()

    def holds(self, time: datetime) -> bool:
        return (self.valid_from or _EARLY) <= time < (self.valid_to or _LATE)

    def known(self, time: datetime) -> bool:
        return self.recorded_at <= time < (self.replaced_at or _LATE)


@variant(
    "provenance_versioning",
    "bitemporal",
    name="bitemporal_fact_store",
    role="operations",
    kind="deterministic",
    sources=[
        "s8a4815d4503",  # Bitemporal Property Graphs to Organize Evolving Systems (2018)
        "s810de1cf1ed",  # Quipu: a bitemporal knowledge graph (2026)
        "scc2574d8f41",  # Zep: A Temporal Knowledge Graph Architecture for Agent Memory (2025)
    ],
)
class BitemporalFactStore:
    """Keeps every version of every fact, so both "where did Ada work in 2021?" and "what did we think in March?" can be asked.

    Nothing recorded is changed or deleted, only marked as replaced. For the relations in
    ``single_valued`` a new value ends the one before it:

    - A value that starts later ends the older one at that moment, even if it was thought to last.
    - An older value that arrives late is given the time before the values already known.
    - Another value for the very same start is a correction: the earlier one was wrong.

    The same fact stated again adds a source, or changes its time, and is no second fact. As to
    whether it still lasts, the latest statement counts.
    """

    name = "bitemporal_fact_store"

    def __init__(self, *, single_valued: Iterable[str] = ()) -> None:
        self.single_valued = {name.casefold() for name in single_valued}
        self.versions: dict[str, FactVersion] = {}

    # ----------------------------------------------------------------- changing what is believed
    def record(
        self, subject: str, predicate: str, object: str, *, is_value: bool = False, valid_from: Time | None = None,
        valid_to: Time | None = None, sources: Iterable[str] = (), at: Time | None = None,
    ) -> tuple[FactVersion, ...]:
        """State a fact. Returns the versions this adds, which include older facts whose time it cuts short."""

        now = self._now(at)
        start, end = as_time(valid_from), as_time(valid_to)
        if (start or _EARLY) >= (end or _LATE):
            raise ValueError(f"a fact cannot end ({end}) before it starts ({start})")
        beside = self._believed(subject, predicate)
        same = [item for item in beside if item.object == object]
        rivals = [item for item in beside if item.object != object] if predicate.casefold() in self.single_valued else []
        if end is None:  # no end was stated, so a value known to start later sets it
            end = min((item.valid_from for item in rivals if item.valid_from and item.valid_from > (start or _EARLY)), default=None)
        joined = [item for item in same
                  if (item.valid_from or _EARLY) <= (end or _LATE) and (start or _EARLY) <= (item.valid_to or _LATE)]
        new = FactVersion("", subject, predicate, object, is_value, start, end, now, None, tuple(dict.fromkeys(sources)))
        for item in joined:
            new = replace(new, valid_from=_first(new.valid_from, item.valid_from), valid_to=_end_of_both(new, item),
                          sources=tuple(dict.fromkeys((*item.sources, *new.sources))))
        for item in joined:
            if (item.valid_from, item.valid_to, item.is_value) == (new.valid_from, new.valid_to, is_value):
                self.versions[item.version_id] = replace(item, sources=new.sources)
                return ()
        added = []
        for item in rivals:
            pieces = _outside(item, new)
            if pieces != [(item.valid_from, item.valid_to)]:
                self._replace(item, now)
                added += [self._add(replace(item, valid_from=first, valid_to=last, recorded_at=now)) for first, last in pieces]
        for item in joined:
            self._replace(item, now)
        return (self._add(new), *added)

    def end(self, subject: str, predicate: str, object: str, *, valid_to: Time, at: Time | None = None) -> FactVersion:
        """Say that a fact stopped being true at ``valid_to``."""

        now, stop = self._now(at), as_time(valid_to)
        for item in self._believed(subject, predicate):
            if item.object == object and (item.valid_from or _EARLY) < stop < (item.valid_to or _LATE):
                self._replace(item, now)
                return self._add(replace(item, valid_to=stop, recorded_at=now))
        raise KeyError(f"no fact '{subject} {predicate} {object}' holds just before {stop.date()}")

    def retract(self, version_id: str, *, at: Time | None = None) -> None:
        """Stop believing a fact: it was never true. It stays on record as a former belief."""

        item = self.versions[version_id]
        if item.replaced_at is None:
            self._replace(item, self._now(at))

    def cite(self, version_id: str, source: str) -> FactVersion:
        """Add a source to a fact that is on record."""

        item = self.versions[version_id]
        self.versions[version_id] = replace(item, sources=tuple(dict.fromkeys((*item.sources, source))))
        return self.versions[version_id]

    # ----------------------------------------------------------------- asking
    def as_of(self, valid: Time | None = None, *, known: Time | None = None) -> tuple[FactVersion, ...]:
        """The facts that held at ``valid``, as far as was known at ``known``. Both are now unless given."""

        now = utc_now()
        when, then = as_time(valid) or now, as_time(known) or max(now, self._latest)
        return tuple(item for item in self.versions.values() if item.holds(when) and item.known(then))

    def history(self, subject: str, predicate: str | None = None, *, known: Time | None = None) -> tuple[FactVersion, ...]:
        """Every value a subject has had, the earliest first, as far as was known at ``known``."""

        then = as_time(known) or max(utc_now(), self._latest)
        found = [item for item in self.versions.values()
                 if item.subject == subject and (predicate is None or item.predicate == predicate) and item.known(then)]
        return tuple(sorted(found, key=lambda item: (item.predicate, item.valid_from or _EARLY, item.object)))

    def graph(self, valid: Time | None = None, *, known: Time | None = None, names: Mapping[str, PropertyNode] | None = None) -> PropertyGraph:
        """The facts :meth:`as_of` gives, as a property graph. ``names`` describes entities whose id is not their name."""

        facts, described = self.as_of(valid, known=known), names or {}
        ids = dict.fromkeys(end for item in facts for end in ([item.subject] if item.is_value else [item.subject, item.object]))
        values: dict[str, dict[str, Any]] = {node_id: {} for node_id in ids}
        for item in facts:
            if item.is_value:
                held = values[item.subject].get(item.predicate)
                values[item.subject][item.predicate] = item.object if held is None else [*([held] if isinstance(held, str) else held), item.object]
        nodes = []
        for node_id in ids:
            node = described.get(node_id) or PropertyNode(node_id=node_id, labels=["Entity"], properties={"name": node_id})
            nodes.append(node.model_copy(update={"properties": {**node.properties, **values[node_id]}}))
        return PropertyGraph(nodes=nodes, edges=[
            PropertyEdge(edge_id=item.version_id, source_id=item.subject, target_id=item.object, type=item.predicate, properties={
                key: value for key, value in (("valid_from", _iso(item.valid_from)), ("valid_to", _iso(item.valid_to)),
                                              ("source_ids", list(item.sources))) if value})
            for item in facts if not item.is_value])

    # ----------------------------------------------------------------- keeping
    def save(self, path: str | Path) -> None:
        content = {"single_valued": sorted(self.single_valued), "versions": [asdict(item) for item in self.versions.values()]}
        Path(path).write_text(json.dumps(content, ensure_ascii=False, default=_iso, indent=1), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> BitemporalFactStore:
        content = json.loads(Path(path).read_text(encoding="utf-8"))
        store = cls(single_valued=content["single_valued"])
        for item in content["versions"]:
            times = {key: as_time(item[key]) for key in ("valid_from", "valid_to", "recorded_at", "replaced_at")}
            store.versions[item["version_id"]] = FactVersion(**{**item, **times, "sources": tuple(item["sources"])})
        return store

    # ----------------------------------------------------------------- parts
    def _believed(self, subject: str, predicate: str) -> list[FactVersion]:
        return [item for item in self.versions.values()
                if item.replaced_at is None and item.subject == subject and item.predicate == predicate]

    @property
    def _latest(self) -> datetime:
        return max((max(item.recorded_at, item.replaced_at or _EARLY) for item in self.versions.values()), default=_EARLY)

    def _now(self, at: Time | None) -> datetime:
        now = as_time(at) or max(utc_now(), self._latest)
        if now < self._latest:
            raise ValueError(f"cannot record something as known at {now}: the store already holds what was known at {self._latest}")
        return now

    def _add(self, item: FactVersion) -> FactVersion:
        item = replace(item, replaced_at=None, version_id=stable_id(
            "fact", item.subject, item.predicate, item.object, _iso(item.valid_from), _iso(item.valid_to), _iso(item.recorded_at)))
        self.versions[item.version_id] = item
        return item

    def _replace(self, item: FactVersion, now: datetime) -> None:
        self.versions[item.version_id] = replace(item, replaced_at=now)


@overload
def as_time(value: Time) -> datetime:
    """A time given is a moment."""


@overload
def as_time(value: None) -> None:
    """No time given is none."""


def as_time(value: Time | None) -> datetime | None:
    """A moment, in UTC unless it says otherwise. ``2021`` and ``2021-05`` are where that year and month begin."""

    if value is None or isinstance(value, datetime):
        return value.replace(tzinfo=UTC) if value and value.tzinfo is None else value
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day, tzinfo=UTC)
    if short := re.fullmatch(r"(\d{4})(?:-(\d{1,2}))?", value.strip()):
        return datetime(int(short[1]), int(short[2] or 1), 1, tzinfo=UTC)
    return as_time(datetime.fromisoformat(value.strip()))


def _outside(item: FactVersion, new: FactVersion) -> list[tuple[datetime | None, datetime | None]]:
    """What is left of the time of ``item`` once ``new`` takes its own.

    An item with no stated end was only thought to last, so it does not come back after ``new``.
    """

    start, end = new.valid_from or _EARLY, new.valid_to or _LATE
    first, last = item.valid_from or _EARLY, item.valid_to or _LATE
    if last <= start or end <= first:
        return [(item.valid_from, item.valid_to)]
    before = [(item.valid_from, new.valid_from)] if first < start else []
    after = [(new.valid_to, item.valid_to)] if end < last and (item.valid_to is not None or start <= first) else []
    return before + after


def _first(one: datetime | None, other: datetime | None) -> datetime | None:
    return None if one is None or other is None else min(one, other)


def _end_of_both(new: FactVersion, item: FactVersion) -> datetime | None:
    if new.valid_to is None or item.valid_to is None and new.valid_to <= (item.valid_from or _EARLY):
        return None
    return new.valid_to if item.valid_to is None else max(new.valid_to, item.valid_to)


def _iso(value: Any) -> str | None:
    return value.isoformat() if value is not None else None


__all__ = ["BitemporalFactStore", "FactVersion", "Time", "as_time"]
