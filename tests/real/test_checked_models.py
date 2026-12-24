"""The check on search models, with real models on Apple's graphics chip and steps of them left out."""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest

from knowledge_graphs.runtime.checked_models import CheckedCrossEncoder, CheckedEncoder
from knowledge_graphs.runtime.model_contracts import (
    default_device,
    load_cross_encoder,
    load_sentence_transformer,
)

pytestmark = [pytest.mark.real, pytest.mark.skipif(default_device() != "mps", reason="needs Apple's graphics chip")]

QUESTIONS = [f"Who is the {relation} of the director of film number {number}?" for number in range(4) for relation in ("mother", "spouse")]


@pytest.mark.parametrize(("load", "name", "checked", "method", "items"), [
    (load_sentence_transformer, "sentence-transformers/all-MiniLM-L6-v2", CheckedEncoder, "encode", QUESTIONS),
    (load_cross_encoder, "cross-encoder/stsb-roberta-base", CheckedCrossEncoder, "predict",
     [(question, "A film and its director.") for question in QUESTIONS]),
])
def test_whichever_step_the_chip_leaves_out_the_caller_gets_the_right_numbers(load: Any, name: str, checked: type, method: str, items: list[Any]):
    """The output of a step that was left out is memory nobody wrote to, with whatever it held before."""

    import torch

    model, on_cpu = load(name), load(name, "cpu")
    assert isinstance(model, checked)
    right = np.asarray(getattr(on_cpu, method)(items))
    left_out: list[Any] = [None]

    def leave_out(step: Any, _: Any, output: Any) -> Any:
        if left_out[0] is not step:
            return None
        if torch.is_tensor(output):
            return torch.empty_like(output)
        if not isinstance(output, dict):  # what the tokenizer returned, which the chip did not work out
            return None
        return {key: torch.empty_like(value) if torch.is_tensor(value) and value.is_floating_point() else value
                for key, value in output.items()}

    inner = model._model
    steps = [step for _, step in inner.named_modules() if not list(step.children())]
    hooks = [step.register_forward_hook(leave_out) for step in steps]
    unchecked_wrong = 0
    try:
        for step in [None, *steps]:
            left_out[0] = step
            got = np.asarray(getattr(inner, method)(items, show_progress_bar=False))
            unchecked_wrong += not np.allclose(got, right, atol=1e-3)
            np.testing.assert_allclose(getattr(model, method)(items), right, atol=1e-3, err_msg=str(step))
    finally:
        for hook in hooks:
            hook.remove()
    assert unchecked_wrong > len(steps) / 2  # most steps matter, so the check had something to find
