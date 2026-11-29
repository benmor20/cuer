"""Base class for all cue types."""

from abc import ABC, abstractmethod
from copy import copy as shallow_copy
from typing import TypeVar

_CueT = TypeVar("_CueT", bound="Cue")


class Cue(ABC):
    """Something that can be fired by the operator.

    Subclasses must implement `is_running` and `start`. Optional hooks:
    `_load` and `stop`.
    """

    def __init__(self, name: str) -> None:
        self.name = name
        self._is_loaded = False

    @property
    def is_loaded(self) -> bool:
        return self._is_loaded

    def load(self) -> None:
        """Prepare resources (files, connections) before the show starts.

        Safe to call any number of times: only the first successful call does
        any work. Subclasses put their setup in `_load`, not here.
        """
        if not self._is_loaded:
            self._load()
            self._is_loaded = True

    def _load(self) -> None:
        """Set up whatever this cue needs. Called at most once. Default: nothing."""

    @property
    @abstractmethod
    def is_running(self) -> bool:
        """True while the cue is still doing its thing.

        Cues that finish on their own (e.g. audio reaching its end) must
        report False once they have finished, so derive this from the real
        state of the underlying resource rather than a flag set in start().
        Cues that complete instantly should simply return False.
        """

    @abstractmethod
    def start(self) -> None:
        """Fire the cue.

        Cues inside a MultiCue are started from a background thread, so
        implementations should not assume they run on the main thread.
        """

    def stop(self, fade: float = 0.0) -> None:
        """Stop the cue if it is still running. Default: nothing to stop.

        fade: seconds to fade out over before stopping. Cue types that cannot
        fade should ignore it and stop immediately.
        """

    def copy(self: _CueT, name: str | None = None) -> _CueT:
        """Return an independent copy of this cue.

        Make copies while defining the show, before anything is loaded: copying
        a loaded cue raises RuntimeError, since the copy would share its resources.

        Cues owned by this one (inside a MultiCue) are copied too. A StopCue
        inside the copy that targets one of those cues is re-pointed at the
        copy of it; targets outside the copied cue are shared, not copied.

        name: optional name for the copy (handy, since the console lists cues by name).
        """
        copies: dict[Cue, Cue] = {}
        clone = self._copy_tree(copies)
        clone._retarget(copies)
        if name is not None:
            clone.name = name
        return clone

    def _copy_tree(self: _CueT, copies: "dict[Cue, Cue]") -> _CueT:
        """Copy this cue (and any cues it owns), recording original -> copy in `copies`."""
        if self._is_loaded:
            raise RuntimeError(
                f"Cannot copy cue '{self.name}' after it has been loaded; "
                "make copies while defining the show."
            )
        clone = shallow_copy(self)
        copies[self] = clone
        return clone

    def _retarget(self, copies: "dict[Cue, Cue]") -> None:
        """Re-point references to other cues at their copies. Default: no references."""

    def __str__(self) -> str:
        return f"{type(self).__name__}: {self.name}"
