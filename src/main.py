"""Define your show here"""

from src.cues.audio_cue import AudioCue
from controller import Controller
from cue_list import CueList
from src.cues.multi_cue import MultiCue
from src.cues.stop_cue import StopCue


def main():
    bgm = AudioCue("Ambient BGM", "audio/top_tier/AmbientBGM.wav", volume=0.5, fade_in=3.0, loops=True)
    explosion = AudioCue("Explosion", "audio/top_tier/ExplosionSFX.mp3", volume=1., pan=-1.)
    stop_bgm = StopCue("Stop BGM", [bgm], fade_out=2.0)
    full_explosion = MultiCue("Stop and Explode", [explosion.copy(), stop_bgm])
    saul = AudioCue("Saul Entrance", "audio/top_tier/SaulEntrance.mp3")
    climax = AudioCue("Climax", "audio/top_tier/Climax.mp3", fade_in=0.5)
    cues = [bgm, explosion, full_explosion, full_explosion.copy()]
    Controller(CueList(cues), {"c": climax, "s": saul}).run()

if __name__ == "__main__":
    main()
