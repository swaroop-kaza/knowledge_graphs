"""Aggregate classified sources into the evidence behind the research conclusions.

Everything here is a pure function of the catalog, so conclusions refresh
automatically when new research is ingested. Spam-suspect sources are counted
in totals but excluded from every evidence figure; bibliometric "knowledge
maps" (CiteSpace etc.) are excluded from capability evidence.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict

from .classify import Classification
from .sources import Source
from .taxonomy import Taxonomy, build_order


def ranked(counts: Counter, n: int | None = None) -> list[tuple]:
    """``Counter.most_common`` with ties broken by key, so outputs never depend on hash order."""
    items = sorted(counts.items(), key=lambda kv: (-kv[1], str(kv[0])))
    return items if n is None else items[:n]


KIND_GROUPS = {
    "paper": "research",
    "repository": "code", "demo": "code",
    "post": "practice", "article": "practice", "discussion": "practice", "video": "practice", "report": "practice",
    "model": "artefact", "dataset": "artefact",
    "patent": "patent",
    "reference": "reference",
}
PERIODS = (("≤2018", 0, 2018), ("2019–2022", 2019, 2022), ("2023–2024", 2023, 2024), ("2025–2027", 2025, 2027))
TOP_N = 8
_STOP = set(
    ["a", "an", "the", "of", "for", "and", "in", "on", "with", "to", "via", "from", "by", "based", "using", "towards", "toward", "as", "at", "into", "is", "are", "its", "their", "our", "over", "under", "through", "between", "knowledge", "graph", "graphs", "kg", "kgs", "knowledge-graph", "knowledge-based", "new", "approach", "method", "framework", "model", "models", "study", "system", "systems", "analysis", "research", "application", "applications", "how", "your", "what", "you", "that", "this", "it", "why", "can", "be"]
)


def period_of(year: int | None) -> str | None:
    if year is None:
        return None
    for name, lo, hi in PERIODS:
        if lo <= year <= hi:
            return name
    return None


def _usable(res: Classification) -> bool:
    return "spam_suspect" not in res.flags and "bibliometric_map" not in res.genres


def _rank_key(src: Source) -> tuple:
    return (src.citations or src.stars or src.points or src.downloads or src.likes or 0, src.year or 0)


def build_insights(taxonomy: Taxonomy, sources: list[Source], results: dict[str, Classification]) -> dict:
    usable = [s for s in sources if _usable(results[s.id])]
    papers = [s for s in usable if s.kind == "paper"]
    group_totals = Counter(KIND_GROUPS.get(s.kind, "reference") for s in usable)
    period_totals = Counter(period_of(s.year) for s in papers)

    totals = {
        "sources": len(sources),
        "usable": len(usable),
        "by_kind": dict(ranked(Counter(s.kind for s in sources))),
        "by_channel": dict(ranked(Counter(s.channel for s in sources))),
        "by_group": dict(ranked(group_totals)),
        "listings": sum(len(s.listed_in) for s in sources),
        "spam_suspect": sum("spam_suspect" in r.flags for r in results.values()),
        "generic_title": sum("generic_title" in r.flags for r in results.values()),
        "bibliometric_map": sum("bibliometric_map" in r.genres for r in results.values()),
        "multi_channel_works": len({r.work for r in results.values() if r.work}),
        "classified_text": sum(r.evidence == "text" for r in results.values()),
        "classified_topic": sum(r.evidence == "topic" for r in results.values()),
        "unclassified": sum(r.evidence == "none" for r in results.values()),
        "tagged_any": sum(bool(r.capabilities or r.domains or r.genres) for r in results.values()),
    }
    papers_per_year = Counter(s.year for s in papers if s.year)

    caps: dict[str, dict] = {}
    cap_sources: dict[str, list[Source]] = defaultdict(list)
    for src in usable:
        for cap_id in results[src.id].capabilities:
            cap_sources[cap_id].append(src)

    for cap in taxonomy.capabilities:
        members = cap_sources.get(cap.id, [])
        res = [results[s.id] for s in members]
        group = Counter(KIND_GROUPS.get(s.kind, "reference") for s in members)
        cap_papers = [s for s in members if s.kind == "paper"]
        by_period = Counter(period_of(s.year) for s in cap_papers)
        share = {
            name: round(by_period[name] / period_totals[name], 5) if period_totals[name] else 0.0
            for name, _, _ in PERIODS
        }
        older, recent = share["2019–2022"], share["2025–2027"]
        trend = round((recent + 1e-4) / (older + 1e-4), 2)
        research_share = group["research"] / group_totals["research"] if group_totals["research"] else 0
        practice_n = group["practice"] + group["code"]
        practice_total = group_totals["practice"] + group_totals["code"]
        practice_share = practice_n / practice_total if practice_total else 0
        practice_index = round((practice_share + 1e-4) / (research_share + 1e-4), 2)

        def top(kind_filter, key=_rank_key, n=TOP_N, pool=members):
            chosen = sorted((s for s in pool if kind_filter(s)), key=key, reverse=True)[:n]
            return [s.id for s in chosen]

        co = Counter(c for r in res for c in r.capabilities if c != cap.id)
        caps[cap.id] = {
            "total": len(members),
            "text_evidence": sum(r.evidence == "text" for r in res),
            "primary": sum(r.primary == cap.id for r in res),
            "by_group": dict(ranked(group)),
            "papers_by_year": dict(sorted(Counter(s.year for s in cap_papers if s.year).items())),
            "share_by_period": share,
            "trend": trend,
            "practice_index": practice_index,
            "techniques": dict(ranked(Counter(t for r in res for t in r.techniques if t in {x.id for x in cap.techniques}))),
            "domains": dict(ranked(Counter(d for r in res for d in r.domains), 8)),
            "paradigms": dict(ranked(Counter(p for r in res for p in r.paradigms))),
            "co_capabilities": dict(ranked(co, 6)),
            "top": {
                "papers": top(lambda s: s.kind == "paper"),
                "repositories": top(lambda s: s.kind == "repository"),
                "practice": top(lambda s: KIND_GROUPS.get(s.kind) == "practice", key=lambda s: (s.points or 0, s.date or "", s.year or 0)),
                "artefacts": top(lambda s: s.kind in ("model", "dataset")),
                "patents": top(lambda s: s.kind == "patent", key=lambda s: (s.year or 0,)),
                "recent_papers": top(lambda s: s.kind == "paper" and (s.year or 0) >= 2026, key=lambda s: (s.date or str(s.year or ""), s.citations or 0)),
                "surveys": top(lambda s: s.kind == "paper" and "survey" in results[s.id].genres),
                "tutorials": top(lambda s: "tutorial" in results[s.id].genres and s.kind != "paper", key=lambda s: (s.points or s.stars or 0, s.year or 0)),
            },
        }

    layers = {}
    for layer in taxonomy.layers:
        ids = [c.id for c in taxonomy.capabilities if c.layer == layer["id"]]
        layer_sources = {s.id for c in ids for s in cap_sources.get(c, [])}
        layers[layer["id"]] = {"capabilities": ids, "sources": len(layer_sources)}

    paradigm_by_period: dict[str, dict[str, float]] = {}
    for value in taxonomy.facets["paradigms"]:
        counts = Counter(period_of(s.year) for s in papers if value.id in results[s.id].paradigms)
        paradigm_by_period[value.id] = {
            name: round(counts[name] / period_totals[name], 4) if period_totals[name] else 0.0 for name, _, _ in PERIODS
        }
    paradigm_by_year: dict[str, dict[int, float]] = {}
    for value in taxonomy.facets["paradigms"]:
        year_counts = Counter(s.year for s in papers if s.year and value.id in results[s.id].paradigms)
        paradigm_by_year[value.id] = {
            y: round(year_counts[y] / papers_per_year[y], 4) for y in sorted(papers_per_year) if y >= 2012 and papers_per_year[y] >= 30
        }

    domain_caps: dict[str, dict] = {}
    for value in taxonomy.facets["domains"]:
        members = [s for s in usable if value.id in results[s.id].domains]
        domain_caps[value.id] = {
            "total": len(members),
            "capabilities": dict(ranked(Counter(c for s in members for c in results[s.id].capabilities), 8)),
        }

    facet_totals = {
        facet: dict(ranked(Counter(v for s in usable for v in getattr(results[s.id], facet))))
        for facet in ("domains", "modalities", "genres", "paradigms")
    }

    return {
        "totals": totals,
        "periods": [p[0] for p in PERIODS],
        "period_totals": {k: period_totals[k] for k, _, _ in PERIODS},
        "papers_per_year": dict(sorted((y, n) for y, n in papers_per_year.items())),
        "capabilities": caps,
        "layers": layers,
        "paradigms_by_period": paradigm_by_period,
        "paradigms_by_year": paradigm_by_year,
        "domains": domain_caps,
        "facets": facet_totals,
        "build_order": build_order(taxonomy),
        "unmatched_terms": unmatched_terms(sources, results),
    }


def unmatched_terms(sources: list[Source], results: dict[str, Classification], n: int = 40) -> list[tuple[str, int]]:
    """Frequent word pairs among sources no capability explains — candidates for new taxonomy entries."""
    pairs: Counter[str] = Counter()
    for src in sources:
        res = results[src.id]
        if res.capabilities or not _usable(res) or "generic_title" in res.flags:
            continue
        words = [w for w in re.findall(r"[a-z][a-z0-9\-]+", src.text.lower()) if w not in _STOP]
        pairs.update({f"{a} {b}" for a, b in zip(words, words[1:], strict=False)})
    return ranked(pairs, n)
