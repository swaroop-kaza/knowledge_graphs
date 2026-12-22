"""Read back which sources an item of a built graph, or one of its properties, came from."""

from __future__ import annotations

import re

from knowledge_graphs.common.text import as_list
from knowledge_graphs.domain.models import JsonDict


def origins(properties: JsonDict, name: str | None = None) -> tuple[str, ...]:
    """The names of the sources behind a node or edge, or behind its property ``name``.

    A merged entity takes each property from one of the records it was merged from, so
    its phone number may have another source than its address. A property the graph keeps no
    source for is given the item's own.
    """

    source_of = {item["evidence_id"]: str(item["source_name"]) for item in properties.get("evidence_support", ())}
    chosen = set(as_list(properties.get("property_sources", {}).get(name)))
    read_from = [source_of[evidence_id] for candidate in properties.get("candidate_provenance", ())
                 if candidate["candidate_id"] in chosen for evidence_id in candidate["evidence_ids"] if evidence_id in source_of]
    return tuple(sorted(set(read_from or source_of.values())))


def source_label(source: str) -> str:
    """The last part of a source's name, for readers who need not know the folder or the server it is on."""

    return re.split(r"[/\\]", source.rstrip("/\\"))[-1]


__all__ = ["origins", "source_label"]
