"""Define your show here"""

from src.cues.audio_cue import AudioCue
from controller import Controller
from cue_list import CueList
from src.cues.stop_cue import StopCue


def main():
    bgm = AudioCue("Ambient BGM", "audio/top_tier/AmbientBGM.wav", volume=0.5)
    explosion = AudioCue("Explosion", "audio/top_tier/ExplosionSFX.mp3", volume=1., pan=-1.)
    stop_bgm = StopCue("Stop BGM", [bgm])
    cues = [bgm, explosion, stop_bgm]
    Controller(CueList(cues)).run()

if __name__ == "__main__":
    main()
