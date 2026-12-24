"""Search models on Apple's graphics chip, with a check on what they return.

When its memory is full, the chip leaves calculations out, and a model returns wrong numbers without an error (see
:mod:`~knowledge_graphs.runtime.gpu_watch`). So every batch carries two items whose answers are known, because the CPU
worked them out while the model was loading. If those come back wrong, so did the rest, and the CPU does the batch again.

The two change from batch to batch. A result that was never written shows what its memory held before, which can be the
right answer to what an earlier batch had asked.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from typing import Any

import numpy as np

log = logging.getLogger(__name__)

BATCH = 30
#: How far an answer may be from the right one, as a share of it. When nothing is wrong, the chip and the CPU agree to
#: 0.002% on nearly all answers, and a single calculation left out can move them by as little as 0.3%.
TOLERANCE = 0.0002
#: Models in half precision differ by up to 20% between the two anyway, so only a large error can be told.
TOLERANCE_HALF = 0.5
KNOWN_TEXTS = (
    "The river rises in the mountains.", "A baker sells bread in the morning.", "The treaty was signed in 1648.",
    "Her brother plays the violin.", "Rust is a programming language.", "The bridge was closed for repairs.",
    "Penguins cannot fly.", "He paid the bill with a card.",
)
#: Alike to a different degree, so that no two get the same score.
KNOWN_PAIRS = (
    ("The river rises in the mountains.", "The river has its source in the hills."), ("A baker sells bread.", "A shop sells shoes."),
    ("The treaty was signed in 1648.", "The war ended with a treaty."), ("Her brother plays the violin.", "Her sister plays the piano."),
    ("Rust is a programming language.", "Iron rusts in the rain."), ("The bridge was closed.", "The road over the river was closed."),
    ("Penguins cannot fly.", "Most birds can fly."), ("He paid the bill with a card.", "He played a game of cards."),
)


class _Checked:
    """Runs a model on the chip in batches, and on the CPU where the chip went wrong."""

    def __init__(self, model: Any, on_cpu: Callable[[], Any], known: Sequence[Any]) -> None:
        """``model`` is still on the CPU; ``on_cpu`` loads another copy there, if one is ever needed."""

        self._on_cpu = on_cpu
        self._tolerance = TOLERANCE if str(model.dtype) == "torch.float32" else TOLERANCE_HALF
        self._known = list(zip(known, self._answers(model, known), strict=True))
        self._model = model.to("mps")
        self._batches = 0

    def _answers(self, model: Any, items: Sequence[Any]) -> Any:
        raise NotImplementedError

    def _same(self, answer: Any, right: Any) -> bool:
        """Never so for an answer that holds no numbers."""

        return bool(np.linalg.norm(answer - right) <= self._tolerance * np.linalg.norm(right))

    def _run(self, items: Sequence[Any]) -> Any:
        by_length = sorted(range(len(items)), key=lambda place: -len(str(items[place])))  # texts of one length need no filling up
        answers: list[Any] = [None] * len(items)
        for start in range(0, len(items), BATCH):
            places = by_length[start : start + BATCH]
            for place, answer in zip(places, self._batch([items[place] for place in places]), strict=True):
                answers[place] = answer
        return np.asarray(answers)

    def _batch(self, items: list[Any]) -> Any:
        self._batches += 1
        known = [self._known[(self._batches + step) % len(self._known)] for step in (0, 1)]
        answers = self._answers(self._model, [*items, *(item for item, _ in known)])
        if all(self._same(answer, right) for answer, (_, right) in zip(answers[len(items) :], known, strict=True)):
            return answers[: len(items)]
        log.warning(
            "the graphics chip left out a calculation, most likely because its memory is full; doing %d items again on the CPU, "
            "which is slower. Fix: close other programs that use the chip, or give a model in Ollama a smaller window "
            "(sampling: {context_window: 4096})", len(items))
        return self._answers(self._on_cpu(), items)


class CheckedEncoder(_Checked):
    """A SentenceTransformer whose vectors are checked. ``model`` is moved to the chip."""

    def __init__(self, model: Any, on_cpu: Callable[[], Any]) -> None:
        super().__init__(model, on_cpu, KNOWN_TEXTS)

    def encode(self, texts: Sequence[str]) -> Any:
        """One vector per text."""

        return self._run(texts)

    def _answers(self, model: Any, items: Sequence[Any]) -> Any:
        return np.asarray(model.encode(list(items), batch_size=len(items), show_progress_bar=False))


class CheckedCrossEncoder(_Checked):
    """A CrossEncoder whose scores are checked. ``model`` is moved to the chip."""

    def __init__(self, model: Any, on_cpu: Callable[[], Any]) -> None:
        super().__init__(model, on_cpu, KNOWN_PAIRS)

    def predict(self, pairs: Sequence[tuple[str, str]]) -> Any:
        """One score per pair."""

        return self._run(pairs)

    def _answers(self, model: Any, items: Sequence[Any]) -> Any:
        return np.asarray(model.predict(list(items), batch_size=len(items), show_progress_bar=False))


__all__ = ["CheckedCrossEncoder", "CheckedEncoder"]
