import threading
import queue
import time


class FakeUART:
    """A minimal fake UART with the same API used by LLSController.

    Methods:
      - send_command(cmd): called by the GUI to send a command
      - read_line(): non-blocking, returns a line (str) or None
      - is_open(): returns True while running
      - close(): stop background activity

    This simulator pushes an INIT handshake, a couple of SENSOR lines,
    periodic ambient and motion events, and replies to some commands.
    """

    def __init__(self):
        self._q = queue.Queue()
        self._running = True
        self._power_on = True
        self._lock = threading.Lock()
        self._thread = threading.Thread(target=self._bg_loop, daemon=True)
        self._thread.start()

    def _bg_loop(self):
        # initial handshake
        time.sleep(0.2)
        self._enqueue('INIT OK')
        self._enqueue('SENSOR LDR OK: 512')
        self._enqueue('SENSOR PIR STATE: LOW')

        ambient = 400
        motion_state = False
        last_motion = 0

        while self._running:
            # periodic ambient report
            time.sleep(2.0)
            # only emit sensor data when power is on
            if not self._power_on:
                continue
            ambient = max(0, ambient + (5 - int(time.time()) % 11))
            self._enqueue(f'Ambient: {ambient}')

            # occasionally simulate motion
            if int(time.time()) % 10 == 0:
                motion_state = True
                last_motion = int(time.time())
                self._enqueue('Motion detected')

    def _enqueue(self, msg: str):
        try:
            self._q.put_nowait(msg + '\n')
        except Exception:
            pass

    # Public API
    def send_command(self, cmd: str):
        cmd = cmd.strip()
        # Simulate typical Arduino replies
        if cmd.upper() == 'POWER ON':
            self._power_on = True
            self._enqueue('Power is ON')
        elif cmd.upper() == 'POWER OFF':
            self._power_on = False
            self._enqueue('Power is OFF')
        elif cmd.upper().startswith('SET INTENSITY'):
            self._enqueue(f'Intensity set to {cmd.split()[-1].upper()}')
        else:
            # echo unknown command
            self._enqueue(f'Unknown command: {cmd}')

    def read_line(self):
        try:
            return self._q.get_nowait()
        except queue.Empty:
            return None

    def is_open(self):
        return self._running

    def close(self):
        with self._lock:
            self._running = False
