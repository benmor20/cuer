"""Effects describe how DMX channels change over time. A DmxEngine runs them.

Levels are floats: 0.0 is off and 1.0 is full. An effect may produce values
outside that range (so one effect can scale another, say from 2x down to 1x);
the engine clamps what it stores and sends.
"""

from abc import ABC, abstractmethod
from enum import Enum
from typing import Mapping, Sequence

from src.dmx.levels import Level


class Effect(ABC):
    """Something that drives a set of channels over time.

    Subclass this for new lighting behaviour. An effect instance is used for one
    run only; a cue builds a fresh one each time it fires.
    """

    @property
    @abstractmethod
    def channels(self) -> frozenset[int]:
        """The channels (1-512) this effect controls."""

    def begin(self, current: Mapping[int, Level]) -> None:
        """Called once as the effect starts, with the current level of each of its
        channels, so it can start from where the lights are now. Default: nothing."""

    @abstractmethod
    def levels_at(self, elapsed: float) -> Mapping[int, Level]:
        """The level of each of this effect's channels, `elapsed` seconds after it began.

        Must work for any elapsed time, including after the effect has finished,
        when it should keep returning its final levels.
        """

    @abstractmethod
    def is_finished(self, elapsed: float) -> bool:
        """True once there is nothing more to do. Endless effects never finish."""


class _Start(Enum):
    START = "start"


START = _Start.START
"""Use in place of a keyframe level to mean "the level this channel had when the effect began"."""

Keyframe = tuple[float, Level | _Start]  # (seconds from the start, level or START)


def _interpolate(points: Sequence[tuple[float, Level]], t: float) -> Level:
    """Straight-line level between (time, level) points.

    Holds the first level before the first point and the last level from the last
    point on. Points at the same time make a hard step: at that exact time the
    level is the one after the step.
    """
    if t < points[0][0]:
        return points[0][1]
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t < t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return points[-1][1]


class Keyframes(Effect):
    """Moves each channel through its own list of (time, level) keyframes.

    keyframes: {channel: [(seconds, level), ...]}, with times in ascending order.
    The level may be START, meaning the channel's level when the effect began.
    Levels change in straight lines between keyframes; two keyframes at the same
    time make a hard step. Finished once the last keyframe of every channel has passed.
    """

    def __init__(self, keyframes: Mapping[int, Sequence[Keyframe]]) -> None:
        if not keyframes:
            raise ValueError("keyframes must not be empty")
        for channel, points in keyframes.items():
            if not points:
                raise ValueError(f"Channel {channel} has no keyframes")
            times = [time for time, _ in points]
            if times != sorted(times):
                raise ValueError(f"Keyframe times for channel {channel} must not go backwards")
        self._keyframes = {channel: list(points) for channel, points in keyframes.items()}
        self._end = max(points[-1][0] for points in self._keyframes.values())
        self._resolved: dict[int, list[tuple[float, Level]]] | None = None

    @property
    def channels(self) -> frozenset[int]:
        return frozenset(self._keyframes)

    def begin(self, current: Mapping[int, Level]) -> None:
        self._resolved = {
            channel: [
                (time, current[channel] if isinstance(level, _Start) else level)
                for time, level in points
            ]
            for channel, points in self._keyframes.items()
        }

    def levels_at(self, elapsed: float) -> Mapping[int, Level]:
        if self._resolved is None:
            raise RuntimeError("begin() must be called before levels_at()")
        return {
            channel: _interpolate(points, elapsed)
            for channel, points in self._resolved.items()
        }

    def is_finished(self, elapsed: float) -> bool:
        return elapsed >= self._end


class Fade(Keyframes):
    """Moves channels in a straight line from their current levels to target levels."""

    def __init__(self, targets: Mapping[int, Level], duration: float = 0.0) -> None:
        super().__init__(
            {channel: [(0.0, START), (duration, target)] for channel, target in targets.items()}
        )
