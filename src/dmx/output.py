"""Where DMX frames go: real hardware, or nowhere."""

from abc import ABC, abstractmethod

UNIVERSE_SIZE = 512  # channels in one DMX universe
MAX_LEVEL = 255


class DmxOutput(ABC):
    """A device that transmits DMX frames."""

    @abstractmethod
    def open(self) -> None:
        """Connect to the device. Raises if it can't be reached."""

    @abstractmethod
    def send(self, frame: bytes) -> None:
        """Transmit one frame: UNIVERSE_SIZE bytes, channel 1 first."""

    @abstractmethod
    def close(self) -> None:
        """Disconnect from the device."""


class NullOutput(DmxOutput):
    """Goes nowhere. For trying a show without hardware, and for tests."""

    def __init__(self) -> None:
        self.is_open = False
        self.frames_sent = 0
        self.last_frame: bytes | None = None

    def open(self) -> None:
        self.is_open = True

    def send(self, frame: bytes) -> None:
        self.last_frame = frame
        self.frames_sent += 1

    def close(self) -> None:
        self.is_open = False
