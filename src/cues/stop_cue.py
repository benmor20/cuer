"""Cue that stops other cues."""

from typing import Iterable

from cues.cue import Cue


class StopCue(Cue):
    """Stops a given set of cues when fired."""

    def __init__(self, name: str, targets: Iterable[Cue]) -> None:
        super().__init__(name)
        self.targets = list(targets)

    @property
    def is_running(self) -> bool:
        return False  # completes instantly

    def start(self) -> None:
        for cue in self.targets:
            if cue.is_running:
                cue.stop()
