"""Deterministic text helpers: label singularisation, list coercion, sentences, words and names in a text."""

from __future__ import annotations

import re
from collections.abc import Container, Iterator, Sequence
from typing import Any

_WORD_RE = re.compile(r"[^\W_]+(?:[.'’&/-][^\W_]+)*[+#]*")
_SENTENCE_END_RE = re.compile(r"[.!?]+(?=\s|$)|\n")


def sentence_spans(text: str) -> list[tuple[int, int]]:
    """``(start, end)`` of each sentence, whitespace trimmed.

    A sentence ends at ``.``/``!``/``?`` followed by whitespace or the end, or at a
    newline, so ``release 4.2`` and ``api.example.com`` stay inside one sentence.
    """
    spans: list[tuple[int, int]] = []

    def add(start: int, end: int) -> None:
        while start < end and text[start].isspace():
            start += 1
        while end > start and text[end - 1].isspace():
            end -= 1
        if end > start:
            spans.append((start, end))

    start = 0
    for match in _SENTENCE_END_RE.finditer(text):
        end = match.start() if match.group() == "\n" else match.end()
        add(start, end)
        start = match.end()
    add(start, len(text))
    return spans


def words(text: str) -> list[str]:
    """The words of ``text`` as written. ``C++``, ``AC/DC``, ``O'Brien`` and ``4.2`` are one word each."""

    return _WORD_RE.findall(text)


def longest_names(
    text: Sequence[str], names: Container[tuple[str, ...]], *, max_words: int
) -> Iterator[tuple[int, tuple[str, ...]]]:
    """Each name in a text and the place of its first word; where several fit, the longest, and none twice over.

    Both the text and the names are given as words, in the same letter case.
    """

    place = 0
    while place < len(text):
        for length in range(min(max_words, len(text) - place), 0, -1):
            name = tuple(text[place : place + length])
            if name in names:
                yield place, name
                place += length
                break
        else:
            place += 1


_INVARIANT_ENDINGS = ("ss", "us", "is", "sis", "series", "species")
_ES_ENDINGS = ("ses", "xes", "zes", "ches", "shes")


def singularize(token: str) -> str:
    """Singular form of an English plural label (``companies`` -> ``company``).

    Deliberately small and deterministic: words that end in ``ss``/``us``/``is``
    (``address``, ``status``, ``analysis``) are left alone, ``people`` becomes
    ``person``, and ``-ies``/``-es``/``-s`` plurals are reduced.
    """
    token = token.strip()
    lowered = token.casefold()
    if lowered.endswith("people"):
        return token[:-6] + ("Person" if token[-6:-5].isupper() else "person")
    if lowered.endswith(_INVARIANT_ENDINGS):
        return token
    if lowered.endswith("ies") and len(lowered) > 3:
        return token[:-3] + "y"
    if lowered.endswith(_ES_ENDINGS):
        return token[:-2]
    if lowered.endswith("s") and len(lowered) > 3:
        return token[:-1]
    return token


def as_list(value: Any) -> list[Any]:
    """``value`` as a list: collections are listed, ``None``/``""`` is empty, a scalar is wrapped."""
    if isinstance(value, list | tuple | set | frozenset):
        return list(value)
    if value is None or value == "":
        return []
    return [value]
