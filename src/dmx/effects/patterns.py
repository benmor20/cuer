"""Ready-made effects: pulses, wavers and flashes.

Pulse and Waver are multipliers meant to be combined with another effect (see
CombinationEffect in src.dmx.combine) to make it throb or flicker. Flash
switches channels hard on and off, which suits lights that can't dim.
"""

import math
import random
from typing import Iterable, Mapping, Sequence

from src.dmx.effects.effects import Effect, Keyframes
from src.dmx.levels import Level

_DECAYS_TO_SILENCE = 5  # a pop has all but vanished this many decay times after it starts


class Pulse(Effect):
    """A multiplier that pops up to 1 on each hit, then dies away to a lower resting level.

    channels: the channels it applies to.
    hits: (time, strength) for each pop. Strength 1 pops all the way up to 1; weaker hits pop less.
    decay: seconds for a pop to die away (the time constant of an exponential decay).
    depth: how far below 1 it rests between pops (0 = never dips, 1 = rests at 0).
    lead: each pop starts this many seconds before its hit's time.
    """

    def __init__(
        self,
        channels: Iterable[int],
        hits: Sequence[tuple[float, float]],
        decay: float = 0.2,
        depth: float = 0.5,
        lead: float = 0.0,
    ) -> None:
        if not hits:
            raise ValueError("hits must not be empty")
        if decay <= 0:
            raise ValueError(f"decay must be > 0, got {decay}")
        self._channels = frozenset(channels)
        self._hits = list(hits)
        self._decay = decay
        self._depth = depth
        self._lead = lead

    @property
    def channels(self) -> frozenset[int]:
        return self._channels

    def levels_at(self, elapsed: float) -> Mapping[int, Level]:
        pop = max(
            (
                strength * math.exp(-(elapsed - (time - self._lead)) / self._decay)
                for time, strength in self._hits
                if elapsed >= time - self._lead
            ),
            default=0.0,
        )
        return dict.fromkeys(self._channels, 1 - self._depth * (1 - pop))

    def is_finished(self, elapsed: float) -> bool:
        last_pop = max(time for time, _ in self._hits) - self._lead
        return elapsed >= last_pop + _DECAYS_TO_SILENCE * self._decay


class Waver(Effect):
    """A multiplier that wavers unevenly just below 1, like a flickering flame.

    It starts at exactly 1, so whatever it scales hits full strength before the wavering begins.
    It never finishes by itself: inside a CombinationEffect, name the effects that
    end the combination with `finish_with`.

    channels: the channels it applies to.
    depth: how far it dips below 1 at its lowest (0 = no wavering at all).
    speeds: the rates in Hz of the two waves it is made from. Pick two that don't
        divide evenly into each other, so the pattern doesn't visibly repeat.
    """

    def __init__(
        self,
        channels: Iterable[int],
        depth: float = 0.25,
        speeds: tuple[float, float] = (2.3, 4.1),
    ) -> None:
        self._channels = frozenset(channels)
        self._depth = depth
        self._speeds = speeds

    @property
    def channels(self) -> frozenset[int]:
        return self._channels

    def levels_at(self, elapsed: float) -> Mapping[int, Level]:
        slow, fast = self._speeds
        wave = 0.25 * (
            2 - math.cos(2 * math.pi * slow * elapsed) - math.cos(2 * math.pi * fast * elapsed)
        )  # between 0 and 1, and exactly 0 at the start
        return dict.fromkeys(self._channels, 1 - self._depth * wave)

    def is_finished(self, elapsed: float) -> bool:
        return False


class Flash(Keyframes):
    """Switches channels fully on during the given (start, end) spans and fully off otherwise.

    The edges are hard: no fading. A span is on from its start up to, but not
    including, its end. Overlapping or touching spans are merged, and a span
    that starts before 0 is clipped to start at 0. Finished at the end of the last span.
    """

    def __init__(self, channels: Iterable[int], spans: Sequence[tuple[float, float]]) -> None:
        if not spans:
            raise ValueError("spans must not be empty")
        merged: list[tuple[float, float]] = []
        for start, end in sorted(spans):
            start = max(0.0, start)
            if end <= start:
                raise ValueError(f"A flash must end after it starts, got ({start}, {end})")
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], end))
            else:
                merged.append((start, end))
        points = [(0.0, 0.0)]
        for start, end in merged:
            points += [(start, 0.0), (start, 1.0), (end, 1.0), (end, 0.0)]
        super().__init__({channel: points for channel in channels})

class Flicker(Effect):
    """Indefinitely flicker the lights between two values

    channels: the channels it applies to
    time_on: how long the lights stay on
    time_off: how long the lights stay off
    on_level: the level the lights should be when on
    off_level: the level the lights should be when off
    start_on: whether the lights should be on when this effect first starts
    """
    def __init__(self, channels: Iterable[int], time_on: float, time_off: float, on_level: Level = 1., off_level: Level = 0., start_on: bool = True):
        self._channels = frozenset(channels)
        self._start_on = start_on
        self._cycle_time = time_on + time_off
        self._switch_time = time_on if start_on else time_off
        self._on_level = on_level
        self._off_level = off_level

    @property
    def channels(self) -> frozenset[int]:
        return self._channels

    def levels_at(self, elapsed: float) -> Mapping[int, Level]:
        time_through_cycle = elapsed % self._cycle_time
        is_on = (time_through_cycle < self._switch_time) == self._start_on
        level = self._on_level if is_on else self._off_level
        return {channel: level for channel in self.channels}

    def is_finished(self, elapsed: float) -> bool:
        return False


class RandomFlicker(Effect):
    """Indefinitely flicker the lights between two values

    channels: the channels it applies to
    on_mean: average amount of time lights stay on
    on_stdev: standard deviation in length of time lights stay on
    off_mean: average amount of time lights stay on
    off_stdev: standard deviation in length of time lights stay on
    on_level: the level the lights should be when on
    off_level: the level the lights should be when off
    start_on: whether the lights should be on when this effect first starts
    """
    def __init__(self, channels: Iterable[int], on_mean: float, on_stdev: float, off_mean: float | None = None, off_stdev: float | None = None, on_level: Level = 1., off_level: Level = 0., start_on: bool = True):
        self._channels = frozenset(channels)
        self._on_mean = on_mean
        self._on_stdev = on_stdev
        self._off_mean = off_mean or on_mean
        self._off_stdev = off_stdev or on_stdev
        self._on_level = on_level
        self._off_level = off_level
        self._is_on = start_on
        self._switch_time = self._generate_interval(self._is_on)

    @property
    def channels(self) -> frozenset[int]:
        return self._channels

    def levels_at(self, elapsed: float) -> Mapping[int, Level]:
        if elapsed > self._switch_time:
            self._is_on = not self._is_on
            self._switch_time = elapsed + self._generate_interval(self._is_on)
        level = self._on_level if self._is_on else self._off_level
        return {channel: level for channel in self.channels}

    def is_finished(self, elapsed: float) -> bool:
        return False

    def _generate_interval(self, for_on: bool) -> float:
        mu = self._on_mean if for_on else self._off_mean
        sigma = self._on_stdev if for_on else self._off_stdev
        return max(0., random.gauss(mu, sigma))
