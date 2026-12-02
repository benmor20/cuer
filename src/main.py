"""Define your show here"""

from src.cues.audio_cue import AudioCue
from controller import Controller
from cue_list import CueList
from src.cues.cue import Cue
from src.cues.lighting.explosion_cue import ExplosionCue
from src.cues.lighting.set_channels_cue import SetChannelsCue
from src.cues.multi_cue import MultiCue
from src.cues.stop_cue import StopCue
from src.dmx.engine import DmxEngine
from src.dmx.enttec_pro import EnttecProOutput
from src.dmx.output import NullOutput


DEFAULT_VOLUME = 0.07


def construct_single_active_cues(*cues: Cue, stop_name: str = "Stop all") -> list[Cue]:
    res = []
    for idx, cue in enumerate(cues):
        stop = StopCue(stop_name, cues[:idx] + cues[idx + 1:])
        res.append(MultiCue(cue.name, [stop, cue]))
    return res


def main():
    dmx = DmxEngine(EnttecProOutput("COM7"))
    # dmx = DmxEngine(NullOutput())

    bgm_sfx = AudioCue("Ambient BGM", "audio/top_tier/AmbientBGM.mp3", volume=DEFAULT_VOLUME * 1.2, fade_in=3.0, loops=True)
    saul_sfx = AudioCue("Saul Entrance SFX", "audio/top_tier/SaulEntrance.mp3", volume=DEFAULT_VOLUME)
    climax_sfx = AudioCue("Climax SFX", "audio/top_tier/Climax.wav", fade_in=0.5, volume=DEFAULT_VOLUME)
    guest_exit_sfx = AudioCue("Guest Exit", "audio/top_tier/TriumphantExit.mp3", volume=DEFAULT_VOLUME)
    explosion_sfx = AudioCue("Explosion", "audio/top_tier/ExplosionSFX.mp3", volume=1., pan=-1.)
    sfx_cues = construct_single_active_cues(bgm_sfx, saul_sfx, climax_sfx, explosion_sfx, guest_exit_sfx)

    bgm_trigger = sfx_cues[0]
    saul_trigger = MultiCue("Saul Entrance", [sfx_cues[1]])
    saul_trigger.add_cue(sfx_cues[0], from_start=False)
    climax_trigger = MultiCue("Climax", [sfx_cues[2]])
    climax_trigger.add_cue(sfx_cues[0], from_start=False)

    room_up = SetChannelsCue("Room lights up", dmx, {4: 127}, 2.)
    light1on = SetChannelsCue("Light 1 On", dmx, {1: 255}, 3.)
    light1off = SetChannelsCue("Light 1 Off", dmx, {1: 0}, 3.)
    light2on = SetChannelsCue("Light 2 On", dmx, {2: 255})
    light2off = SetChannelsCue("Light 2 Off", dmx, {2: 0})

    full_explosion = MultiCue("Explosion", [
        sfx_cues[-2],
        ExplosionCue("Explosion Lights", dmx),
    ])
    full_explosion.add_cue(sfx_cues[-1], 10.0)
    wait_then_explode = MultiCue("Wait then explode")
    wait_then_explode.add_cue(full_explosion, 5.)

    cues = [room_up, bgm_trigger, saul_trigger, climax_trigger, full_explosion]
    key_cues = {"e": full_explosion}  # {"q": light1on, "w": light2on, "a": light1off, "s": light2off, "e": full_explosion}
    dmx.start()
    Controller(CueList(cues), key_cues).run()

if __name__ == "__main__":
    main()
