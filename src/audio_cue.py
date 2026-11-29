"""Cue that plays an audio file."""

import os
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

from cue import Cue  # noqa: E402


class AudioCue(Cue):
    """Plays an audio file (wav, ogg, mp3, ...) when fired.

    volume: 0.0 (silent) to 1.0 (full).
    pan:   -1.0 (entirely left speaker) through 0.0 (center) to 1.0 (entirely right).
    """

    def __init__(
        self, name: str, path: str | Path, volume: float = 1.0, pan: float = 0.0
    ) -> None:
        super().__init__(name)
        if not -1.0 <= pan <= 1.0:
            raise ValueError(f"pan must be between -1.0 and 1.0, got {pan}")
        self.path = Path(path)
        self.volume = volume
        self.pan = pan
        self._sound: pygame.mixer.Sound | None = None
        self._channel: pygame.mixer.Channel | None = None

    def load(self) -> None:
        if not self.path.is_file():
            raise FileNotFoundError(f"Audio file not found for cue '{self.name}': {self.path}")
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        self._sound = pygame.mixer.Sound(str(self.path))
        self._sound.set_volume(self.volume)

    def start(self) -> None:
        if self._sound is None:
            raise RuntimeError(f"Cue '{self.name}' was started before load()")
        self._channel = self._sound.play()
        if self._channel is None:
            raise RuntimeError(f"No free audio channel to play cue '{self.name}'")
        left, right = self._pan_to_gains(self.pan)
        self._channel.set_volume(left, right)

    @staticmethod
    def _pan_to_gains(pan: float) -> tuple[float, float]:
        """Convert pan (-1..1) to (left, right) gains. The far side is cut, not the near side."""
        left = 1.0 if pan <= 0 else 1.0 - pan
        right = 1.0 if pan >= 0 else 1.0 + pan
        return left, right

    def stop(self) -> None:
        if self._channel is not None:
            self._channel.stop()
            self._channel = None
