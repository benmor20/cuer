"""Combining several effects into one."""

import math
from typing import Callable, Mapping, Sequence

from src.dmx.effects.effects import Effect
from src.dmx.levels import Level

Combiner = Callable[[int, list[Level | None]], Level]
"""Decides one channel's level from what each effect says about it.

It is called with the channel number and the level each effect gave that channel,
in the same order as the effects, with None where an effect doesn't control the
channel. Nothing is clamped along the way, so values outside 0-1 are fine.
"""


def _given(values: list[Level | None]) -> list[Level]:
    return [value for value in values if value is not None]


# Ready-made combiners. They all skip effects that don't control the channel.
def ADD(channel: int, values: list[Level | None]) -> Level:
    return sum(_given(values))


def MULTIPLY(channel: int, values: list[Level | None]) -> Level:
    return math.prod(_given(values))


def MAX(channel: int, values: list[Level | None]) -> Level:
    return max(_given(values))


def MIN(channel: int, values: list[Level | None]) -> Level:
    return min(_given(values))


def FIRST(channel: int, values: list[Level | None]) -> Level:
    return _given(values)[0]


class CombinationEffect(Effect):
    """Runs several effects at once and combines what they say about each channel.

    effects: the effects to run together. It controls every channel any of them controls.
    combine: a Combiner, such as MULTIPLY, or your own function.
    finish_with: the effects whose finishing ends this one (the others keep running until
        then). Default: all of them. Endless effects, like Waver, never finish, so when
        you use one, name the others here.
    """

    def __init__(
        self,
        effects: Sequence[Effect],
        combine: Combiner,
        finish_with: Sequence[Effect] | None = None,
    ) -> None:
        if not effects:
            raise ValueError("effects must not be empty")
        self._effects = list(effects)
        self._combine = combine
        if finish_with is None:
            self._finish_with = self._effects
        else:
            if not finish_with:
                raise ValueError("finish_with must not be empty")
            for effect in finish_with:
                if not any(effect is own for own in self._effects):
                    raise ValueError("finish_with can only name effects passed in `effects`")
            self._finish_with = list(finish_with)
        self._channels = frozenset().union(*(effect.channels for effect in self._effects))

    @property
    def channels(self) -> frozenset[int]:
        return self._channels

    def begin(self, current: Mapping[int, Level]) -> None:
        for effect in self._effects:
            effect.begin({channel: current[channel] for channel in effect.channels})

    def levels_at(self, elapsed: float) -> dict[int, Level]:
        outputs = [effect.levels_at(elapsed) for effect in self._effects]
        return {
            channel: self._combine(channel, [output.get(channel) for output in outputs])
            for channel in self._channels
        }

    def is_finished(self, elapsed: float) -> bool:
        return all(effect.is_finished(elapsed) for effect in self._finish_with)
