"""Read a single keypress from the terminal, without waiting for Enter."""

try:
    import msvcrt  # Windows

    def read_key() -> str:
        return msvcrt.getwch()

except ImportError:
    import sys
    import termios
    import tty

    def read_key() -> str:  # macOS / Linux
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)
            return sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
