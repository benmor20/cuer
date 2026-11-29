"""Cue that stops other cues."""

from typing import Iterable

from src.cues.cue import Cue


class StopCue(Cue):
    """Stops a given set of cues when fired.

    fade_out: seconds to fade the target cues out over (0 = stop immediately).
    """

    def __init__(self, name: str, targets: Iterable[Cue], fade_out: float = 0.0) -> None:
        super().__init__(name)
        if fade_out < 0:
            raise ValueError(f"fade_out must be >= 0, got {fade_out}")
        self.targets = list(targets)
        self.fade_out = fade_out

    @property
    def is_running(self) -> bool:
        return False  # completes instantly; any fade continues inside the target cues

    def start(self) -> None:
        for cue in self.targets:
            if cue.is_running:
                cue.stop(fade=self.fade_out)

    def _retarget(self, copies: "dict[Cue, Cue]") -> None:
        self.targets = [copies.get(cue, cue) for cue in self.targets]
