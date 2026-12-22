"""Fast tier: cutting documents into passages, finding names in a text, and what a busy server asks for."""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from knowledge_graphs.capabilities.document_ingestion.chunking import SentenceChunker
from knowledge_graphs.common.http import HTTPError, request
from knowledge_graphs.common.text import longest_names, words
from knowledge_graphs.domain.models import SourceRecord

DOCUMENT = "Ada leads Search. She joined in 2019. " + "Search owns ranking and it serves every page. " * 6 + "Bo left."


@pytest.mark.parametrize(("max_words", "overlap"), [(12, 0), (12, 1), (20, 2), (3, 1), (1, 0)])
def test_passages_cover_the_document_and_know_their_place(max_words: int, overlap: int) -> None:
    source = SourceRecord.from_text(DOCUMENT, source_name="memory://team")
    pieces = SentenceChunker(max_words=max_words, overlap=overlap).preprocess(source)
    end = 0
    for index, piece in enumerate(pieces):
        start, text = piece.metadata["chunk_start"], piece.content or ""
        assert DOCUMENT[start : start + len(text)] == text and text.endswith(".")
        assert piece.metadata["chunk_of"] == source.source_id and piece.metadata["chunk_index"] == index
        assert len(text.split()) <= max_words or text.count(".") == 1, "only one long sentence may pass the limit"
        assert not DOCUMENT[end:start].strip(), "nothing is left out"
        end = start + len(text)
    assert end == len(DOCUMENT) and len({piece.source_id for piece in pieces}) == len(pieces)
    assert [piece.source_id for piece in SentenceChunker(max_words=max_words, overlap=overlap).preprocess(source)] == [
        piece.source_id for piece in pieces]


def test_a_passage_begins_with_the_end_of_the_one_before() -> None:
    source = SourceRecord.from_text(DOCUMENT, source_name="memory://team")
    first, second, *_ = SentenceChunker(max_words=10, overlap=1).preprocess(source)
    assert (first.content or "").endswith("She joined in 2019.") and (second.content or "").startswith("She joined in 2019.") is False
    first, second, *_ = SentenceChunker(max_words=15, overlap=1).preprocess(source)
    assert (first.content or "").splitlines()[-1].endswith((second.content or "").split(".")[0] + ".")


def test_a_short_document_stays_as_it_is_and_odd_limits_are_refused() -> None:
    for text in ("One sentence.", ""):
        source = SourceRecord.from_text(text, source_name="memory://short")
        assert SentenceChunker().preprocess(source) == [source]
    for wrong in ({"max_words": 0}, {"overlap": -1}):
        with pytest.raises(ValueError, match="max_words"):
            SentenceChunker(**wrong)


def test_words_keep_the_signs_that_belong_to_a_name() -> None:
    assert words("AC/DC's C++, O'Brien & Sons (v4.2)!") == ["AC/DC's", "C++", "O'Brien", "Sons", "v4.2"]
    names = {("new", "york"), ("new", "york", "times"), ("times",)}
    assert list(longest_names(["the", "new", "york", "times", "in", "new", "york"], names, max_words=3)) == [
        (1, ("new", "york", "times")), (5, ("new", "york"))]


@pytest.mark.parametrize(("header", "seconds"), [("24", 24.0), (None, None), ("Wed, 21 Oct 2026 07:28:00 GMT", None)])
def test_a_busy_server_can_say_how_long_to_wait(header: str | None, seconds: float | None) -> None:
    class Busy(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(429)
            if header is not None:
                self.send_header("Retry-After", header)
            self.end_headers()

        def log_message(self, *_: object) -> None:
            """Keep the test output clean."""

    server = HTTPServer(("127.0.0.1", 0), Busy)
    threading.Thread(target=server.handle_request, daemon=True).start()
    with pytest.raises(HTTPError) as refused:
        request(f"http://127.0.0.1:{server.server_port}/")
    server.server_close()
    assert refused.value.status == 429 and refused.value.retry_after == seconds
