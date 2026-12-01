"""Lighting cue that sets DMX channels to given levels."""

from typing import Mapping

from src.cues.lighting.lighting_cue import LightingCue
from src.dmx.effects import Effect, Fade
from src.dmx.engine import DmxEngine
from src.dmx.output import MAX_LEVEL, UNIVERSE_SIZE


class SetChannelsCue(LightingCue):
    """Sets channels to levels, optionally fading from where they are now.

    channels: {channel number (1-512): level (0-255)}, e.g. {1: 255, 2: 128}.
    fade: seconds to fade over (0 = instantly).
    """

    def __init__(
        self, name: str, dmx: DmxEngine, channels: Mapping[int, int], fade: float = 0.0
    ) -> None:
        super().__init__(name, dmx)
        if not channels:
            raise ValueError("channels must not be empty")
        for channel, level in channels.items():
            if not 1 <= channel <= UNIVERSE_SIZE:
                raise ValueError(f"DMX channel must be 1-{UNIVERSE_SIZE}, got {channel}")
            if not 0 <= level <= MAX_LEVEL:
                raise ValueError(f"Level for channel {channel} must be 0-{MAX_LEVEL}, got {level}")
        if fade < 0:
            raise ValueError(f"fade must be >= 0, got {fade}")
        self.channels = dict(channels)
        self.fade = fade

    def _create_effect(self) -> Effect:
        return Fade(self.channels, self.fade)
