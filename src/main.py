"""Define your show here"""

from src.cues.audio_cue import AudioCue
from controller import Controller
from cue_list import CueList
from src.cues.lighting.explosion_cue import ExplosionCue
from src.cues.lighting.set_channels_cue import SetChannelsCue
from src.cues.multi_cue import MultiCue
from src.cues.stop_cue import StopCue
from src.dmx.engine import DmxEngine
from src.dmx.enttec_pro import EnttecProOutput
from src.dmx.output import NullOutput


def main():
    bgm = AudioCue("Ambient BGM", "audio/top_tier/AmbientBGM.mp3", volume=0.5, fade_in=3.0, loops=True)
    saul = AudioCue("Saul Entrance", "audio/top_tier/SaulEntrance.mp3")
    climax = AudioCue("Climax", "audio/top_tier/Climax.wav", fade_in=0.5, loops=True)
    guest_exit = AudioCue("Guest Exit", "audio/top_tier/TriumphantExit.mp3")

    dmx = DmxEngine(EnttecProOutput("COM7"))
    # dmx = DmxEngine(NullOutput())
    light1on = SetChannelsCue("Light 1 On", dmx, {1: 255}, 3.)
    light1off = SetChannelsCue("Light 1 Off", dmx, {1: 0}, 3.)
    light2on = SetChannelsCue("Light 2 On", dmx, {2: 255})
    light2off = SetChannelsCue("Light 2 Off", dmx, {2: 0})

    full_explosion = MultiCue("Explosion", [
        AudioCue("Explosion SFX", "audio/top_tier/ExplosionSFX.mp3", volume=1., pan=-1.),
        ExplosionCue("Explosion Lights", dmx)
    ])

    cues = [bgm, saul, climax, full_explosion, guest_exit]
    key_cues = {"q": light1on, "w": light2on, "a": light1off, "s": light2off, "e": full_explosion}
    dmx.start()
    Controller(CueList(cues), key_cues).run()

if __name__ == "__main__":
    main()
