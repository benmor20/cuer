"""Read single keypresses from the terminal, without waiting for Enter.

Use `key_capture()` around a loop of `read_key()` calls. Arrow keys come back
as the names UP, DOWN, LEFT and RIGHT; other special keys (function keys etc.)
are swallowed and come back as an empty string.

Run `python -m src.keyboard` to see exactly which keys reach the program in
your terminal or IDE (some keys are grabbed before the program ever sees them).
"""

import sys
from contextlib import contextmanager
from typing import Iterator

TAB = "\t"
BACKSPACE = "\x7f"  # read_key() also reports the "\x08" that some terminals send as this
UP, DOWN, LEFT, RIGHT = "up", "down", "left", "right"
ARROW_KEYS = (UP, DOWN, LEFT, RIGHT)


def ctrl(letter: str) -> str:
    """The character produced by pressing ctrl + `letter`."""
    return chr(ord(letter.lower()) - ord("a") + 1)


def describe_key(key: str) -> str:
    """A human-readable name for a key, e.g. 'space', 'ctrl-b', 'left'."""
    names = {" ": "space", TAB: "tab", BACKSPACE: "backspace", "\r": "enter", "\n": "enter"}
    if key in names:
        return names[key]
    if len(key) == 1 and ord(key) < 32:
        return f"ctrl-{chr(ord(key) + 96)}"
    return key


try:
    import msvcrt  # Windows

    _WINDOWS_ARROWS = {"H": UP, "P": DOWN, "K": LEFT, "M": RIGHT}

    @contextmanager
    def key_capture() -> Iterator[None]:
        yield  # the Windows console already delivers keys one at a time

    def _read_raw_key() -> str:
        key = msvcrt.getwch()
        if key in ("\x00", "\xe0"):  # arrow/function key: a two-part code
            return _WINDOWS_ARROWS.get(msvcrt.getwch(), "")
        return key

except ImportError:
    import os
    import select
    import termios
    import tty

    # Arrow keys arrive as ESC followed by one of these (either "cursor key mode").
    _ESCAPE_ARROWS = {
        "[A": UP, "[B": DOWN, "[C": RIGHT, "[D": LEFT,
        "OA": UP, "OB": DOWN, "OC": RIGHT, "OD": LEFT,
    }

    @contextmanager
    def key_capture() -> Iterator[None]:
        """Put the terminal in single-key mode, restoring it on the way out."""
        fd = sys.stdin.fileno()
        original = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)
            settings = termios.tcgetattr(fd)
            # Without this the terminal swallows ctrl-s / ctrl-q to pause/resume output.
            settings[0] &= ~termios.IXON
            termios.tcsetattr(fd, termios.TCSADRAIN, settings)
            yield
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, original)

    def _read_escape_sequence(fd: int) -> str:
        """Read what follows an ESC byte, stopping at the end of the sequence."""
        sequence = ""
        while select.select([fd], [], [], 0.02)[0]:
            sequence += os.read(fd, 1).decode(errors="ignore")
            if sequence[:1] not in ("[", "O"):
                break  # alt+key (or a lone ESC): nothing more to read
            if len(sequence) > 1 and (sequence[0] == "O" or "@" <= sequence[-1] <= "~"):
                break  # reached the final character of the sequence
        return sequence

    def _read_raw_key() -> str:  # macOS / Linux
        fd = sys.stdin.fileno()
        key = os.read(fd, 1).decode(errors="ignore")
        if key == "\x1b":
            return _ESCAPE_ARROWS.get(_read_escape_sequence(fd), "")
        return key


def read_key() -> str:
    """Block until a key is pressed and return it ('' for special keys we ignore)."""
    key = _read_raw_key()
    return BACKSPACE if key == "\x08" else key


if __name__ == "__main__":
    print("Key tester: press keys to see what reaches the program. Ctrl-C to quit.")
    print("A key that prints nothing is being grabbed by your terminal or IDE.")
    try:
        with key_capture():
            while (pressed := read_key()) != ctrl("c"):
                label = describe_key(pressed) if pressed else "(special key, ignored)"
                print(f"{pressed!r:<8} {label}")
    except KeyboardInterrupt:
        pass
