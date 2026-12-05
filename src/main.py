"""Define your show here"""
from serial.serialutil import SerialException

from src.cues.audio_cue import AudioCue
from controller import Controller
from cue_list import CueList
from src.cues.cue import Cue
from src.cues.lighting.explosion_cue import ExplosionCue
from src.cues.lighting.set_channels_cue import SetChannelsCue
from src.cues.multi_cue import MultiCue
from src.cues.stop_cue import StopCue
from src.dmx.engine import DmxEngine
from src.dmx.enttec_pro import EnttecProOutput, DmxConnectionError
from src.dmx.output import NullOutput


DEFAULT_VOLUME = 0.06
DEFAULT_FADE = 2.


def construct_single_active_cues(*cues: Cue, stop_name: str = "Stop all except") -> list[Cue]:
    res = []
    for idx, cue in enumerate(cues):
        stop = StopCue(f"{stop_name} {cue.name}", cues[:idx] + cues[idx + 1:], fade_out=DEFAULT_FADE)
        res.append(MultiCue(cue.name, [stop, cue]))
    return res


def main():
    try:
        dmx = DmxEngine(EnttecProOutput("COM7"))
        dmx.start()
    except DmxConnectionError:
        print("Could not find DMX on given port. Switching to NullOutput...")
        dmx = DmxEngine(NullOutput())
        dmx.start()

    bgm_sfx = AudioCue("Ambient BGM", "audio/top_tier/AmbientBGM.mp3", volume=DEFAULT_VOLUME * 1.2, fade_in=DEFAULT_FADE, loops=True)
    saul_sfx = AudioCue("Saul Entrance SFX", "audio/top_tier/SaulEntrance.mp3", volume=DEFAULT_VOLUME, fade_in=DEFAULT_FADE)
    climax_sfx = AudioCue("Climax SFX", "audio/top_tier/Climax.wav", fade_in=DEFAULT_FADE, volume=DEFAULT_VOLUME)
    guest_exit_sfx = AudioCue("Guest Exit", "audio/top_tier/TriumphantExit.mp3", volume=DEFAULT_VOLUME)
    explosion_sfx = AudioCue("Explosion", "audio/top_tier/ExplosionSFX.mp3", volume=1., pan=-1.)
    www_sfx = AudioCue("Wild Wild West", "audio/top_tier/WildWildWest.mp3", volume=DEFAULT_VOLUME * 1.1, fade_in=DEFAULT_FADE)
    beep_sfx = AudioCue("Beep", "audio/top_tier/Beep.mp3", volume=DEFAULT_VOLUME * 1.35, loops=10)

    saul_then_bgm = MultiCue("Saul then BGM", [saul_sfx])
    saul_then_bgm.add_cue(bgm_sfx, from_start=False)
    climax_then_bgm = MultiCue("Climax then BGM", [climax_sfx])
    climax_then_bgm.add_cue(bgm_sfx, from_start=False)

    sfx_cues = construct_single_active_cues(bgm_sfx, saul_then_bgm, climax_then_bgm, explosion_sfx, guest_exit_sfx, www_sfx)

    bgm_trigger = sfx_cues[0]
    saul_trigger = sfx_cues[1]
    climax_trigger = sfx_cues[2]

    room_up = SetChannelsCue("Room lights up", dmx, {1: 0, 2: 0, 3: 0, 4: 127}, 2.)

    full_explosion = MultiCue("Explosion", [
        sfx_cues[-3],
        ExplosionCue("Explosion Lights", dmx),
    ])
    full_explosion.add_cue(sfx_cues[-2], 10.0)
    full_explosion.add_cue(sfx_cues[-1], from_start=False)

    cues = [room_up, bgm_trigger, saul_trigger, climax_trigger, full_explosion]
    key_cues = {"b": beep_sfx}  # {"e": full_explosion} # {"q": light1on, "w": light2on, "a": light1off, "s": light2off, "e": full_explosion}
    Controller(CueList(cues), key_cues).run()

if __name__ == "__main__":
    main()
