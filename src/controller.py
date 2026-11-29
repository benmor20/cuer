"""Text-based operator console for running a CueList."""

from cue_list import CueList
from keyboard import read_key

CTRL_C = "\x03"


class Controller:
    """Reads keypresses and drives a CueList.

    Keys:
        space / n   GO: fire the standby cue and advance
        b           move standby back one cue
        s           stop all cues
        q           quit
    """

    def __init__(self, cue_list: CueList) -> None:
        self._cue_list = cue_list
        self._running = False
        self._bindings = {
            " ": self._go,
            "n": self._go,
            "b": self._back,
            "s": self._stop_all,
            "q": self._quit,
            CTRL_C: self._quit,
        }

    def run(self) -> None:
        self._cue_list.load_all()
        self._running = True
        self._print_status()
        try:
            while self._running:
                key = read_key()
                print(f"Detected key {key}")
                action = self._bindings.get(key)
                if action is not None:
                    action()
                    self._print_status()
        except KeyboardInterrupt:
            pass
        finally:
            self._cue_list.stop_all()

    # --- actions ---------------------------------------------------------

    def _go(self) -> None:
        self._cue_list.go()

    def _back(self) -> None:
        self._cue_list.back()

    def _stop_all(self) -> None:
        self._cue_list.stop_all()

    def _quit(self) -> None:
        self._running = False

    # --- display ---------------------------------------------------------

    def _print_status(self) -> None:
        standby = self._cue_list.standby_index
        print("\n--- Cue list " + "-" * 40)
        for index, cue in enumerate(self._cue_list):
            marker = ">" if index == standby else " "
            print(f" {marker} {index + 1:>2}. {cue}")
        if standby >= len(self._cue_list):
            print("   (end of cue list)")
        print("[space/n] go   [b] back   [s] stop all   [q] quit")
