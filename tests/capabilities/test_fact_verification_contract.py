"""Contract tier: a verdict rests on facts that exist, and what the graph does not settle is unknown."""

from __future__ import annotations

from typing import Any

import pytest

from knowledge_graphs.capabilities.fact_verification.grounding import GroundedTextVerifier
from knowledge_graphs.capabilities.fact_verification.lookup import FactLookupVerifier
from knowledge_graphs.capabilities.fact_verification.port import Claim, FactVerifier
from knowledge_graphs.capabilities.graphrag.index import KnowledgeIndex
from knowledge_graphs.capabilities.graphrag.port import Context
from knowledge_graphs.core import discover
from knowledge_graphs.domain.graph_objects import PropertyEdge, PropertyGraph, PropertyNode
from knowledge_graphs.llm.testing import question, scripted_llm, sequence_reply


def studio() -> PropertyGraph:
    """Two tracks are called Jazz, and so is an album; one has no genre."""

    def node(node_id: str, label: str, name: str, **properties: Any) -> PropertyNode:
        return PropertyNode(node_id=node_id, labels=["Entity", label], properties={"name": name, **properties})

    nodes = [
        node("a1", "Artist", "Queen", aliases=["The Queen"]), node("a2", "Artist", "AC/DC"),
        node("b1", "Album", "Jazz", released="1978-11-10T00:00:00", price=8.45, code="J-1"), node("b2", "Album", "Powerage", released="1978"),
        node("t1", "Track", "Mustapha", seconds=182), node("t2", "Track", "Riff Raff", seconds=312, writers="Angus Young, Malcolm Young"),
        node("t3", "Track", "Jazz"), node("t4", "Track", "Jazz"),
        node("g1", "Genre", "Rock"), node("g2", "Genre", "Rock And Roll"), node("g3", "Genre", "Opera"),
    ]
    joined = [("b1", "has_artist", "a1"), ("b2", "has_artist", "a2"), ("t1", "on_album", "b1"), ("t2", "on_album", "b2"),
              ("t1", "has_genre", "g1"), ("t2", "has_genre", "g2"), ("t3", "has_genre", "g1"), ("a1", "played_in", "a2")]
    return PropertyGraph(nodes=nodes, edges=[
        PropertyEdge(edge_id=f"{source}-{kind}-{target}", source_id=source, target_id=target, type=kind) for source, kind, target in joined])


@pytest.fixture(scope="module")
def lookup() -> FactLookupVerifier:
    return FactLookupVerifier(
        KnowledgeIndex(studio()), single_valued=["has_artist", "has genre", "released", "price", "seconds", "writers", "on album"],
        phrases={"has artist": ["is by"], "on_album": ["is on"], "released": ["came out in"]}, inverses={"has artist": ["recorded"]})


# --------------------------------------------------------------------------- lookup
@pytest.mark.parametrize(("subject", "predicate", "object_", "outcome", "why"), [
    ("Jazz", "has artist", "Queen", "supported", "the graph states: Jazz has artist Queen"),
    ("jazz", "HAS_ARTIST", "the queen", "supported", "Jazz has artist Queen"),
    ("The Queen", "recorded", "Jazz", "supported", "Jazz has artist Queen"),
    ("Jazz", "is by", "AC/DC", "refuted", "Jazz has artist Queen"),
    ("Mustapha", "genre", "Opera", "refuted", "Mustapha has genre Rock"),
    ("Mustapha", "genre", "Rock And Roll", "refuted", "a genre of its own is not a spelling of Rock"),
    ("Mustapha", "genre", "Rock music", "unknown", "'Rock', which may or may not be 'Rock music'"),
    ("Riff Raff", "writers", "Angus Young", "unknown", "which may or may not be 'Angus Young'"),
    ("Mustapha", "seconds", "182.0", "supported", "Mustapha seconds 182"),
    ("Mustapha", "seconds", "183", "refuted", "Mustapha seconds 182"),
    ("Jazz", "price", "8.5", "unknown", "'8.45', which may or may not be '8.5'"),
    ("Jazz", "price", "8.6", "refuted", "Jazz price 8.45"),
    ("Jazz", "came out in", "1978", "supported", "Jazz released 1978-11-10"),
    ("Jazz", "came out in", "1978-12", "refuted", "Jazz released 1978-11-10"),
    ("Powerage", "came out in", "1978-05-05", "unknown", "the graph has '1978'"),
    ("Queen", "recorded", "Powerage", "unknown", "There may be others that it does not state"),
    ("Queen", "played in", "Smile", "unknown", "There may be others that it does not state"),
    ("Queen", "genre", "Rock", "unknown", "the graph does not say what Queen genre"),
    ("Jazz", "genre", "Rock", "supported", "one of the two tracks is enough"),
    ("Jazz", "genre", "Opera", "unknown", "2 such things are called 'Jazz', and of 1 the graph does not say this"),
    ("Abba", "recorded", "Arrival", "unknown", "nothing in the graph is called 'Abba'"),
    ("Queen", "was founded in", "London", "unknown", "the graph has no relation 'was founded in'; about Queen it has has artist, played in"),
    ("", "", "", "unknown", "nothing in the graph is called ''"),
])
def test_a_claim_is_supported_refuted_or_left_open(
    lookup: FactLookupVerifier, subject: str, predicate: str, object_: str, outcome: str, why: str,
) -> None:
    verdict = lookup.verify(Claim(subject, predicate, object_))
    assert verdict.outcome == outcome, verdict.reason
    assert why in verdict.reason or outcome in {"supported", "refuted"} and "the graph" not in why
    assert set(verdict.evidence) <= set(lookup.index.facts) and (outcome == "unknown" or verdict.evidence)
    denied = lookup.verify(Claim(subject, predicate, object_, negated=True))
    assert denied.outcome == {"supported": "refuted", "refuted": "supported", "unknown": "unknown"}[outcome]


def test_what_is_missing_refutes_nothing_unless_the_relation_is_declared() -> None:
    claims = [Claim("Queen", "played in", "Smile"), Claim("Mustapha", "has genre", "Opera"), Claim("Queen", "recorded", "Powerage")]
    index = KnowledgeIndex(studio())
    inverses = {"has artist": ["recorded"]}
    assert {FactLookupVerifier(index, inverses=inverses).verify(claim).outcome for claim in claims} == {"unknown"}
    closed = FactLookupVerifier(index, complete=["played_in", "has_genre", "has_artist"], inverses=inverses)
    assert {closed.verify(claim).outcome for claim in claims} == {"refuted"}
    with pytest.raises(ValueError, match="the graph has no relation 'painted'; it has"):
        FactLookupVerifier(index, phrases={"painted": ["drew"]})


# --------------------------------------------------------------------------- text
def grounded(lookup: FactLookupVerifier, *replies: str, facts: bool = True) -> GroundedTextVerifier:
    class Nearby:
        name = "nearby"

        def retrieve(self, question: str) -> Context:
            return Context(question, self.name, facts=tuple(lookup.index.facts.values()) if facts else ())

    return GroundedTextVerifier(lookup, scripted_llm(sequence_reply(replies, then="NOT SAID")), retriever=Nearby())


@pytest.mark.parametrize(("said", "reply", "outcome", "why"), [
    ("Jazz is by Queen.", "SUPPORTED", "supported", "Jazz has artist Queen"),
    ("Mustapha has the genre Opera.", "CONTRADICTED", "refuted", "Mustapha has genre Rock"),
    ("Mustapha lasts 200 seconds.", "CONTRADICTED", "refuted", "Mustapha seconds 182"),
    ("Mustapha is not in the genre Opera.", "SUPPORTED", "supported", "Mustapha has genre Rock"),
    ("Mustapha isn't in the genre Rock.", "CONTRADICTED", "refuted", "Mustapha has genre Rock"),
    # a model that is wrong is not believed
    ("Jazz is by AC/DC.", "SUPPORTED", "unknown", "the graph states nothing here about AC/DC, Jazz"),
    ("Jazz is by Queen and by Abba.", "SUPPORTED", "unknown", "Abba"),
    ("Jazz by Queen came out in 1979.", "SUPPORTED", "unknown", "1979"),
    ("Jazz is by Queen.", "CONTRADICTED", "unknown", "nothing that rules this out"),
    ("Queen is not the artist of Jazz.", "SUPPORTED", "unknown", "nothing that rules this out"),
    ("Queen toured a lot.", "SUPPORTED", "unknown", "the graph states nothing here about Queen"),
    # nor one that does not say
    ("Jazz is by Queen.", "NOT SAID", "unknown", "does not settle this"),
    ("Jazz is by Queen.", "perhaps", "unknown", "not one of"),
])
def test_a_models_reading_counts_only_if_the_graph_confirms_it(
    lookup: FactLookupVerifier, said: str, reply: str, outcome: str, why: str,
) -> None:
    verdict = grounded(lookup, reply, reply).verify(Claim("", "", "", text=said))
    assert (verdict.outcome, why in verdict.reason) == (outcome, True), verdict
    assert set(verdict.evidence) <= set(lookup.index.facts) and (outcome == "unknown" or verdict.evidence)


def test_a_text_is_checked_sentence_by_sentence(lookup: FactLookupVerifier) -> None:
    checking = grounded(lookup, "SUPPORTED", "CONTRADICTED", "NOT SAID")
    report = checking.check("Jazz is by Queen. Riff Raff is on the album Jazz. Queen won a prize.")
    assert [verdict.outcome for verdict in report.verdicts] == ["supported", "refuted", "unknown"]
    assert report.outcome == "refuted" and [verdict.claim.text for verdict in report.of("refuted")] == ["Riff Raff is on the album Jazz."]
    assert grounded(lookup, "SUPPORTED").check("Jazz is by Queen.").outcome == "supported"
    assert grounded(lookup).check("").outcome == "unknown"
    prompt = question(checking.llm.implementation.calls[1][0])  # type: ignore[attr-defined]
    assert prompt.index("Riff Raff on album Powerage") < prompt.index("Mustapha has genre Rock"), "what bears on it comes first"
    assert "only one of each of these: " in prompt and "played in" not in prompt.split("only one of each of these: ")[1].split("\n")[0]


def test_nothing_retrieved_is_unknown_without_asking_a_model(lookup: FactLookupVerifier) -> None:
    silent = grounded(lookup, "SUPPORTED", facts=False)
    assert silent.verify(Claim("Abba", "recorded", "Arrival")).outcome == "unknown"
    assert not silent.llm.implementation.calls  # type: ignore[attr-defined]


def test_both_are_registered_behind_the_port(lookup: FactLookupVerifier) -> None:
    made = [lookup, grounded(lookup)]
    assert {spec.name for spec in discover().by_role("fact_verifier")} == {verifier.name for verifier in made}
    assert all(isinstance(verifier, FactVerifier) for verifier in made)
