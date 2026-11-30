"""Effects describe how DMX channels change over time. A DmxEngine runs them."""

from abc import ABC, abstractmethod
from typing import Mapping


class Effect(ABC):
    """Something that drives a set of channels over time.

    Subclass this for new lighting behaviour (chases, pulses, ...). An effect
    instance is used for one run only; a cue builds a fresh one each time it fires.
    """

    @property
    @abstractmethod
    def channels(self) -> frozenset[int]:
        """The channels (1-512) this effect controls."""

    def begin(self, current: Mapping[int, float]) -> None:
        """Called once as the effect starts, with the current level of each of its
        channels, so it can start from where the lights are now. Default: nothing."""

    @abstractmethod
    def levels_at(self, elapsed: float) -> Mapping[int, float]:
        """The level (0-255) of each channel, `elapsed` seconds after the effect began."""

    @abstractmethod
    def is_finished(self, elapsed: float) -> bool:
        """True once there is nothing more to do. Endless effects never finish."""


class Fade(Effect):
    """Moves channels in a straight line from their current levels to target levels."""

    def __init__(self, targets: Mapping[int, int], duration: float = 0.0) -> None:
        self._targets = dict(targets)
        self._duration = duration
        self._starts: dict[int, float] = {}

    @property
    def channels(self) -> frozenset[int]:
        return frozenset(self._targets)

    def begin(self, current: Mapping[int, float]) -> None:
        self._starts = dict(current)

    def levels_at(self, elapsed: float) -> Mapping[int, float]:
        if elapsed >= self._duration:
            return dict(self._targets)  # land exactly on the targets
        progress = elapsed / self._duration
        return {
            channel: self._starts[channel] + (target - self._starts[channel]) * progress
            for channel, target in self._targets.items()
        }

    def is_finished(self, elapsed: float) -> bool:
        return elapsed >= self._duration
