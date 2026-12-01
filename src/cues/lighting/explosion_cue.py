"""Lighting for the cartoony explosion sound effect (ExplosionSFX.mp3).

The timings below were measured from that file. It is loud from its very first
instant, rumbles at full strength in rolling swells for about 3 seconds, then
fades to near-silence by about 11 seconds. Fire this cue at the same moment as
the sound (for example together in a MultiCue) and the lights follow it.

Each light is built from the generic effects in src.dmx: a fade curve (Keyframes)
multiplied by a Pulse or Waver, or a Flash for the on/off orange light.

Everything you might want to adjust is in the tuning section just below.
Times are seconds from the start of the sound. Levels are 0-1 (0 off, 1 full).
"""

from src.cues.lighting.lighting_cue import LightingCue
from src.dmx.combine import MULTIPLY, CombinationEffect
from src.dmx.effects import START, Effect, Keyframe, Keyframes
from src.dmx.patterns import Flash, Pulse, Waver

# --- Channels -------------------------------------------------------------------------------
RED_FIRE = 1  # dimmable red: the fire. Pops with every rumble, then fades with the sound
RED_EMBERS = 2  # dimmable red: the embers. Smoother, and glows on after the fire is out
ORANGE = 3  # on/off only: flashes on the bigger rumbles (only ever off or full, never dimmed)
ROOM = 4  # room lights: flash at the blast, black out, then (optionally) come back

# --- Rumble swells in the sound: (time of the peak, strength 0-1) ---------------------------
HITS = [
    (0.05, 1.00),  # the blast itself
    (0.20, 0.46),
    (0.50, 0.28),
    (1.00, 0.56),
    (1.34, 0.28),
    (2.08, 1.00),  # the biggest swell
    (2.38, 0.34),
    (3.04, 0.54),
    (3.94, 0.30),
    (4.44, 0.43),
    (4.90, 0.57),
    (5.34, 0.57),
    (5.94, 0.68),
    (6.20, 0.76),
    (6.46, 0.82),
    (6.84, 0.38),
]
LEAD = 0.05  # lights pop this long before a swell's peak, because the swell builds into it
PULSE_DECAY = 0.18  # how quickly each pop dies away, in seconds
PULSE_DEPTH = 0.45  # how far the fire dips between pops (0 = steady glow, 1 = fully out)

# --- Overall fade with the sound: (time, level) ---------------------------------------------
FIRE_FADE = [(0.0, 1.0), (3.0, 1.0), (4.1, 0.5), (5.1, 0.32), (6.3, 0.18), (7.0, 0.1), (8.5, 0.0)]
EMBERS_FADE = [
    (0.0, 1.0), (3.0, 0.9), (5.0, 0.6), (7.0, 0.35), (9.0, 0.15), (10.5, 0.05), (11.5, 0.0),
]
EMBER_FLICKER = 0.25  # how much the embers waver (0 = steady)

# --- Orange (on/off) ------------------------------------------------------------------------
ORANGE_BLAST = 0.6  # on solid for the first moments of the blast
ORANGE_FLASH = 0.15  # how long each flash stays on
ORANGE_MIN_STRENGTH = 0.4  # only swells at least this strong get an orange flash

# --- Room lights ----------------------------------------------------------------------------
ROOM_FLASH_HOLD = 0.12  # full brightness for this long at the blast...
ROOM_BLACKOUT = 0.05  # ...then cut to black over this long
RESTORE_ROOM_LIGHTS = True  # False: stay dark afterwards, for the next cue to deal with
ROOM_RESTORE_AT = 10.5  # when the room lights start coming back (the sound is gone by ~11 s)
ROOM_RESTORE_FADE = 3.0  # how long they take to return to where they were


def _orange_spans() -> list[tuple[float, float]]:
    spans = [(0.0, ORANGE_BLAST)]
    for peak, strength in HITS:
        if strength >= ORANGE_MIN_STRENGTH:
            spans.append((peak - LEAD, peak - LEAD + ORANGE_FLASH))
    return spans


def _room_keyframes() -> list[Keyframe]:
    # Flash, then black. Afterwards the room lights return to wherever they were (START).
    keyframes: list[Keyframe] = [
        (0.0, 1.0),
        (ROOM_FLASH_HOLD, 1.0),
        (ROOM_FLASH_HOLD + ROOM_BLACKOUT, 0.0),
    ]
    if RESTORE_ROOM_LIGHTS:
        keyframes += [(ROOM_RESTORE_AT, 0.0), (ROOM_RESTORE_AT + ROOM_RESTORE_FADE, START)]
    return keyframes


def _build_effect() -> Effect:
    fire_fade = Keyframes({RED_FIRE: FIRE_FADE})
    embers_fade = Keyframes({RED_EMBERS: EMBERS_FADE})
    orange = Flash([ORANGE], _orange_spans())
    room = Keyframes({ROOM: _room_keyframes()})
    return CombinationEffect(
        [
            fire_fade,
            Pulse([RED_FIRE], HITS, decay=PULSE_DECAY, depth=PULSE_DEPTH, lead=LEAD),
            embers_fade,
            Waver([RED_EMBERS], depth=EMBER_FLICKER),
            orange,
            room,
        ],
        MULTIPLY,  # each channel is its fade times its pulse/waver (or just the one effect on it)
        finish_with=[fire_fade, embers_fade, orange, room],  # the waver never ends by itself
    )


class ExplosionCue(LightingCue):
    """Lights to match the explosion sound effect. Fire it together with the sound:

        explosion = MultiCue("Explosion", [
            AudioCue("Explosion SFX", "audio/ExplosionSFX.mp3"),
            ExplosionCue("Explosion lights", dmx),
        ])

    What it does: the room lights flash and then black out at the blast while the
    red lights slam to full and the orange light comes on. The reds then pulse with
    the sound's rolling rumbles and fade out with it (one quick, one lingering as
    embers), the orange flashes on the bigger rumbles, and finally the room lights
    fade back up to where they were before. See the tuning section at the top of
    this file to adjust any of it.
    """

    def _create_effect(self) -> Effect:
        return _build_effect()
