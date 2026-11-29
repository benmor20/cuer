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

    @abstractmethod
    def start(self) -> None:
        """Fire the cue."""

    def stop(self) -> None:
        """Stop the cue if it is still running. Default: nothing to stop."""

    def __str__(self) -> str:
        return f"{type(self).__name__}: {self.name}"
