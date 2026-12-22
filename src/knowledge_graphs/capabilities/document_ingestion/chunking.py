"""Cut long documents into passages, keeping each one's place in the document."""

from __future__ import annotations

from knowledge_graphs.common.text import sentence_spans
from knowledge_graphs.core.registry import variant
from knowledge_graphs.domain.models import SourceRecord


@variant(
    "document_ingestion",
    "chunking",
    name="sentence_chunker",
    role="preprocessor",
    kind="rules",
    inputs=("text",),
    sources=[
        "sd523cf7d85f",  # TKG-RAG: A Retrieval-Augmented Generation Framework with Text-chunk Knowledge Graph (2024)
        "sb32f19fe1af",  # Beyond Chunk-Local Extraction: Cross-Chunk Graph Augmentation for GraphRAG (2026)
        "s434b45cef01",  # lesteroliver911/contextual-chunking-graphpowered-rag
    ],
)
class SentenceChunker:
    """Passages of whole sentences, up to ``max_words`` long.

    Each passage starts with the last ``overlap`` sentences of the one before, so a "she" or
    "this service" is more often beside the name it stands for. A sentence longer than the
    limit becomes a passage of its own rather than being cut. ``chunk_of`` and ``chunk_start``
    in a passage's metadata say where it was taken from.
    """

    name = "sentence_chunker"

    def __init__(self, *, max_words: int = 120, overlap: int = 1) -> None:
        if max_words < 1 or overlap < 0:
            raise ValueError("max_words must be at least 1 and overlap 0 or more")
        self.max_words = max_words
        self.overlap = overlap

    def preprocess(self, source: SourceRecord) -> list[SourceRecord]:
        """The passages of one document; a document that fits in one is returned as it is."""

        text = source.content or ""
        pieces = self._pieces(text)
        if len(pieces) < 2:
            return [source]
        return [
            source.derive_snapshot(
                content=text[start:end], records=[],
                metadata={**source.metadata, "chunk_of": source.source_id, "chunk_start": start, "chunk_index": index},
                # the place too, or a sentence that a document repeats would be two passages with one id
                transformation=self.name, transformation_version=f"1:{self.max_words}:{self.overlap}:{start}",
            )
            for index, (start, end) in enumerate(pieces)
        ]

    def _pieces(self, text: str) -> list[tuple[int, int]]:
        pieces: list[tuple[int, int]] = []
        held: list[tuple[int, int, int]] = []
        for start, end in sentence_spans(text):
            words = len(text[start:end].split())
            if held and sum(size for *_, size in held) + words > self.max_words:
                pieces.append((held[0][0], held[-1][1]))
                held = held[len(held) - self.overlap :] if self.overlap else []
                while held and sum(size for *_, size in held) + words > self.max_words:
                    held.pop(0)
            held.append((start, end, words))
        return [*pieces, (held[0][0], held[-1][1])] if held else pieces


__all__ = ["SentenceChunker"]
