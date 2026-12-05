"""Base class for cues that control lights through DMX."""

from abc import abstractmethod

from src.cues.cue import Cue
from src.dmx.effects.effects import Effect
from src.dmx.engine import DmxEngine, EffectRun


class LightingCue(Cue):
    """A cue that runs a DMX `Effect` (a fade, a chase, ...) on a DmxEngine.

    Subclasses implement `_create_effect`, which builds a fresh Effect each time
    the cue fires. A lighting cue counts as running while its effect is running.

    Stopping a lighting cue freezes its effect: the lights stay wherever they
    are (`fade` is ignored). To change the look, fire another lighting cue.
    """

    def __init__(self, name: str, dmx: DmxEngine) -> None:
        super().__init__(name)
        self._dmx = dmx
        self._run: EffectRun | None = None

    @abstractmethod
    def _create_effect(self) -> Effect:
        """Build the effect to run when this cue fires."""

    @property
    def is_running(self) -> bool:
        return self._run is not None and self._run.is_running

    def _load(self) -> None:
        self._dmx.start()  # harmless if another cue already started it

    def start(self) -> None:
        self._run = self._dmx.run(self._create_effect())

    def stop(self, fade: float = 0.0) -> None:
        if self._run is not None:
            self._run.cancel()
