"""Look a claim up in a graph."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable, Mapping
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from knowledge_graphs.capabilities.fact_verification.port import Claim, Outcome, Verdict
from knowledge_graphs.capabilities.graphrag.index import KnowledgeIndex
from knowledge_graphs.capabilities.graphrag.port import Fact
from knowledge_graphs.common.text import singularize, words
from knowledge_graphs.core.registry import variant

_DATE = re.compile(r"\d{4}(-\d{2}(-\d{2}([T ]\d{2}:\d{2}.*)?)?)?")
_FLIPPED: dict[Outcome, Outcome] = {"supported": "refuted", "refuted": "supported", "unknown": "unknown"}
_FILLER = frozenset({"a", "an", "are", "be", "had", "has", "have", "is", "of", "the", "was", "were"})


@variant(
    "fact_verification",
    "claim_verification",
    name="fact_lookup_verifier",
    role="fact_verifier",
    kind="deterministic",
    sources=[
        "s8ebd20068bc",  # FactKG: Fact Verification via Reasoning on Knowledge Graphs (2023)
        "s3ea25a92a24",  # Fact Checking with Knowledge Graphs: a survey (2025)
    ],
)
class FactLookupVerifier:
    """Finds the subject by name and compares what the graph states with what is claimed.

    A graph never lists everything, so a fact that is missing refutes nothing. A claim is
    refuted only if the graph states another value for a relation declared ``single_valued``,
    or if the relation is declared ``complete``; and only if that holds for every entity of
    that name. A value that may be the claimed one spelled differently leaves it unknown.

    ``phrases`` gives other wordings of a relation, and ``inverses`` wordings that turn it
    round: ``{"has artist": ["recorded"]}`` for "Queen recorded Jazz".
    """

    name = "fact_lookup_verifier"

    def __init__(
        self,
        index: KnowledgeIndex,
        *,
        single_valued: Iterable[str] = (),
        complete: Iterable[str] = (),
        phrases: Mapping[str, Iterable[str]] | None = None,
        inverses: Mapping[str, Iterable[str]] | None = None,
    ) -> None:
        self.index = index
        self.single_valued = {relation_key(name) for name in single_valued}
        self.complete = {relation_key(name) for name in complete}
        self._relations: dict[str, set[tuple[str, bool]]] = defaultdict(set)  # wording: relation, turned round
        self._bearers: dict[tuple[str, bool], set[str]] = defaultdict(set)  # the types that have the relation
        for fact in index.facts.values():
            relation = relation_key(fact.predicate)
            self._relations[relation].add((relation, False))
            self._bearers[relation, False] |= index.types[fact.subject_id]
            self._bearers[relation, True] |= index.types[fact.object_id] if fact.object_id else set()
        known = set(self._relations)
        for turned, given in ((False, phrases or {}), (True, inverses or {})):
            for relation, wordings in given.items():
                if relation_key(relation) not in known:
                    raise ValueError(f"the graph has no relation {relation!r}; it has {', '.join(sorted(known))}")
                for wording in wordings:
                    self._relations[relation_key(wording)].add((relation_key(relation), turned))

    def verify(self, claim: Claim) -> Verdict:
        found = self._look_up(claim)
        if claim.negated and found.outcome != "unknown":
            return Verdict(claim, _FLIPPED[found.outcome], found.reason, found.evidence)
        return found

    def _look_up(self, claim: Claim) -> Verdict:
        subjects = self.index.called(claim.subject)
        if not subjects:
            return Verdict(claim, "unknown", f"nothing in the graph is called {claim.subject!r}")
        meant = self._relations.get(relation_key(claim.predicate), set())
        if not meant:
            there = sorted({self.index.facts[item].predicate for entity in subjects for item in self.index.facts_of[entity]})
            return Verdict(claim, "unknown", f"the graph has no relation {claim.predicate!r}; about {claim.subject} it has "
                                             f"{', '.join(there) or 'nothing'}")
        bearing = set().union(*(self._bearers[way] for way in meant))
        stated = {entity: [(fact, turned) for relation, turned in meant for fact in self._stated(entity, relation, turned)]
                  for entity in subjects if self.index.types[entity] & bearing}  # a track has no artist, so the album is meant
        same = [fact for facts in stated.values() for fact, turned in facts if self._same(claim.object, fact, turned)]
        if same:
            return Verdict(claim, "supported", f"the graph states: {same[0].sentence()}", tuple(fact.fact_id for fact in same))
        others = [(fact, turned) for facts in stated.values() for fact, turned in facts]
        if not others:
            return Verdict(claim, "unknown", f"the graph does not say what {claim.subject} {claim.predicate}")
        evidence = tuple(fact.fact_id for fact, _ in others)
        says = f"the graph states: {'; '.join(fact.sentence() for fact, _ in others[:3])}"
        if len(others) > 3:
            says += f"; and {len(others) - 3} more"
        if close := next((_end(fact, turned) for fact, turned in others if self._close(claim.object, fact, turned)), None):
            return Verdict(claim, "unknown", f"the graph has {close!r}, which may or may not be {claim.object!r}", evidence)
        if silent := [entity for entity, facts in stated.items() if not facts]:
            return Verdict(claim, "unknown", f"{len(stated)} such things are called {claim.subject!r}, and of {len(silent)} the graph does "
                                             f"not say this; of the others {says}", evidence)
        if all(relation in self.complete or relation in self.single_valued and not turned for relation, turned in meant):
            return Verdict(claim, "refuted", says, evidence)
        return Verdict(claim, "unknown", f"{says}. There may be others that it does not state", evidence)

    def _stated(self, entity: str, relation: str, turned: bool) -> Iterable[Fact]:
        for item in self.index.facts_of[entity]:
            fact = self.index.facts[item]
            if relation_key(fact.predicate) == relation and entity == (fact.object_id if turned else fact.subject_id):
                yield fact

    def _same(self, claimed: str, fact: Fact, turned: bool) -> bool:
        entity = fact.subject_id if turned else fact.object_id
        if entity is not None:
            return entity in self.index.called(claimed)
        stored = _end(fact, turned)
        if (one := _number(claimed)) is not None and (other := _number(stored)) is not None:
            return one == other
        if _DATE.fullmatch(claimed.strip()) and _DATE.fullmatch(stored):
            return stored.replace(" ", "T").startswith(claimed.strip().replace(" ", "T"))
        return _plain(claimed) == _plain(stored)

    def _close(self, claimed: str, fact: Fact, turned: bool) -> bool:
        """Whether the two may be one value: another precision, spelling or part of it.

        Not if the claimed value is the name of something else of the same type: "Rock" and
        "Rock and Roll" look alike and are two genres.
        """

        from rapidfuzz import fuzz

        stored = _end(fact, turned)
        one, other = _number(claimed), _number(stored)
        if one is not None and other is not None:
            return any(exact.quantize(Decimal(1).scaleb(min(0, int(rough.as_tuple().exponent))), ROUND_HALF_UP) == rough
                       for exact, rough in ((one, other), (other, one)))
        if _DATE.fullmatch(claimed.strip()) and _DATE.fullmatch(stored):
            return claimed.strip().startswith(stored)
        entity = fact.subject_id if turned else fact.object_id
        if entity is not None:
            types = self.index.types
            if any(types[entity] & types[named] for named in self.index.called(claimed)):
                return False
        left, right = " ".join(_plain(claimed)), " ".join(_plain(stored))
        if not left or not right:
            return True
        return bool(max(fuzz.ratio(left, right), fuzz.token_set_ratio(left, right)) >= 80)


def _end(fact: Fact, turned: bool) -> str:
    return fact.subject if turned else fact.object


def relation_key(relation: str) -> str:
    """``has genre``, ``HAS_GENRE`` and ``genres`` as one."""

    plain = [singularize(word) for word in _plain(re.sub(r"[_\W]+", " ", re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", relation)))]
    return " ".join([word for word in plain if word not in _FILLER] or plain)


def _plain(text: str) -> list[str]:
    return [word.casefold() for word in words(text)]


def _number(text: str) -> Decimal | None:
    try:
        found = Decimal(text.strip().replace(",", ""))
    except InvalidOperation:
        return None
    return found.normalize() if found.is_finite() else None


__all__ = ["FactLookupVerifier", "relation_key"]
