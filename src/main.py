"""Define your show here"""

from audio_cue import AudioCue
from controller import Controller
from cue_list import CueList

cues = [
    AudioCue("Ambient BGM", "audio/AmbientBGM.wav", volume=0.5),
    AudioCue("Explosion", "audio/ExplosionSFX.mp3", volume=1., pan=-1.),
]

if __name__ == "__main__":
    Controller(CueList(cues)).run()
