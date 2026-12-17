"""Classify research sources against the taxonomy.

A source is assigned to a capability when the capability's own matcher fires
on its title/description. Techniques are only considered inside a matched
capability, which keeps generic technique words ("path", "prompt") from
pulling unrelated sources in. When the text matches nothing, the search topic
that surfaced the source is used as weaker evidence and labelled as such.
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .sources import Source
from .taxonomy import Taxonomy

GENERIC_TITLES = {
    "knowledge graph", "knowledge graphs", "github com", "x com", "hacker news",
    "build software better together", "connected data", "the year of the graph",
}


@dataclass
class Classification:
    capabilities: list[str] = field(default_factory=list)
    techniques: list[str] = field(default_factory=list)
    primary: str | None = None
    evidence: str = "none"  # "text" | "topic" | "none"
    domains: list[str] = field(default_factory=list)
    modalities: list[str] = field(default_factory=list)
    genres: list[str] = field(default_factory=list)
    paradigms: list[str] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    work: str | None = None


def normalise_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def _topic_text(topic: str) -> str:
    return topic.removeprefix("Topic: ").replace("-", " ")


def _match_capabilities(taxonomy: Taxonomy, text: str) -> tuple[list[str], list[str], dict[str, int]]:
    caps, techs, strength = [], [], {}
    for cap in taxonomy.capabilities:
        if cap.regex is None or not cap.regex.search(text):
            continue
        caps.append(cap.id)
        hits = [t.id for t in cap.techniques if t.regex is not None and t.regex.search(text)]
        techs.extend(hits)
        strength[cap.id] = len(hits) * 10 + len(cap.regex.findall(text))
    return caps, techs, strength


def classify_source(taxonomy: Taxonomy, source: Source) -> Classification:
    text = source.text
    result = Classification()
    caps, techs, strength = _match_capabilities(taxonomy, text)
    if caps:
        result.evidence = "text"
    else:
        for topic in source.search_topics:
            t_caps, t_techs, t_strength = _match_capabilities(taxonomy, _topic_text(topic))
            for cap in t_caps:
                if cap not in caps:
                    caps.append(cap)
                    strength[cap] = t_strength[cap]
            techs.extend(t for t in t_techs if t not in techs)
        if caps:
            result.evidence = "topic"
    result.capabilities, result.techniques = caps, techs
    if caps:
        order = {c.id: i for i, c in enumerate(taxonomy.capabilities)}
        result.primary = max(caps, key=lambda c: (strength[c], -order[c]))

    for facet, values in taxonomy.facets.items():
        hits = [v.id for v in values if v.regex is not None and v.regex.search(text)]
        if not hits and facet == "domains":
            for topic in source.search_topics:
                hits.extend(v.id for v in values if v.regex is not None and v.regex.search(_topic_text(topic)) and v.id not in hits)
        setattr(result, facet, hits)
    return result


def classify_all(taxonomy: Taxonomy, sources: list[Source]) -> dict[str, Classification]:
    results = {s.id: classify_source(taxonomy, s) for s in sources}
    _flag_quality(sources, results)
    return results


def _flag_quality(sources: list[Source], results: dict[str, Classification]) -> None:
    """Spam (one title mass-posted in one channel), generic titles, and works
    (the same title published through several channels)."""
    by_title: dict[str, list[Source]] = defaultdict(list)
    for src in sources:
        by_title[normalise_title(src.title)].append(src)
    for title, group in by_title.items():
        words = title.split()
        per_channel = Counter(s.channel for s in group)
        generic = title in GENERIC_TITLES or len(words) <= 2
        for src in group:
            res = results[src.id]
            if per_channel[src.channel] >= 5 and len(words) >= 5:
                res.flags.append("spam_suspect")
            if generic or (len(words) <= 3 and not res.capabilities):
                res.flags.append("generic_title")
            if len(group) > 1 and len(words) >= 5 and len(per_channel) > 1:
                res.work = "w" + hashlib.sha1(title.encode(), usedforsecurity=False).hexdigest()[:10]
