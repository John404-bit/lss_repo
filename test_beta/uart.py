import sys
import serial
from typing import Protocol, Optional, Any

# Defaults — match Arduino sketches
DEFAULT_BAUD = 9600
DEFAULT_PORT_WINDOWS = 'COM9'
DEFAULT_PORT_UNIX = '/dev/ttyACM0'


class UARTLike(Protocol):
    """Typing protocol describing the minimal UART API used by the GUI.

    This enables structural typing so the fake UART simulator can be
    used without strict inheritance.
    """

    def send_command(self, cmd: str) -> None: ...

    def read_line(self) -> Optional[str]: ...

    def is_open(self) -> bool: ...

    def close(self) -> None: ...


class UARTReader:
    """Simple, robust UART helper for reading lines and sending commands.

    Usage:
        r = UARTReader()                # picks sensible default port
        r.send_command('POWER ON')
        line = r.read_line()
        r.close()
    Or as context manager:
        with UARTReader(port='COM9') as r:
            r.send_command(...)
            print(r.read_line())
    """

    def __init__(self, port: Optional[str] = None, baud: int = DEFAULT_BAUD, timeout: float = 1.0):
        if port is None:
            if sys.platform.startswith('win'):
                port = DEFAULT_PORT_WINDOWS
            else:
                port = DEFAULT_PORT_UNIX

        self.port = port
        self.baud = baud
        self.timeout = timeout
        self.ser: Any = None
        self.open()

    def open(self):
        try:
            self.ser = serial.Serial(self.port, self.baud, timeout=self.timeout)
        except Exception:
            self.ser = None
            raise

    def is_open(self) -> bool:
        return self.ser is not None and getattr(self.ser, 'is_open', True)

    def read_line(self) -> str | None:
        """Read a single line from serial (decoded). Returns None on timeout/no data."""
        if not self.is_open():
            return None
        try:
            raw = self.ser.readline()
            if not raw:
                return None
            return raw.decode(errors='ignore').strip()
        except Exception:
            return None

    def send_command(self, cmd: str):
        """Send a command terminated with newline."""
        if not self.is_open():
            raise RuntimeError('Serial port not open')
        data = (cmd + '\n').encode()
        self.ser.write(data)

    def close(self):
        try:
            if self.ser and getattr(self.ser, 'is_open', True):
                self.ser.close()
        finally:
            self.ser = None

    # context manager
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
 