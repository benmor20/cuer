"""Cue that plays an audio file."""

import os
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

from src.cues.cue import Cue  # noqa: E402


def _to_ms(seconds: float) -> int:
    return round(seconds * 1000)


class AudioCue(Cue):
    """Plays an audio file (wav, ogg, mp3, ...) when fired.

    volume:  0.0 (silent) to 1.0 (full).
    pan:     -1.0 (entirely left speaker) through 0.0 (center) to 1.0 (entirely right).
    fade_in: seconds to fade up from silence when the cue starts (0 = no fade).
    loops:   number of times this audio plays. Alternatively, can be bool: False=once, True=infinite
    """

    def __init__(
        self,
        name: str,
        path: str | Path,
        volume: float = 1.0,
        pan: float = 0.0,
        fade_in: float = 0.0,
        loops: bool | int = False,
    ) -> None:
        super().__init__(name)
        if not -1.0 <= pan <= 1.0:
            raise ValueError(f"pan must be between -1.0 and 1.0, got {pan}")
        if fade_in < 0:
            raise ValueError(f"fade_in must be >= 0, got {fade_in}")
        self.path = Path(path)
        self.volume = volume
        self.pan = pan
        self.fade_in = fade_in
        self._sound: pygame.mixer.Sound | None = None
        self.loops = loops

    @property
    def is_running(self) -> bool:
        # pygame knows how many channels are currently playing this sound,
        # which stays correct when the audio finishes on its own.
        return self._sound is not None and self._sound.get_num_channels() > 0

    @property
    def _num_loops(self) -> int:
        if isinstance(self.loops, bool):
            return -1 if self.loops else 0
        return self.loops - 1

    def _load(self) -> None:
        if not self.path.is_file():
            raise FileNotFoundError(f"Audio file not found for cue '{self.name}': {self.path}")
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        self._sound = pygame.mixer.Sound(str(self.path))
        self._sound.set_volume(self.volume)

    def start(self) -> None:
        if self._sound is None:
            raise RuntimeError(f"Cue '{self.name}' was started before load()")
        channel = self._sound.play(loops=self._num_loops, fade_ms=_to_ms(self.fade_in))
        if channel is None:
            raise RuntimeError(f"No free audio channel to play cue '{self.name}'")
        left, right = self._pan_to_gains(self.pan)
        channel.set_volume(left, right)

    def stop(self, fade: float = 0.0) -> None:
        if self._sound is None:
            return
        if fade > 0:
            self._sound.fadeout(_to_ms(fade))  # stops by itself when the fade ends
        else:
            self._sound.stop()

    @staticmethod
    def _pan_to_gains(pan: float) -> tuple[float, float]:
        """Convert pan (-1..1) to (left, right) gains. The far side is cut, not the near side."""
        left = 1.0 if pan <= 0 else 1.0 - pan
        right = 1.0 if pan >= 0 else 1.0 + pan
        return left, right
