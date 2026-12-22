"""``open_knowledge_graphs``: public knowledge graphs, read from a fixed local copy.

Every reference graph implements
:class:`~knowledge_graphs.capabilities.open_knowledge_graphs.port.ReferenceKG`. Entity
linking and the benchmarks ask it, never a live server, so the same question gets the
same answer on every run and a result can name the copy it came from.
"""

from knowledge_graphs.capabilities.open_knowledge_graphs.port import (
    ReferenceEntity,
    ReferenceFact,
    ReferenceKG,
    ReferenceMatch,
    SnapshotVersion,
)

__all__ = ["ReferenceEntity", "ReferenceFact", "ReferenceKG", "ReferenceMatch", "SnapshotVersion"]
