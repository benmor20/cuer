"""DMX light levels.

Inside the program a level is a float: 0.0 is off and 1.0 is full. Only the
bytes sent to the lights (0-255) and the whole numbers typed into simple cues
use the 0-255 scale. Convert at those edges with `from_byte` and `to_byte`.
"""

Level = float  # 0.0 (off) to 1.0 (full). Effects may stray outside; the engine clamps.

MAX_BYTE = 255


def clamp(level: Level) -> Level:
    """Limit a level to the range 0.0 to 1.0."""
    return max(0.0, min(1.0, level))


def to_byte(level: Level) -> int:
    """Convert a level to a DMX byte (0-255), clamping anything out of range."""
    return round(clamp(level) * MAX_BYTE)


def from_byte(value: int) -> Level:
    """Convert a 0-255 DMX value to a level."""
    return value / MAX_BYTE
