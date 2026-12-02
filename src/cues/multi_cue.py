"""Cue that triggers several other cues, with optional timing between them."""

import sys
import threading
import time
from dataclasses import dataclass, replace
from typing import Iterable, TypeVar

from src.cues.cue import Cue

_MultiCueT = TypeVar("_MultiCueT", bound="MultiCue")

_POLL_INTERVAL = 0.01  # seconds between checks for "has the previous cue ended?"


@dataclass(frozen=True)
class _Step:
    cue: Cue
    delay: float
    from_start: bool


class MultiCue(Cue):
    """Fires a sequence of cues, each timed relative to the one before it.

    Cues passed to `__init__` all start together the moment this cue is fired.
    Use `add_cue` to build a timed sequence.

    Firing a MultiCue that is already running stops it (and its cues) first,
    then starts it again from the top. To layer a second run on top of the
    first instead, put `multi_cue.copy()` in the cue list.
    """

    def __init__(self, name: str, cues: Iterable[Cue] = ()) -> None:
        super().__init__(name)
        self._steps: list[_Step] = []
        self._thread: threading.Thread | None = None
        self._cancel = threading.Event()
        for cue in cues:
            self.add_cue(cue)

    def add_cue(self, cue: Cue, delay: float = 0.0, from_start: bool = True) -> None:
        """Append a cue to the sequence.

        delay: seconds to wait before starting `cue`.
        from_start: if True, `delay` is measured from when the previous cue
            starts (0 = start together). If False, it is measured from when
            the previous cue ends.

        For the first cue, `from_start` has no effect: `delay` is always
        measured from when the MultiCue is fired.
        """
        if delay < 0:
            raise ValueError(f"delay must be >= 0, got {delay}")
        self._steps.append(_Step(cue, delay, from_start))

    @property
    def is_running(self) -> bool:
        sequencing = self._thread is not None and self._thread.is_alive()
        return sequencing or any(step.cue.is_running for step in self._steps)

    def _load(self) -> None:
        for step in self._steps:
            step.cue.load()

    def start(self) -> None:
        self.stop()
        self._cancel = threading.Event()
        self._thread = threading.Thread(target=self._run, args=(self._cancel,), daemon=True)
        self._thread.start()

    def stop(self, fade: float = 0.0) -> None:
        """Cancel any cues still waiting to start, and stop the ones running."""
        self._cancel.set()
        thread = self._thread
        # Wait for the sequence to wind down so it can't start another cue after
        # we've stopped the others. (Skip if a cue inside us is stopping us.)
        if thread is not None and thread is not threading.current_thread():
            thread.join()
        for step in self._steps:
            if step.cue.is_running:
                step.cue.stop(fade=fade)

    def _copy_tree(self: _MultiCueT, copies: "dict[Cue, Cue]") -> _MultiCueT:
        clone = super()._copy_tree(copies)
        clone._steps = [replace(step, cue=step.cue._copy_tree(copies)) for step in self._steps]
        clone._thread = None  # don't share running state with the original
        clone._cancel = threading.Event()
        return clone

    def _retarget(self, copies: "dict[Cue, Cue]") -> None:
        for step in self._steps:
            step.cue._retarget(copies)

    def _run(self, cancel: threading.Event) -> None:
        """Worker thread: start each cue at its scheduled time."""
        anchor = time.monotonic()  # the moment the next delay is measured from
        previous: Cue | None = None
        for step in self._steps:
            if previous is not None and not step.from_start:
                if not self._wait_until_stopped(previous, cancel):
                    return
                anchor = time.monotonic()
            start_time = anchor + step.delay
            if cancel.wait(max(0.0, start_time - time.monotonic())):
                return
            self._start_cue(step.cue)
            anchor = start_time
            previous = step.cue

    @staticmethod
    def _wait_until_stopped(cue: Cue, cancel: threading.Event) -> bool:
        """Block until `cue` has finished. Returns False if cancelled first."""
        while cue.is_running:
            if cancel.wait(_POLL_INTERVAL):
                return False
        return True

    @staticmethod
    def _start_cue(cue: Cue) -> None:
        # One failing cue shouldn't kill the rest of the sequence mid-show.
        try:
            cue.start()
        except Exception as error:
            print(f"Cue '{cue.name}' failed to start: {error}", file=sys.stderr)
