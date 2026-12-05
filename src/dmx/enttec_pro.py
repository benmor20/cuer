"""DMX output through an ENTTEC DMX USB Pro, or any interface that speaks its protocol
(this includes the DMXking ultraDMX range).

Requires pyserial:  pip install pyserial
"""

import serial

from src.dmx.output import DmxOutput

_START_BYTE = 0x7E
_END_BYTE = 0xE7
_SEND_DMX_LABEL = 6  # "Output Only Send DMX Packet Request"
_DMX_START_CODE = 0x00


class DmxConnectionError(RuntimeError):
    pass


class EnttecProOutput(DmxOutput):
    """port: the interface's serial port, e.g. "COM3", "/dev/ttyUSB0" or "/dev/tty.usbserial-XXXX".

    To list the ports on your machine:  python -m serial.tools.list_ports
    """

    def __init__(self, port: str) -> None:
        self.port = port
        self._serial: serial.Serial | None = None

    def open(self) -> None:
        try:
            # The interface is a USB device, so the baud rate is ignored; pyserial just needs one.
            self._serial = serial.Serial(self.port, baudrate=57600, write_timeout=1.0)
        except serial.SerialException as error:
            raise DmxConnectionError(
                f"Could not open the DMX interface on {self.port}: {error}"
            ) from error

    def send(self, frame: bytes) -> None:
        if self._serial is None:
            raise RuntimeError("DMX output is not open")
        payload = bytes([_DMX_START_CODE]) + frame
        header = bytes([_START_BYTE, _SEND_DMX_LABEL, len(payload) & 0xFF, len(payload) >> 8])
        self._serial.write(header + payload + bytes([_END_BYTE]))

    def close(self) -> None:
        if self._serial is not None:
            self._serial.close()
            self._serial = None
