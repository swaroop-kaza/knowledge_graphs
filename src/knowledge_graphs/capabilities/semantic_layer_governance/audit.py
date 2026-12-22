"""An append-only log in which a changed, removed or reordered record shows."""

from __future__ import annotations

import json
import threading
from pathlib import Path

from knowledge_graphs.domain.models import JsonDict, canonical_json, canonical_sha256, utc_now

_START = "0" * 64


class AuditLog:
    """Numbered, timed records, each sealed with a digest over itself and the record before.

    With a ``path`` every record is on disk before :meth:`append` returns, one JSON object a
    line, and an existing file is continued. One process may write a file at a time. The
    seals show tampering to whoever also knows :attr:`seal`; someone who can rewrite the whole
    file can seal it anew, so keep the last seal somewhere else.
    """

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else None
        self._lock = threading.Lock()
        self._records: list[JsonDict] = []
        if self.path is not None and self.path.exists():
            self._records = [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines() if line]
            if problems := self.problems():
                raise ValueError(f"{self.path}: {problems[0]}. Keep the file as evidence and start a new one")

    @property
    def seal(self) -> str:
        """The digest of the last record, which depends on all before it."""

        return str(self._records[-1]["sha256"]) if self._records else _START

    def append(self, kind: str, body: JsonDict) -> JsonDict:
        with self._lock:
            record = json.loads(canonical_json({"number": len(self._records) + 1, "at": utc_now(), "kind": kind,
                                                "body": body, "previous": self.seal}))
            record["sha256"] = canonical_sha256(record)
            if self.path is not None:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with self.path.open("a", encoding="utf-8") as file:
                    file.write(canonical_json(record) + "\n")
            self._records.append(record)
            return record

    def records(self, kind: str | None = None) -> list[JsonDict]:
        return [record for record in self._records if kind in (None, record["kind"])]

    def problems(self) -> list[str]:
        """Every record that is not what was written there; empty when the log is whole."""

        found, previous = [], _START
        for number, record in enumerate(self._records, start=1):
            unsealed = {key: value for key, value in record.items() if key != "sha256"}
            if record.get("sha256") != canonical_sha256(unsealed):
                found.append(f"record {number} was changed")
            elif record.get("number") != number or record.get("previous") != previous:
                found.append(f"a record before number {number} was removed, added or moved")
            previous = str(record.get("sha256"))
        return found


__all__ = ["AuditLog"]
