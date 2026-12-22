#!/usr/bin/env python3
"""Copy a small part of Wikidata for offline entity linking and fact checking.

The names come from the development split of the WikiANN sentences on disk. For each name
the script asks Wikidata's own search for the entities it may mean, so the slice holds the
look-alikes that make linking hard, and records names Wikidata has no entry for. It then
copies those entities, and the names of the things their statements mention.

Wikidata changes every day, so a second run gives other data: that is a new version in
``benchmarks/reference_graphs.yaml``, not a replacement. It stops at ``--max-mb``.
"""

from __future__ import annotations

import argparse
import gzip
import json
import random
import re
import sys
import time
from collections.abc import Iterable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from knowledge_graphs.capabilities.benchmark_datasets.cards import (  # noqa: E402
    load_cards,
    load_split,
)
from knowledge_graphs.capabilities.open_knowledge_graphs.wikidata import (  # noqa: E402
    LANGUAGES,
    mentioned_ids,
    slice_entity,
    write_slice,
)
from knowledge_graphs.common.batching import chunks  # noqa: E402
from knowledge_graphs.common.files import file_digest  # noqa: E402
from knowledge_graphs.common.http import HTTPError, request, verified_tls_context  # noqa: E402
from knowledge_graphs.domain.models import canonical_sha256  # noqa: E402

ENDPOINT = "https://www.wikidata.org/w/api.php"
USER_AGENT = "knowledge-graphs-research/0.1 (small offline Wikidata slice)"
OUTPUT = ROOT / "data" / "external" / "experiment_datasets" / "wikidata" / "wikidata_slice_v1.jsonl.gz"
SEED = 20261222
_BUSY = frozenset({"maxlag", "ratelimited", "cirrussearch-too-busy-error"})
_PLAIN_NAME = re.compile(r"[^\W\d_][\w-]*(?: [\w-]+)*")


class Wikidata:
    """The API, one request at a time, slowly, with a limit on the bytes received.

    Every reply is kept in ``cache``, so a run that was stopped goes on where it was.
    """

    def __init__(self, max_bytes: int, cache: Path, pause: float) -> None:
        self.max_bytes, self.cache, self.pause = max_bytes, cache, pause
        self.received, self.requests = 0, 0
        self._tls = verified_tls_context()
        cache.mkdir(parents=True, exist_ok=True)

    def get(self, **params: Any) -> dict[str, Any]:
        kept = self.cache / f"{canonical_sha256(params)}.json.gz"
        if kept.exists():
            return json.loads(gzip.decompress(kept.read_bytes()))
        for attempt in range(1, 9):
            if self.received >= self.max_bytes:
                raise SystemExit(f"stopped: {self.received / 1e6:.1f} MB received, the limit is {self.max_bytes / 1e6:.0f} MB")
            time.sleep(self.pause)
            try:
                response = request(
                    ENDPOINT,
                    params={"format": "json", "formatversion": 1, "maxlag": 5, **params},
                    headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"},
                    tls_context=self._tls,
                )
            except HTTPError as exc:
                if exc.status not in (429, 500, 502, 503, 504):
                    raise
                time.sleep((exc.retry_after or 10) + 5 * attempt)
                continue
            self.received += len(response.body)
            self.requests += 1
            body = gzip.decompress(response.body) if response.body[:2] == b"\x1f\x8b" else response.body
            payload: dict[str, Any] = json.loads(body)
            if payload.get("error", {}).get("code") in _BUSY:
                time.sleep(10 * attempt)
                continue
            if "error" in payload:
                raise SystemExit(f"Wikidata refused the request: {payload['error']}")
            kept.write_bytes(gzip.compress(body))
            return payload
        raise SystemExit("Wikidata is too busy; run the same command again later, it goes on where it stopped")

    def search(self, name: str, limit: int) -> list[str]:
        found = self.get(action="wbsearchentities", search=name, language="en", uselang="en", type="item", limit=limit)
        return [hit["id"] for hit in found["search"]]

    def entities(self, ids: Iterable[str], props: str, batch: int) -> Iterator[dict[str, Any]]:
        for group in chunks(sorted(ids), batch):
            found = self.get(action="wbgetentities", ids="|".join(group), props=props, languages="|".join(LANGUAGES))
            yield from (entity for entity in found["entities"].values() if "missing" not in entity)


def development_names() -> list[str]:
    """The distinct names annotated in the development split, shuffled; the test split is not read for them."""

    items = load_split(load_cards(ROOT)["wikiann_en", "2"], "dev", ROOT)
    names = {item.text[start:end] for item in items for start, end, _type in item.gold}  # type: ignore[attr-defined]
    usable = sorted(name for name in names if len(name) > 2 and _PLAIN_NAME.fullmatch(name))
    random.Random(SEED).shuffle(usable)  # noqa: S311 (seeded, for a reproducible sample; never a secret)
    return usable


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--entities", type=int, default=500, help="stop looking names up once this many entities are found")
    parser.add_argument("--candidates", type=int, default=7, help="entities to take per name")
    parser.add_argument("--max-mb", type=float, default=50, help="stop when this much has been received")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--cache", type=Path, required=True, help="keep every reply here, to go on after a stop")
    parser.add_argument("--pause", type=float, default=6, help="seconds before each request")
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit(f"{args.output} exists; a new copy is a new version, so give another --output")

    started, wikidata = datetime.now(UTC), Wikidata(int(args.max_mb * 1e6), args.cache, args.pause)
    searches: dict[str, list[str]] = {}
    wanted: set[str] = set()
    for name in development_names():
        if len(wanted) >= args.entities:
            break
        searches[name] = wikidata.search(name, args.candidates)
        wanted.update(searches[name])
    print(f"{len(searches)} names, {len(wanted)} entities; {wikidata.received / 1e6:.1f} MB so far", flush=True)

    entities = [slice_entity(raw) for raw in
                wikidata.entities(wanted, "info|labels|descriptions|aliases|claims|sitelinks", batch=20)]
    print(f"{len(entities)} entities copied; {wikidata.received / 1e6:.1f} MB so far", flush=True)
    mentioned = set().union(*map(mentioned_ids, entities)) - {entity["id"] for entity in entities}
    labels = {raw["id"]: name for raw in wikidata.entities(mentioned, "labels", batch=50)
              if (name := slice_entity(raw)["label"])}

    args.output.parent.mkdir(parents=True, exist_ok=True)
    header = {"source": ENDPOINT, "licence": "CC0-1.0", "retrieved_at": started.isoformat(timespec="seconds"),
              "names_from": "wikiann_en v2, development split", "searches": searches}
    write_slice(args.output, header, entities, labels)
    digest, size = file_digest(args.output)
    print(f"{wikidata.requests} requests, {wikidata.received / 1e6:.1f} MB received\n{args.output}\n"
          f"sha256: {digest}\nbytes: {size}\nentities: {len(entities)}, names only: {len(labels)} of {len(mentioned)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
