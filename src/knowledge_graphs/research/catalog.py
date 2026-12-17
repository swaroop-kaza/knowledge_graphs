"""Build the research catalog, the intake report and the atlas data.

    research/*.docx ──read──▶ sources ──classify──▶ catalog/generated/
                                                   ├─ sources.jsonl.gz   (every source + classification)
                                                   ├─ manifest.json      (what was ingested, with hashes)
                                                   ├─ insights.json      (evidence behind the conclusions)
                                                   ├─ backlog.json       (what to implement next, and why)
                                                   ├─ intake_report.md   (what changed since the last build)
                                                   ├─ findings.md, landscape.md, sources.md, plan.md
                                                   │                     (the atlas's views as Markdown, for GitHub)
                                                   ├─ capabilities/*.md  (the atlas's capability pages, for GitHub)
                                                   └─ charts/*.svg       (the charts findings.md shows)
                                    atlas/data/    ├─ atlas.json         (everything the UI explains)
                                                   └─ sources.json       (compact searchable source table)

Re-running on unchanged inputs reproduces byte-identical outputs.
"""

from __future__ import annotations

import gzip
import io
import json
import subprocess
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import yaml

from knowledge_graphs.common.files import file_sha256

from ..core.registry import Registry, discover
from . import icons
from .classify import Classification, classify_all
from .docx_index import AppendixIndex, read_appendix
from .insights import KIND_GROUPS, build_insights, ranked, unmatched_terms
from .pages import render_pages
from .sources import Source, build_sources, channel_for
from .taxonomy import Taxonomy, load_taxonomy

ROOT = Path(__file__).resolve().parents[3]


def _dump(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=False) + "\n"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def read_research(research_dir: Path) -> list[tuple[Path, AppendixIndex]]:
    return [(p, read_appendix(p)) for p in sorted(research_dir.glob("*.docx")) if not p.name.startswith("~$")]


def section_diagnostics(index: AppendixIndex) -> dict:
    counted: Counter[tuple[str, ...]] = Counter()
    for entry in index.entries:
        for depth in range(1, len(entry.section) + 1):
            counted[entry.section[:depth]] += 1
    mismatches = [
        {"section": " › ".join(k), "declared": v, "found": counted.get(k, 0)}
        for k, v in index.sections.items()
        if v and v != counted.get(k, 0)
    ]
    tops = sorted({e.section[0] for e in index.entries if e.section})
    unmapped = [t for t in tops if channel_for(index.appendix, t)[0] == "reference" and index.appendix != "D"]
    return {"mismatches": mismatches, "unmapped_sections": unmapped}


def registry_status(taxonomy: Taxonomy, registry: Registry) -> dict[str, dict]:
    status = {}
    for cap in taxonomy.capabilities:
        techs = [t.id for t in cap.techniques]
        variants = registry.variants(cap.id)
        status[cap.id] = {
            "status": registry.status(cap.id, techs),
            "variants": [
                {
                    "technique": v.technique,
                    "name": v.name,
                    "backend": v.backend,
                    "module": v.module,
                    "role": v.role,
                    "kind": v.kind,
                    "inputs": list(v.inputs),
                    "requires": list(v.requires),
                    "sources": list(v.sources),
                }
                for v in variants
            ],
            "techniques_done": sorted({v.technique for v in variants}),
        }
    return status


def build_backlog(taxonomy: Taxonomy, insights: dict, status: dict[str, dict]) -> list[dict]:
    """Rank what to implement next: dependencies first, then evidence and momentum."""
    done = {cid for cid, s in status.items() if s["status"] == "implemented"}
    started = {cid for cid, s in status.items() if s["status"] != "planned"}
    rows = []
    for order, cid in enumerate(insights["build_order"]):
        cap = taxonomy.by_id[cid]
        ev = insights["capabilities"][cid]
        deps = list(cap.data.get("depends_on", []) or [])
        blocked_by = [d for d in deps if d not in done]
        evidence = ev["total"]
        momentum = min(ev["trend"], 5.0)
        score = round((evidence ** 0.5) * (0.6 + 0.4 * momentum), 1)
        rows.append({
            "capability": cid,
            "name": cap.name,
            "layer": cap.layer,
            "status": status[cid]["status"],
            "build_order": order + 1,
            "depends_on": deps,
            "blocked_by": blocked_by,
            "ready": not blocked_by and cid not in done,
            "evidence": evidence,
            "trend": ev["trend"],
            "practice_index": ev["practice_index"],
            "priority_score": score,
            "techniques_total": len(cap.techniques),
            "techniques_done": len(status[cid]["techniques_done"]),
            "in_progress": cid in started and cid not in done,
        })
    return rows


def _source_record(src: Source, res: Classification) -> dict:
    record = src.to_dict()
    record.update({k: v for k, v in asdict(res).items() if v not in (None, [], "none")})
    return record


def _compact_table(taxonomy: Taxonomy, sources: list[Source], results: dict[str, Classification]) -> dict:
    """Column-oriented table with integer codes — small enough to load in a browser."""
    caps = [c.id for c in taxonomy.capabilities]
    techs = [t for c in taxonomy.capabilities for t in (x.id for x in c.techniques)]
    domains = [v.id for v in taxonomy.facets["domains"]]
    genres = [v.id for v in taxonomy.facets["genres"]]
    paradigms = [v.id for v in taxonomy.facets["paradigms"]]
    kinds = sorted({s.kind for s in sources})
    channels = sorted({s.channel for s in sources})
    cap_i = {c: i for i, c in enumerate(caps)}
    tech_i = {t: i for i, t in enumerate(techs)}
    dom_i = {d: i for i, d in enumerate(domains)}
    gen_i = {g: i for i, g in enumerate(genres)}
    par_i = {p: i for i, p in enumerate(paradigms)}
    rows = []
    for src in sorted(sources, key=lambda s: s.id):
        res = results[src.id]
        metric = src.citations or src.stars or src.points or src.downloads or src.likes or 0
        rows.append([
            src.id, src.title, src.url, kinds.index(src.kind), channels.index(src.channel), src.year or 0, metric,
            [cap_i[c] for c in res.capabilities], [tech_i[t] for t in res.techniques if t in tech_i],
            [dom_i[d] for d in res.domains], [gen_i[g] for g in res.genres], [par_i[p] for p in res.paradigms],
            cap_i[res.primary] if res.primary else -1,
            {"text": 0, "topic": 1}.get(res.evidence, 2),
            (1 if "spam_suspect" in res.flags else 0) | (2 if "generic_title" in res.flags else 0),
            (src.venue or src.author or src.language or "")[:80],
            (src.description or "")[:220],
        ])
    return {
        "columns": ["id", "title", "url", "kind", "channel", "year", "metric", "capabilities", "techniques",
                    "domains", "genres", "paradigms", "primary", "evidence", "flags", "byline", "description"],
        "codes": {"kinds": kinds, "channels": channels, "capabilities": caps, "techniques": techs,
                  "domains": domains, "genres": genres, "paradigms": paradigms},
        "rows": rows,
    }


def _source_details(ids: set[str], by_id: dict[str, Source], results: dict[str, Classification]) -> dict:
    out = {}
    for sid in sorted(ids):
        src = by_id[sid]
        out[sid] = {
            "title": src.title, "url": src.url, "kind": src.kind, "channel": src.channel, "year": src.year,
            "byline": src.venue or src.author or src.language, "description": (src.description or "")[:260] or None,
            "citations": src.citations, "stars": src.stars, "points": src.points,
            "downloads": src.downloads, "likes": src.likes, "patent": src.patent_number,
            "primary": results[sid].primary,
        }
    return out


CATALOG_FILE = "catalog/generated/sources.jsonl.gz"


def _read_catalog(data: bytes) -> dict[str, dict]:
    text = gzip.decompress(data).decode()
    return {rec["id"]: rec for rec in map(json.loads, text.splitlines()) if rec}


def load_baseline(root: Path) -> tuple[dict[str, dict] | None, str]:
    """The catalog to diff against: the last committed one, else the previous build on disk.

    Diffing against the commit (not the last run) keeps the intake report stable
    while new research is being reviewed: rebuilding twice does not erase it.
    """
    try:
        committed = subprocess.run(
            ["git", "-C", str(root), "show", f"HEAD:{CATALOG_FILE}"],
            capture_output=True, check=True, timeout=60,
        ).stdout
        return _read_catalog(committed), "last commit"
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    path = root / CATALOG_FILE
    if path.exists():
        return _read_catalog(path.read_bytes()), "previous build"
    return None, "none"


def validate_conclusions(conclusions: dict, insights: dict, source_ids: set[str]) -> list[str]:
    """Every conclusion's evidence path must resolve in the insights, and every cited source must exist."""
    problems = []
    for item in conclusions.get("conclusions", []):
        cid = item.get("id", "?")
        for field in ("id", "title", "claim", "implication"):
            if not item.get(field):
                problems.append(f"conclusion {cid}: missing {field}")
        for ev in item.get("evidence", []):
            value: object = insights
            for key in ev.get("path", []):
                value = value.get(str(key)) if isinstance(value, dict) else None
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                problems.append(f"conclusion {cid}: evidence path {ev.get('path')} does not resolve to a number")
            if ev.get("format") not in ("pct", "int", "x"):
                problems.append(f"conclusion {cid}: evidence format {ev.get('format')!r} is not pct|int|x")
        missing = [sid for sid in item.get("sources", []) if sid not in source_ids]
        if missing:
            problems.append(f"conclusion {cid}: unknown source ids {missing}")
    return problems


def intake_diff(previous: dict[str, dict] | None, sources: list[Source], results: dict[str, Classification],
                taxonomy: Taxonomy, status: dict[str, dict]) -> dict:
    current = {s.id for s in sources}
    if previous is None:
        return {"baseline": True, "new": len(current), "removed": 0, "reclassified": 0, "by_capability": {},
                "new_unclassified": 0, "new_unclassified_terms": []}
    new_ids = current - set(previous)
    removed = set(previous) - current
    by_cap: Counter[str] = Counter()
    new_techniques: Counter[str] = Counter()
    for sid in new_ids:
        res = results[sid]
        by_cap.update(res.capabilities)
        new_techniques.update(res.techniques)
    def tags(capabilities: list[str], techniques: list[str]) -> tuple[list[str], list[str]]:
        return sorted(capabilities), sorted(techniques)

    reclassified = sum(
        1 for sid in current & set(previous)
        if tags(previous[sid].get("capabilities", []), previous[sid].get("techniques", []))
        != tags(results[sid].capabilities, results[sid].techniques)
    )
    new_sources = [s for s in sources if s.id in new_ids]
    return {
        "baseline": False,
        "new": len(new_ids),
        "removed": len(removed),
        "reclassified": reclassified,
        "by_capability": dict(ranked(by_cap)),
        "new_techniques": dict(ranked(new_techniques)),
        "planned_with_new_evidence": [c for c in by_cap if status[c]["status"] == "planned"],
        "implemented_with_new_evidence": [c for c in by_cap if status[c]["status"] != "planned"],
        "new_unclassified": sum(1 for s in new_sources if not results[s.id].capabilities),
        "new_unclassified_terms": unmatched_terms(new_sources, results, n=25),
    }


def render_intake_report(manifest: dict, diff: dict, insights: dict, backlog: list[dict], taxonomy: Taxonomy) -> str:
    t = insights["totals"]
    lines = [
        f"# {icons.HEADING['intake']} Research intake report",
        "",
        "Generated by `make research` from every `.docx` appendix in `research/`. Do not edit by hand.",
        "",
        "## 📦 What was ingested",
        "",
        "| Appendix | Title | Entries | Sections | Count mismatches |",
        "|---|---|---:|---:|---:|",
    ]
    for app in manifest["appendices"]:
        lines.append(f"| {app['code']} | {app['title']} | {app['entries']:,} | {app['sections']:,} | {len(app['mismatches'])} |")
    lines += [
        "",
        f"- **{t['sources']:,} unique sources** from {t['listings']:,} listings (duplicates across sections collapsed by URL).",
        f"- {t['classified_text']:,} classified from their own text, {t['classified_topic']:,} from the search topic only, "
        f"{t['unclassified']:,} not mapped to a capability ({t['tagged_any']:,} carry at least one tag).",
        f"- Excluded from evidence: {t['spam_suspect']:,} spam-suspect listings and {t['bibliometric_map']:,} bibliometric 'knowledge maps'.",
        "",
        "## 🔄 What changed since the last build",
        "",
    ]
    if diff["baseline"]:
        lines.append("First build — this run is the baseline for future intake diffs.")
    else:
        lines += [
            f"Compared with the catalog from the {diff.get('compared_with', 'previous build')}.",
            "",
            f"- {diff['new']:,} new sources, {diff['removed']:,} removed, {diff['reclassified']:,} re-tagged by taxonomy changes.",
            f"- {diff['new_unclassified']:,} new sources fit no capability.",
        ]
        if diff["by_capability"]:
            lines += ["", "| Capability | New sources | Status |", "|---|---:|---|"]
            for cid, n in diff["by_capability"].items():
                lines.append(f"| {taxonomy.by_id[cid].name} | {n} | {backlog_status(backlog, cid)} |")
        if diff["implemented_with_new_evidence"]:
            lines += ["", "**Implemented capabilities with new evidence** — review whether a new technique needs a variant:",
                      ", ".join(diff["implemented_with_new_evidence"])]
        if diff["new_unclassified_terms"]:
            lines += ["", "**Frequent terms in new, unclassified sources** (taxonomy candidates):",
                      ", ".join(f"{term} ({n})" for term, n in diff["new_unclassified_terms"])]
    unmapped = [s for app in manifest["appendices"] for s in app["unmapped_sections"]]
    if unmapped:
        lines += ["", "**Sections with no channel mapping** (add to `sources.CHANNELS`): " + ", ".join(unmapped)]
    lines += [
        "",
        f"## {icons.HEADING['build_order']} Next to implement",
        "",
        "Ready = every dependency implemented. Priority = √evidence × momentum (2025–27 vs 2019–22 paper share).",
        "",
        "| # | Capability | Layer | Status | Evidence | Trend | Blocked by |",
        "|---:|---|---|---|---:|---:|---|",
    ]
    ready = [r for r in backlog if r["ready"]]
    ready.sort(key=lambda r: (-int(r["in_progress"]), r["blocked_by"] != [], -r["priority_score"]))
    for i, row in enumerate(ready[:12], 1):
        lines.append(f"| {i} | {row['name']} | {row['layer']} | {row['status']} | {row['evidence']:,} | ×{row['trend']} | — |")
    lines += [
        "",
        "## ❓ Unclassified — most frequent word pairs",
        "",
        ", ".join(f"{term} ({n})" for term, n in insights["unmatched_terms"][:30]),
        "",
    ]
    return "\n".join(lines)


def backlog_status(backlog: list[dict], cid: str) -> str:
    return next((r["status"] for r in backlog if r["capability"] == cid), "?")


def build(root: Path = ROOT, *, write: bool = True) -> dict:
    research_dir = root / "research"
    generated = root / "catalog" / "generated"
    atlas_data = root / "atlas" / "data"
    taxonomy_path = root / "catalog" / "taxonomy.yaml"
    conclusions_path = root / "catalog" / "conclusions.yaml"

    taxonomy = load_taxonomy(taxonomy_path)
    indexes = read_research(research_dir)
    entries = [e for _, ix in indexes for e in ix.entries]
    sources = build_sources(entries)
    results = classify_all(taxonomy, sources)
    registry = discover()
    problems = registry.check_against({c.id: [t.id for t in c.techniques] for c in taxonomy.capabilities})
    if problems:
        raise ValueError("registry does not match taxonomy: " + "; ".join(problems))
    status = registry_status(taxonomy, registry)
    insights = build_insights(taxonomy, sources, results)
    backlog = build_backlog(taxonomy, insights, status)
    previous, compared_with = load_baseline(root)
    diff = intake_diff(previous, sources, results, taxonomy, status) | {"compared_with": compared_with}

    manifest = {
        "taxonomy_sha256": file_sha256(taxonomy_path),
        "appendices": [
            {
                "code": ix.appendix,
                "file": path.name,
                "sha256": file_sha256(path),
                "title": ix.title,
                "entries": len(ix.entries),
                "sections": len(ix.sections),
                **section_diagnostics(ix),
            }
            for path, ix in indexes
        ],
        "sources": len(sources),
    }

    conclusions = yaml.safe_load(conclusions_path.read_text()) if conclusions_path.exists() else {"conclusions": []}
    by_id = {s.id: s for s in sources}
    # Check against the JSON the atlas reads (keys become strings there).
    problems = validate_conclusions(conclusions, json.loads(_dump(insights)), set(by_id))
    if problems:
        raise ValueError("conclusions.yaml does not match the evidence: " + "; ".join(problems))
    featured: set[str] = set()
    for cap in insights["capabilities"].values():
        for ids in cap["top"].values():
            featured.update(ids)
    for item in conclusions.get("conclusions", []):
        featured.update(item.get("sources", []))
    featured &= set(by_id)

    atlas = {
        "meta": {"sources": len(sources), "appendices": manifest["appendices"], "taxonomy_version": taxonomy.version},
        "layers": taxonomy.layers,
        "icons": icons.for_atlas(),
        "capabilities": [
            {k: v for k, v in cap.data.items() if k not in ("match",)} | {
                "techniques": [{"id": t.id, "name": t.name} for t in cap.techniques],
                "status": status[cap.id],
            }
            for cap in taxonomy.capabilities
        ],
        "facets": {f: [{"id": v.id, "name": v.name} for v in vals] for f, vals in taxonomy.facets.items()},
        "concepts": taxonomy.raw.get("concepts", []),
        "insights": insights,
        "backlog": backlog,
        "conclusions": conclusions,
        "intake": diff,
        "sources": _source_details(featured, by_id, results),
        "kind_groups": KIND_GROUPS,
    }

    outputs = {
        "manifest": manifest, "insights": insights, "backlog": backlog, "diff": diff,
        "atlas": atlas, "sources": sources, "results": results,
    }
    if write:
        generated.mkdir(parents=True, exist_ok=True)
        buf = io.BytesIO()
        with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as gz:
            for src in sorted(sources, key=lambda s: s.id):
                gz.write((json.dumps(_source_record(src, results[src.id]), ensure_ascii=False) + "\n").encode())
        (generated / "sources.jsonl.gz").write_bytes(buf.getvalue())
        _write(generated / "manifest.json", _dump(manifest))
        _write(generated / "insights.json", _dump(insights))
        _write(generated / "backlog.json", _dump(backlog))
        _write(generated / "intake_report.md", render_intake_report(manifest, diff, insights, backlog, taxonomy))
        _write(atlas_data / "atlas.json", json.dumps(atlas, ensure_ascii=False, separators=(",", ":")))
        table = _compact_table(taxonomy, sources, results)
        _write(atlas_data / "sources.json", json.dumps(table, ensure_ascii=False, separators=(",", ":")))
        write_pages(generated, atlas, table)
    return outputs


# Generated files that are not pages of the atlas's views.
NOT_PAGES = {"intake_report.md"}


def write_pages(generated: Path, atlas: dict, sources_table: dict) -> None:
    """Write the Markdown copies of the atlas's views, and drop any page or chart no view has any more."""
    pages = render_pages(json.loads(json.dumps(atlas, ensure_ascii=False)), sources_table)
    owned = [*generated.glob("*.md"), *generated.glob("capabilities/*.md"), *generated.glob("charts/*.svg")]
    for stale in sorted(owned):
        name = stale.relative_to(generated).as_posix()
        if name not in pages and name not in NOT_PAGES:
            stale.unlink()
    for name, text in pages.items():
        _write(generated / name, text)

