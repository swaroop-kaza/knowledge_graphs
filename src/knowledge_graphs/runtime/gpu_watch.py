"""Notices when Apple's graphics chip gives up on a calculation, which raises no error in Python.

When its memory is full, the system prints a line and leaves the calculation out. The model then returns numbers that
mean nothing, and the program carries on with them. The printed line is the only sign of it, so it is read here.
"""

from __future__ import annotations

import ctypes
import os
import sys
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager

APPLE = sys.platform == "darwin"
SIGN = b"command buffer exited with error status"


class GpuCalculationLost(RuntimeError):
    """The graphics chip left out a calculation, so what the models returned since cannot be trusted."""

    def __init__(self) -> None:
        super().__init__(
            "the graphics chip left out a calculation, most likely because its memory was full, so the numbers may be wrong and "
            "nothing was recorded. Fix: close other programs that use it, or give the language model a smaller context window "
            "(sampling: {context_window: 4096}), then run again")


@contextmanager
def gpu_watch() -> Iterator[Callable[[], None]]:
    """Read along with what is printed, and raise ``GpuCalculationLost`` at the end if the line was among it.

    Yields a check that raises as soon as the line has been read, to stop long work early.
    """

    if not APPLE:
        yield lambda: None
        return
    lost = threading.Event()

    def check() -> None:
        if lost.is_set():
            raise GpuCalculationLost

    _flush()
    echoes = [_Echo(descriptor, lost) for descriptor in (1, 2)]
    try:
        yield check
    finally:
        _flush()
        for echo in echoes:
            echo.close()
    check()


class _Echo:
    """Passes on everything written to a file descriptor, and says when the sign was in it."""

    def __init__(self, descriptor: int, lost: threading.Event) -> None:
        self._descriptor, self._lost = descriptor, lost
        self._original = os.dup(descriptor)
        self._read, write = os.pipe()
        os.dup2(write, descriptor)
        os.close(write)
        self._thread = threading.Thread(target=self._pass_on, daemon=True)
        self._thread.start()

    def _pass_on(self) -> None:
        recent = b""
        while piece := os.read(self._read, 65536):
            os.write(self._original, piece)
            recent = recent[-len(SIGN):] + piece  # the sign may arrive in two pieces
            if SIGN in recent:
                self._lost.set()

    def close(self) -> None:
        os.dup2(self._original, self._descriptor)  # closes the pipe's writing end, which ends the thread
        self._thread.join(timeout=5)  # unless a program started meanwhile still holds it
        if not self._thread.is_alive():
            os.close(self._read)
            os.close(self._original)


def _flush() -> None:
    """What Python and the C library have not written yet."""

    sys.stdout.flush()
    sys.stderr.flush()
    ctypes.CDLL(None).fflush(None)


__all__ = ["GpuCalculationLost", "gpu_watch"]
