"""Define your show here"""

from src.cues.audio_cue import AudioCue
from controller import Controller
from cue_list import CueList
from src.cues.lighting.set_channels_cue import SetChannelsCue
from src.cues.multi_cue import MultiCue
from src.cues.stop_cue import StopCue
from src.dmx.engine import DmxEngine
from src.dmx.enttec_pro import EnttecProOutput
from src.dmx.output import NullOutput


def main():
    bgm = AudioCue("Ambient BGM", "audio/top_tier/AmbientBGM.wav", volume=0.5, fade_in=3.0, loops=True)
    explosion = AudioCue("Explosion", "audio/top_tier/ExplosionSFX.mp3", volume=1., pan=-1.)
    stop_bgm = StopCue("Stop BGM", [bgm], fade_out=2.0)
    full_explosion = MultiCue("Stop and Explode", [explosion.copy(), stop_bgm])
    saul = AudioCue("Saul Entrance", "audio/top_tier/SaulEntrance.mp3")
    climax = AudioCue("Climax", "audio/top_tier/Climax.wav", fade_in=0.5, loops=True)

    # dmx = DmxEngine(EnttecProOutput("COM7"))
    dmx = DmxEngine(NullOutput())
    light1on = SetChannelsCue("Light 1 On", dmx, {1: 255}, 3.)
    light1off = SetChannelsCue("Light 1 Off", dmx, {1: 0}, 3.)
    light2on = SetChannelsCue("Light 2 On", dmx, {2: 255})
    light2off = SetChannelsCue("Light 2 Off", dmx, {2: 0})
    cues = [bgm, explosion, full_explosion, full_explosion.copy()]

    dmx.start()
    Controller(CueList(cues), {"c": climax, "v": saul, "q": light1on, "w": light2on, "a": light1off, "s": light2off}).run()

if __name__ == "__main__":
    main()
