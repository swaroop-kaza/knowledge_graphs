"""Models on Apple's graphics chip: a calculation that the chip left out is noticed, and done again on the CPU."""

from __future__ import annotations

import logging
import sys
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from knowledge_graphs.runtime import model_contracts
from knowledge_graphs.runtime.checked_models import (
    BATCH,
    CheckedCrossEncoder,
    CheckedEncoder,
)

TEXTS = [f"text number {number} {'long ' * (number % 7)}" for number in range(2 * BATCH + 5)]


def _numbers(item: object, size: int) -> np.ndarray:
    """What the stand-in model makes of an item: always the same, and different for every item."""

    return np.random.default_rng(list(str(item).encode())).normal(size=size)


class _Model:
    """A model that knows which device it is on. On the chip, ``leave_out`` says what a batch returns in place of the right rows."""

    dtype = "torch.float32"

    def __init__(self, device: str = "cpu") -> None:
        self.device, self.leave_out, self.batches = device, None, []
        self.before: np.ndarray | None = None

    def to(self, device: str) -> _Model:
        self.device = device
        return self

    def _answer(self, items: list[Any], size: int, batch_size: int) -> np.ndarray:
        assert batch_size >= len(items), "the known items must go through the chip together with the others"
        self.batches.append((self.device, list(items)))
        rows = np.stack([_numbers(item, size) for item in items])
        if self.device == "mps" and self.leave_out:
            return self.leave_out(rows, self.before)
        self.before = rows
        return rows

    def encode(self, texts: list[str], *, batch_size: int, **_: object) -> np.ndarray:
        return self._answer(texts, 8, batch_size)

    def predict(self, pairs: list[tuple[str, str]], *, batch_size: int, **_: object) -> np.ndarray:
        return self._answer(pairs, 1, batch_size)[:, 0]


LEFT_OUT = {
    "zeros": lambda rows, _: np.zeros_like(rows),
    "not a number": lambda rows, _: np.full_like(rows, np.nan),
    "one answer for all": lambda rows, _: np.repeat(rows[:1], len(rows), axis=0),
    "a little off": lambda rows, _: rows * 1.003,
    "the rows of the batch before": lambda rows, before: np.resize(before, rows.shape),
}


def _encoder() -> tuple[CheckedEncoder, _Model, _Model]:
    chip, cpu = _Model(), _Model()
    return CheckedEncoder(chip, lambda: cpu), chip, cpu


def _right(texts: list[str]) -> np.ndarray:
    return np.stack([_numbers(text, 8) for text in texts])


def test_every_batch_carries_two_known_texts_and_they_change():
    encoder, chip, cpu = _encoder()
    assert chip.device == "mps" and [device for device, _ in chip.batches] == ["cpu"]  # the known answers come from the CPU
    known = chip.batches.pop()[1]
    np.testing.assert_allclose(encoder.encode(TEXTS), _right(TEXTS))
    assert [len(items) for _, items in chip.batches] == [BATCH + 2, BATCH + 2, 5 + 2]
    added = [tuple(items[-2:]) for _, items in chip.batches]
    assert len(set(added)) == 3 and {text for pair in added for text in pair} <= set(known)
    assert cpu.batches == []
    assert len(encoder.encode([])) == 0


@pytest.mark.parametrize("left_out", LEFT_OUT.values(), ids=LEFT_OUT)
def test_a_batch_the_chip_got_wrong_is_encoded_on_the_cpu(left_out: Any, caplog: pytest.LogCaptureFixture):
    encoder, chip, cpu = _encoder()
    encoder.encode(TEXTS[:3])
    chip.leave_out = left_out
    with caplog.at_level(logging.WARNING, logger="knowledge_graphs"):
        np.testing.assert_allclose(encoder.encode(TEXTS[3:6]), _right(TEXTS[3:6]))
    assert [sorted(items) for _, items in cpu.batches] == [sorted(TEXTS[3:6])]
    assert "left out a calculation" in caplog.text and "context_window" in caplog.text

    chip.leave_out = None  # the chip has room again, and is used again
    np.testing.assert_allclose(encoder.encode(TEXTS[6:9]), _right(TEXTS[6:9]))
    assert len(cpu.batches) == 1


def test_the_same_question_asked_again_does_not_hide_a_calculation_that_was_left_out():
    """The memory then holds the right answer to what the batch before had asked, known texts included."""

    encoder, chip, cpu = _encoder()
    encoder.encode(["Who wrote it?"])
    chip.leave_out = LEFT_OUT["the rows of the batch before"]
    np.testing.assert_allclose(encoder.encode(["Who sang it?"]), _right(["Who sang it?"]))
    assert len(cpu.batches) == 1


@pytest.mark.parametrize("left_out", LEFT_OUT.values(), ids=LEFT_OUT)
def test_a_cross_encoder_is_checked_the_same_way(left_out: Any):
    chip, cpu = _Model(), _Model()
    scorer = CheckedCrossEncoder(chip, lambda: cpu)
    pairs = [(text, "other") for text in TEXTS[:4]]
    right = [_numbers(pair, 1)[0] for pair in pairs]
    np.testing.assert_allclose(scorer.predict(pairs), right)
    assert cpu.batches == []
    chip.leave_out = left_out
    np.testing.assert_allclose(scorer.predict(pairs), right)
    assert len(cpu.batches) == 1


def test_a_model_in_half_precision_is_checked_for_large_errors_only():
    """The chip and the CPU round it differently, so a small difference says nothing."""

    chip, cpu = _Model(), _Model()
    chip.dtype = "torch.bfloat16"
    encoder = CheckedEncoder(chip, lambda: cpu)
    chip.leave_out = lambda rows, _: rows * 1.05
    encoder.encode(TEXTS[:3])
    assert cpu.batches == []
    chip.leave_out = LEFT_OUT["zeros"]
    np.testing.assert_allclose(encoder.encode(TEXTS[:3]), _right(TEXTS[:3]))
    assert len(cpu.batches) == 1


def test_a_cross_encoder_may_give_a_pair_several_scores():
    class Several(_Model):
        def predict(self, pairs: list[tuple[str, str]], *, batch_size: int, **_: object) -> np.ndarray:
            return self._answer(pairs, 3, batch_size)

    chip, cpu = Several(), Several()
    scorer = CheckedCrossEncoder(chip, lambda: cpu)
    right = np.stack([_numbers(("a", "b"), 3)])
    np.testing.assert_allclose(scorer.predict([("a", "b")]), right)
    chip.leave_out = LEFT_OUT["zeros"]
    np.testing.assert_allclose(scorer.predict([("a", "b")]), right)
    assert len(cpu.batches) == 1


@pytest.mark.parametrize(("load", "library_name", "checked"), [
    (model_contracts.load_sentence_transformer, "SentenceTransformer", CheckedEncoder),
    (model_contracts.load_cross_encoder, "CrossEncoder", CheckedCrossEncoder),
])
def test_only_models_on_apples_chip_are_checked(load: Any, library_name: str, checked: type, monkeypatch: pytest.MonkeyPatch):
    loaded: list[str] = []

    def model(path: str, *, device: str, local_files_only: bool) -> _Model:
        assert local_files_only
        loaded.append(device)
        return _Model(device)

    monkeypatch.setitem(sys.modules, "sentence_transformers", SimpleNamespace(**{library_name: model}))
    monkeypatch.setattr(model_contracts, "local_model_path", lambda name: name)
    load.cache_clear()
    try:
        assert isinstance(load("m", "cpu"), _Model) and isinstance(load("m", "cuda"), _Model)
        assert isinstance(load("n", "mps"), checked)
        assert loaded == ["cpu", "cuda", "cpu"]  # onto the CPU first, for the known answers; a second copy only if it is needed
    finally:
        load.cache_clear()
