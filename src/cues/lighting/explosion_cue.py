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
from src.dmx.effects.combine import MULTIPLY, CombinationEffect, ADD
from src.dmx.effects.effects import START, Effect, Keyframes
from src.dmx.effects.patterns import Pulse, Waver, RandomFlicker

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
ROOM_BLACKOUT_AT = ROOM_FLASH_HOLD + ROOM_BLACKOUT
RESTORE_ROOM_LIGHTS = True  # False: stay dark afterwards, for the next cue to deal with
ROOM_START_RESTORE_AT = 6.
ROOM_RESTORE_FADE = 2.  # how long they take to return to where they were
ROOM_FULL_RESTORE_AT = ROOM_START_RESTORE_AT + ROOM_RESTORE_FADE


def _orange_spans() -> list[tuple[float, float]]:
    spans = [(0.0, ORANGE_BLAST)]
    for peak, strength in HITS:
        if strength >= ORANGE_MIN_STRENGTH:
            spans.append((peak - LEAD, peak - LEAD + ORANGE_FLASH))
    return spans


def _flash_hold_flicker_to_return(channel: int, flash_end: float, flash_fade: float, start_restore: float, full_restore_at: float, mean_flicker: float, stdev_flicker: float, flicker_off_level: float, restore_start_level: float, restore_end_level: float) -> Effect:
    flash_then_return = Keyframes({channel: [(0., 1.), (flash_end, 1.), (flash_end + flash_fade, 0.), (full_restore_at, 0.), (full_restore_at, START)]})
    flicker_scale = Keyframes({channel: [(0., 0.), (start_restore, 0.), (start_restore, restore_start_level), (full_restore_at, restore_end_level), (full_restore_at, 0.)]})
    flicker = RandomFlicker([channel], on_mean=mean_flicker, on_stdev=stdev_flicker, off_level=flicker_off_level)
    scaled_flicker = CombinationEffect([flicker, flicker_scale], MULTIPLY, finish_with=[flicker_scale])
    return CombinationEffect([flash_then_return, scaled_flicker], ADD)


def _build_effect() -> Effect:
    fire_fade = Keyframes({RED_FIRE: FIRE_FADE})
    # embers = Keyframes({RED_EMBERS: EMBERS_FADE})
    # orange = Flash([ORANGE], _orange_spans())
    orange = _flash_hold_flicker_to_return(ORANGE, 0.6, 0., 1., ROOM_START_RESTORE_AT - 1.5, 0.3, 0.08, 0., 1., 1.)
    embers = _flash_hold_flicker_to_return(RED_EMBERS, 0.6, 0., 1., ROOM_START_RESTORE_AT - 1.5, 0.3, 0.08, 0., 1., 1.)
    room = _flash_hold_flicker_to_return(ROOM, ROOM_FLASH_HOLD, ROOM_BLACKOUT, ROOM_START_RESTORE_AT, ROOM_FULL_RESTORE_AT, 0.1, 0.03, 0.3, 0., START)
    return CombinationEffect(
        [
            fire_fade,
            Pulse([RED_FIRE], HITS, decay=PULSE_DECAY, depth=PULSE_DEPTH, lead=LEAD),
            embers,
            Waver([RED_EMBERS], depth=EMBER_FLICKER),
            orange,
            room,
        ],
        MULTIPLY,  # each channel is its fade times its pulse/waver (or just the one effect on it)
        finish_with=[fire_fade, embers, orange, room],  # the waver never ends by itself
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
