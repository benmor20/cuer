"""Text-based operator console for running a CueList."""

from dataclasses import dataclass
from typing import Callable, Mapping

from src.cue_list import CueList
from src.cues.cue import Cue
from src.keyboard import (
    ARROW_KEYS,
    BACKSPACE,
    ENTER,
    LEFT,
    RIGHT,
    ctrl,
    describe_key,
    key_capture,
    read_key,
)


@dataclass(frozen=True)
class Controls:
    """Which key triggers each console action.

    Override any of them to avoid keys that your terminal or IDE grabs, e.g.
    `Controls(skip=ctrl("f"))`. Run `python -m src.keyboard` to see which keys
    actually reach the program.
    """

    go: str = " "  # fire the standby cue and advance
    skip: str = RIGHT  # advance past the standby cue without firing it
    back: str = LEFT  # move standby back one cue
    stop_all: str = BACKSPACE  # stop every cue immediately
    stop_list: str = ENTER  # stop cues in list only
    quit: str = ctrl("q")


class Controller:
    """Reads keypresses and drives a CueList.

    The control keys are set by `controls` (default: space = go, right arrow =
    skip, left arrow = back, backspace = stop all, ctrl-q = quit).

    key_cues optionally maps single characters to cues. Pressing the key fires
    that cue without moving the standby position. Keys are not case-sensitive.
    Those cues need not be in the cue list, and cues in the list need not have a key.
    """

    def __init__(
        self,
        cue_list: CueList,
        key_cues: Mapping[str, Cue] | None = None,
        controls: Controls | None = None,
    ) -> None:
        self._cue_list = cue_list
        self._controls = controls or Controls()
        self._key_cues = self._normalize_key_cues(key_cues or {})
        self._running = False
        self._bindings = self._build_bindings()

    @staticmethod
    def _normalize_key_cues(key_cues: Mapping[str, Cue]) -> dict[str, Cue]:
        normalized: dict[str, Cue] = {}
        for key, cue in key_cues.items():
            if len(key) != 1 or not key.isprintable() or key == " ":
                raise ValueError(
                    f"Invalid cue key {key!r}: use a single printable character other than space"
                )
            if key.lower() in normalized:
                raise ValueError(f"Key {key!r} is mapped to more than one cue (keys ignore case)")
            normalized[key.lower()] = cue
        return normalized

    def _build_bindings(self) -> dict[str, Callable[[], None]]:
        controls = self._controls
        keys = [controls.go, controls.skip, controls.back, controls.stop_all, controls.stop_list, controls.quit]
        actions = [self._go, self._skip, self._back, self._stop_all, self._stop_list, self._quit]

        bindings: dict[str, Callable[[], None]] = {}
        for key, action in zip(keys, actions):
            if len(key) != 1 and key not in ARROW_KEYS:
                raise ValueError(
                    f"Control keys must be a single character or an arrow key, got {key!r}"
                )
            if key.lower() in bindings:
                raise ValueError(f"Key '{describe_key(key)}' is assigned to more than one control")
            bindings[key.lower()] = action

        for key, cue in self._key_cues.items():
            if key in bindings:
                raise ValueError(f"Key '{describe_key(key)}' is used for both a control and a cue")
            bindings[key] = lambda k=key: self._handle_mapped_key(k)

        bindings.setdefault(ctrl("c"), self._quit)  # always keep a way out
        return bindings

    def run(self) -> None:
        self._load_all()
        self._running = True
        self._print_status()
        try:
            with key_capture():
                while self._running:
                    action = self._bindings.get(read_key().lower())
                    if action is not None:
                        action()
                        self._print_status()
        except KeyboardInterrupt:
            pass
        finally:
            self._stop_all()

    # --- actions ---------------------------------------------------------

    def _load_all(self) -> None:
        self._cue_list.load_all()
        for cue in self._key_cues.values():
            cue.load()  # harmless if the cue is also in the list: loading happens once

    def _go(self) -> None:
        self._cue_list.go()

    def _skip(self) -> None:
        self._cue_list.skip()

    def _back(self) -> None:
        self._cue_list.back()

    def _stop_all(self) -> None:
        self._stop_list()
        for cue in self._key_cues.values():
            cue.stop()

    def _stop_list(self) -> None:
        self._cue_list.stop_all()

    def _handle_mapped_key(self, key: str) -> None:
        cue = self._key_cues[key]
        if cue.is_running:
            cue.stop()
        else:
            cue.start()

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
        if self._key_cues:
            print("--- Keys " + "-" * 44)
            for key, cue in self._key_cues.items():
                print(f"   [{key}] {cue}")
        c = self._controls
        labels = [describe_key(key) for key in (c.go, c.skip, c.back, c.stop_all, c.stop_list, c.quit)]
        print(
            f"[{labels[0]}] go   [{labels[1]}] skip   [{labels[2]}] back   "
            f"[{labels[3]}] stop all   [{labels[4]}] stop list   [{labels[5]}] quit"
        )
