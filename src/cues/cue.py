"""Base class for all cue types."""

from abc import ABC, abstractmethod


class Cue(ABC):
    """Something that can be fired by the operator.

    Subclasses must implement `start`. `load` and `stop` are optional hooks.
    """

    def __init__(self, name: str) -> None:
        self.name = name

    def load(self) -> None:
        """Prepare any resources (files, connections) before the show starts.

        Called once for every cue before the first GO, so that firing a cue
        during the show is as fast as possible. Default: nothing to prepare.
        """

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

    def __str__(self) -> str:
        return f"{type(self).__name__}: {self.name}"
