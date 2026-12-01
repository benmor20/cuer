"""Ready-made effects: pulses, wavers and flashes.

Pulse and Waver are multipliers meant to be combined with another effect (see
CombinationEffect in src.dmx.combine) to make it throb or flicker. Flash
switches channels hard on and off, which suits lights that can't dim.
"""

import math
from typing import Iterable, Mapping, Sequence

from src.dmx.effects import Effect, Keyframes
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
