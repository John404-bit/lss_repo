"""LSS Terminal GUI (Windows-focused)

This file implements a simple terminal UI for the LSS lighting controller.
It is intentionally focused on Windows consoles (PowerShell / Windows Terminal).

- Background serial reader (uses `UARTReader`) that stores recent raw lines.
- A small header showing parsed status and categorized events.
- A non-flickering footer that updates in-place showing the last 5 raw messages.
- Live updates via polling input with a timeout (so the footer updates without user input).

Notes for maintainers:
- This module avoids Unix-specific termios/tty/select code and targets Windows input APIs
    (`msvcrt`). If you need cross-platform support, reintroduce the Unix branches carefully.

Terminology:
- ACK: short for acknowledgment — brief reply lines from the Arduino that confirm
    commands (for example: "POWER ON" -> "Power is now ON"). These are shown under
    the 'ACKs' section in the header when enabled.
- Raw: the unparsed raw ASCII lines received from the Arduino. These are kept in
    `self.recent_raw` and shown under the footer heading '--- Recent Arduino messages ---'.
"""

import os
import platform
import time
import sys
import serial
import threading
import queue
from collections import deque
from uart import UARTReader, UARTLike
from datetime import datetime, timedelta

# Enable ANSI escape sequence processing on Windows so colors work in modern consoles.
if platform.system() == 'Windows':
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        STD_OUTPUT_HANDLE = -11
        handle = kernel32.GetStdHandle(STD_OUTPUT_HANDLE)
        mode = ctypes.c_uint()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
            new_mode = mode.value | ENABLE_VIRTUAL_TERMINAL_PROCESSING
            kernel32.SetConsoleMode(handle, new_mode)
    except Exception:
        pass

# Use colorama on Windows to improve ANSI handling across consoles.
try:
    from colorama import init as _colorama_init
    _colorama_init()
except Exception:
    # colorama is optional; if not installed we still attempt to enable VT mode above.
    pass


def _colorize_tokens(s: str) -> str:
    """Apply token-based coloring to a string.

    Tokens colored (case-insensitive):
    - 'detected' -> green
    - 'FAIL' / 'ERROR' -> red
    - 'OK' -> cyan
    - 'INIT' -> yellow
    """
    try:
        import re

        def repl(m):
            t = m.group(0)
            tl = t.lower()
            if tl == 'detected':
                return '\x1b[32m' + t + '\x1b[0m'
            if tl in ('fail', 'error'):
                return '\x1b[31m' + t + '\x1b[0m'
            if tl == 'ok':
                return '\x1b[36m' + t + '\x1b[0m'
            if tl == 'init':
                return '\x1b[33m' + t + '\x1b[0m'
            return t

        # Replace whole-word tokens only
        return re.sub(r"\b(detected|fail|error|ok|init)\b", repl, s, flags=re.IGNORECASE)
    except Exception:
        return s

# Defaults (can be changed from GUI)
ARDUINO_PORT = 'COM9'
BAUD = 9600
# Do not open serial port at import time — open it from the controller.

class LLSController:
    """Controller model for the LSS lighting system.

    This class represents the application-side view of the Arduino
    lighting controller. It keeps track of state (power, mode,
    intensity), holds recent raw serial messages for UI display, and
    runs background threads for serial reading and periodic sampling.

    Attributes:
        initialised (bool): True if the controller has run its init routine.
        power_on (bool): True when power is turned on.
        mode (str): 'auto' or 'manual'.
        intensity (str): 'low', 'medium', or 'high'.
        sensor_info (dict): last parsed sensor lines from the Arduino.
        last_ambient (int|None): last ambient/lux reading.
        last_motion (str|None): timestamp string of the last motion event.
        recent_raw (collections.deque): most recent raw lines from serial.
    """

    def send_arduino(self, cmd):
        """Send a command to the Arduino and read a short reply.

        Args:
            cmd (str): Command text to send (without trailing newline).

        The method writes the command followed by a newline and then
        briefly attempts to read a single-line response which is printed
        to stdout if present. Errors are printed but not raised.
        """
        if not hasattr(self, 'uart') or self.uart is None:
            print("[Arduino]: serial port not available")
            return

        try:
            self.uart.send_command(cmd)
            # brief pause for reply
            time.sleep(0.1)
            resp = self.uart.read_line()
            if resp:
                print(f"[Arduino]: {resp}")
        except Exception as e:
            print(f"[Arduino] serial error: {e}")
            # no logger: just print the error

    def __init__(self, open_serial: bool = True):
        """Create controller, attempt serial open, and start background tasks.

        The constructor attempts to open the default serial port defined by
        `ARDUINO_PORT`. If opening fails the controller remains usable for
        offline testing but `sensors_ok` will be False and the background
        reader will attempt to reconnect periodically.
        """
        self.initialised = False
        self.power_on = False
        self.mode = "auto"
        self.intensity = "medium"
        # sensor/state info from Arduino
        self.init_ok = False
        self.sensor_info = {}  # e.g. {'LDR': 'OK:512', 'PIR': 'HIGH'}
        self.last_ambient = None
        self.last_motion = None
        # UART helper and background reader
        self.uart: UARTLike | None = None
        self.reader_thread = None
        self.reader_stop = threading.Event()
        self.reader_queue = queue.Queue()
        # persistent raw message buffer (keeps recent incoming lines)
        # limit to last 5 messages
        self.recent_raw = deque(maxlen=5)
        # No logger: keep simple status only
        self.log_path = None
        # Try to open default port if requested (allow tests/fake runner to skip)
        if open_serial:
            try:
                self.uart = UARTReader(port=ARDUINO_PORT, baud=BAUD, timeout=0.5)
                self.sensors_ok = True
            except Exception as e:
                print(f"Warning: could not open serial port {ARDUINO_PORT}: {e}")
                self.uart = None
                self.sensors_ok = False
        else:
            self.uart = None
            self.sensors_ok = False

        # Start background reader thread (will attempt reconnect if needed)
        self.start_reader()
        self.data_log = []  # list of (datetime, value_kW)
        self.data_stop = threading.Event()
        self.data_thread = threading.Thread(target=self._data_loop, daemon=True)
        self.data_thread.start()
        # Display toggles for categories (default: status hidden for simplicity)
        self.show_raw = True
        self.show_telemetry = True
        self.show_sensors = True
        self.show_ack = True
        # show or hide the entire status/header area; default to hidden per request
        self.show_status = False

    # Init / Power

    def init_system(self):
        self.sensors_ok = True
        self.initialised = True
        self.power_on = True
        self.mode = "auto"
        return True, "System is initialized and running in automatic mode."

    def toggle_power(self):
        if not self.initialised and not self.power_on:
            return self.init_system()

        self.power_on = not self.power_on
        state = "on" if self.power_on else "off"
        return True, f"System is now {state}."

    # Manual mode

    def set_manual_intensity(self, level):
        if not self.initialised or not self.power_on:
            return False, "System is not powered on/initialized."

        if level not in ("low", "medium", "high"):
            return False, "Invalid level."

        self.mode = "manual"
        self.intensity = level
        return True, f"Light intensity is now set to {level.upper()}."

    # Automatic mode

    def set_automatic(self):
        if not self.initialised or not self.power_on:
            return False, "System is not powered on/initialized."

        self.mode = "auto"
        self.intensity = "medium"
        return True, "System is now running in AUTOMATIC mode."

    # Data / monitoring

    def generate_data_if_running(self):
        if not (self.initialised and self.power_on):
            return

        base = {"low": 5.0, "medium": 10.0, "high": 15.0}[self.intensity]
        value = base
        now = datetime.now()
        self.data_log.append((now, float(value)))
        # prune to keep last ~48 hours (depending on sampling interval)
        cutoff = now - timedelta(days=2)
        self.data_log = [e for e in self.data_log if e[0] >= cutoff]

    def get_data(self):
        """Return sampled data as a list of (timestamp_str, value).

        The timestamps are formatted as YYYY-MM-DD HH:MM:SS strings for
        easy printing in the UI. This triggers a sample if the system
        is running to ensure the latest instantaneous value is present.
        """

        self.generate_data_if_running()
        result = [(dt.strftime('%Y-%m-%d %H:%M:%S'), val) for dt, val in list(self.data_log)]
        return result

    def _data_loop(self):
        """Background sampler: records instantaneous power usage periodically when running."""
        interval = 10.0  # seconds between samples (for demo/testing)
        while not self.data_stop.is_set():
            if self.initialised and self.power_on:
                try:
                    self.generate_data_if_running()
                except Exception:
                    pass
            time.sleep(interval)

    def stop_data(self):
        try:
            self.data_stop.set()
            if self.data_thread and self.data_thread.is_alive():
                self.data_thread.join(timeout=1)
        except Exception:
            pass

    def get_data_stats(self):
        """Return statistical summaries over collected samples.

        Returns a dict containing:
        - `current_power`: estimated instantaneous power (kW)
        - `hourly_avg`: average power over the last hour
        - `day_min`, `day_max`, `day_avg`: min/max/avg for last 24 hours
        - `total_kwh`: approximate energy (kWh) integrated over last 24 hours
        """
        now = datetime.now()
        mapping = {"low": 5.0, "medium": 10.0, "high": 15.0}
        current_power = mapping.get(self.intensity, 0.0) if (self.initialised and self.power_on) else 0.0

        # hourly average (last 60 minutes)
        one_hour_ago = now - timedelta(hours=1)
        hour_entries = [e for e in self.data_log if e[0] >= one_hour_ago]
        hourly_avg = sum(v for _, v in hour_entries) / len(hour_entries) if hour_entries else 0.0

        # 24-hour stats
        day_ago = now - timedelta(days=1)
        day_entries = [e for e in self.data_log if e[0] >= day_ago]
        if not day_entries:
            day_min = day_max = day_avg = 0.0
            total_kwh = 0.0
        else:
            vals = [v for _, v in day_entries]
            day_min = min(vals)
            day_max = max(vals)
            day_avg = sum(vals) / len(vals)
            # integrate energy over time using trapezoid rule
            total_kwh = 0.0
            # sort entries
            seq = sorted(day_entries, key=lambda x: x[0])
            for i in range(len(seq) - 1):
                t1, p1 = seq[i]
                t2, p2 = seq[i + 1]
                dt_hours = (t2 - t1).total_seconds() / 3600.0
                total_kwh += (p1 + p2) / 2.0 * dt_hours
            # add last sample to now
            if seq:
                t_last, p_last = seq[-1]
                dt_hours = (now - t_last).total_seconds() / 3600.0
                total_kwh += p_last * dt_hours

        return {
            'current_power': current_power,
            'hourly_avg': hourly_avg,
            'day_min': day_min,
            'day_max': day_max,
            'day_avg': day_avg,
            'total_kwh': total_kwh,
        }

    # Restart

    def restart(self):
        self.initialised = False
        self.power_on = False
        self.mode = "auto"
        self.intensity = "medium"

        ok, msg = self.init_system()
        return ok, "System has been restarted. " + msg

    # Status text

    def status_text(self):
        """Compose a short single-line status summary for display in the UI.

        The returned string includes power, mode, intensity, sensor status,
        and recent telemetry values when available.
        """

        if not self.initialised:
            status = "Not initialized"
        elif not self.power_on:
            status = "Powered off"
        else:
            status = "Powered on"

        mode = "AUTO" if self.mode == "auto" else "MANUAL"
        sensor_status = "OK" if self.sensors_ok else "ERROR"

        parts = [f"Status: {status}", f"Mode: {mode}", f"Intensity: {self.intensity.upper()}", f"Sensors: {sensor_status}"]
        # Add estimated LED brightness and power usage for quick glance
        try:
            mapping = {"low": 5.0, "medium": 10.0, "high": 15.0}
            pct = {"low": 33, "medium": 66, "high": 100}
            est_power = mapping.get(self.intensity, 0.0) if (self.initialised and self.power_on) else 0.0
            est_pct = pct.get(self.intensity, 0)
            parts.append(f"LED: {est_pct}% (~{est_power:.1f} kW)")
        except Exception:
            pass
        if getattr(self, 'init_ok', False):
            parts.append('INIT: OK')
        if getattr(self, 'last_ambient', None) is not None:
            parts.append(f"Ambient: {self.last_ambient}")
        if getattr(self, 'last_motion', None) is not None:
            parts.append(f"Last motion: {self.last_motion}")

        # include any sensor_info entries
        for k, v in getattr(self, 'sensor_info', {}).items():
            parts.append(f"{k}: {v}")

        return ' | '.join(parts)

    # ---- Serial / background reader helpers ----
    def start_reader(self):
        """Start the background serial reader thread.

        The thread attempts to keep the UART connection open and will parse
        incoming lines into controller fields and append raw lines to
        `recent_raw` for the UI to consume.
        """

        if self.reader_thread and self.reader_thread.is_alive():
            return

        self.reader_stop.clear()
        self.reader_thread = threading.Thread(target=self._reader_loop, daemon=True)
        self.reader_thread.start()

    def stop_reader(self):
        """Stop the background reader thread and close any open UART.

        Attempts to join the reader thread and stop the data sampler. It
        is safe to call multiple times.
        """

        if not self.reader_thread:
            return
        self.reader_stop.set()
        self.reader_thread.join(timeout=1)
        self.reader_thread = None
        # stop data sampler as well
        try:
            self.stop_data()
        except Exception:
            pass
        if self.uart:
            try:
                self.uart.close()
            except Exception:
                pass
            self.uart = None

    def _reader_loop(self):
        """Background loop that reads from UART and updates controller state.

        Behavior:
        - If the UART is disconnected, attempts to reconnect periodically.
        - Reads lines and pushes them to `reader_queue` and `recent_raw`.
        - Parses known message prefixes (INIT, SENSOR, Ambient, Motion)
          to update `init_ok`, `sensor_info`, `last_ambient`, and
          `last_motion` accordingly.
        """
        while not self.reader_stop.is_set():
            if self.uart is None or not self.uart.is_open():
                # try reconnect
                try:
                    self.uart = UARTReader(port=ARDUINO_PORT, baud=BAUD, timeout=0.5)
                    print(f"[Arduino] reconnected to {ARDUINO_PORT}")
                    self.sensors_ok = True
                except Exception:
                    self.sensors_ok = False
                    time.sleep(2)
                    continue

            try:
                line = self.uart.read_line()
                if line:
                    # Push to queue and print
                    try:
                        self.reader_queue.put_nowait(line)
                    except Exception:
                        pass
                    # store raw message (strip newline) so UI can show it persistently
                    try:
                        self.recent_raw.append(line.rstrip('\n'))
                    except Exception:
                        pass
                    # Parse some known message patterns to update GUI state
                    l = line.strip()
                    # INIT
                    if l.upper().startswith('INIT'):
                        self.init_ok = True
                    # SENSOR lines
                    elif l.upper().startswith('SENSOR LDR'):
                        # e.g. 'SENSOR LDR OK: 512' or 'SENSOR LDR FAIL'
                        self.sensor_info['LDR'] = l.partition(':')[2].strip() if ':' in l else l
                    elif l.upper().startswith('SENSOR PIR') or 'PIR' in l.upper():
                        # e.g. 'SENSOR PIR STATE: HIGH'
                        self.sensor_info['PIR'] = l.partition(':')[2].strip() if ':' in l else l
                    # Ambient / Lux lines
                    elif l.lower().startswith('ambient') or l.lower().startswith('lux'):
                        # try to extract number
                        import re
                        m = re.search(r"(\d{1,4})", l)
                        if m:
                            self.last_ambient = int(m.group(1))
                    elif 'motion detected' in l.lower():
                        self.last_motion = time.strftime('%H:%M:%S')

                    # Do not print raw lines here — UI shows recent messages in footer/header.
                    # This avoids duplicate output flooding the console.
                    pass
                else:
                    # no data — short sleep to avoid tight loop
                    time.sleep(0.1)
            except Exception:
                # On error, drop uart and attempt reconnect
                try:
                    if self.uart:
                        self.uart.close()
                except Exception:
                    pass
                self.uart = None
                self.sensors_ok = False
                time.sleep(1)

    def set_port(self, port, baud=BAUD):
        """Change the serial port used by the controller.

        Args:
            port (str): Port name (e.g. 'COM9').
            baud (int): Baud rate (defaults to `BAUD`).

        This method stops the reader thread, attempts to open the new
        port and restarts the reader so that incoming messages are
        consumed from the new connection.
        """
        global ARDUINO_PORT, BAUD
        ARDUINO_PORT = port
        BAUD = baud
        # restart reader to pick up new port
        self.stop_reader()
        try:
            self.uart = UARTReader(port=ARDUINO_PORT, baud=BAUD, timeout=0.5)
            self.sensors_ok = True
        except Exception as e:
            print(f"Could not open port {port}: {e}")
            self.uart = None
            self.sensors_ok = False
        self.start_reader()

    # No logger: removed _log method — status shown via status_text()


# ----------------- GUI APP -----------------

class LSSApp:
    """Terminal-based application wrapper for the LSS controller.

    This class provides the interactive menus, header/footer rendering,
    and keyboard navigation handling. It is intentionally minimal and
    uses `LLSController` as the model for system state.
    """

    def __init__(self, open_serial: bool = True):
        """Create the application and instantiate the controller model.

        Args:
            open_serial (bool): If False, the controller will not attempt to
                open a real serial port. Useful for offline testing with
                `FakeUART`.
        """
        self.ctrl = LLSController(open_serial=open_serial)

    # Terminal helpers

    def clear(self):
        if platform.system() == "Windows":
            os.system("cls")
        else:
            os.system("clear")

    def header(self, title):
        """Render the top header area including title and (optionally) status.

        The header prints a brief title, an optional section title, and the
        system status summary (if `self.ctrl.show_status` is True). It also
        shows small categorized recent-message snippets for quick inspection.
        """
        print("GUI - LSS Lighting Control System")
        if title:
            print(title)
        print("+--------------------------------------+\n")
        # Respect global show/hide of the status area
        if not getattr(self.ctrl, 'show_status', True):
            print('(Status hidden — press SPACE to show)')
            print('----------------------------------------\n')
            return

        print(self.ctrl.status_text())
        # Show toggles and a short categorized recent-messages area
        try:
            toggles = [
                ('Raw', self.ctrl.show_raw),
                ('Telemetry', self.ctrl.show_telemetry),
                ('Sensors', self.ctrl.show_sensors),
                ('ACK', self.ctrl.show_ack),
            ]
            tline = 'Toggles: ' + ' '.join(f"{name}:{'ON' if on else 'OFF'}" for name, on in toggles)
            print(tline)

            # Categorize recent_raw
            recent = list(self.ctrl.recent_raw)
            telemetry = []
            sensors = []
            ack = []
            raw_other = []
            for ln in recent:
                u = ln.upper()
                l = ln.lower()
                if 'SENSOR' in u or u.startswith('SENSOR'):
                    sensors.append(ln)
                elif l.startswith('ambient') or 'motion' in l or 'lux' in l:
                    telemetry.append(ln)
                elif 'power is' in l or 'intensity' in l or 'unknown command' in l:
                    ack.append(ln)
                else:
                    raw_other.append(ln)

            # Print sections based on flags
            if self.ctrl.show_telemetry and telemetry:
                print('\nEvents:')
                for ln in telemetry[-2:]:
                    ln2 = ln.replace('\n', ' ').rstrip()
                    print('  ' + _colorize_tokens(ln2))
            if self.ctrl.show_sensors and sensors:
                print('\nSensors:')
                for ln in sensors[-2:]:
                    print(f'  {ln}')
            if self.ctrl.show_ack and ack:
                print('\nACKs:')
                for ln in ack[-2:]:
                    print(f'  {ln}')
            if self.ctrl.show_raw and raw_other:
                print('\nOther:')
                for ln in raw_other[-3:]:
                    print(f'  {ln}')

            print('----------------------------------------')
        except Exception:
            pass
        print("----------------------------------------\n")

    # Key reading (arrow keys)

    def read_key(self):
        """
        Returns one of: 'UP', 'DOWN', 'LEFT', 'RIGHT', 'OTHER'
        Cross-platform (Windows + Linux/mac).
        """
        if platform.system() != "Windows":
            # This GUI is Windows-focused. For non-Windows platforms
            # the input handling is not implemented. Raise a clear error
            # so the developer knows to add a cross-platform branch.
            raise RuntimeError("read_key() only implemented on Windows (msvcrt)")

        import msvcrt
        while True:
            ch = msvcrt.getch()
            # Ctrl-C
            if ch == b"\x03":
                raise KeyboardInterrupt()
            # special keys (arrow keys)
            if ch == b"\xe0":
                ch2 = msvcrt.getch()
                if ch2 == b"H":
                    return "UP"
                elif ch2 == b"P":
                    return "DOWN"
                elif ch2 == b"K":
                    return "LEFT"
                elif ch2 == b"M":
                    return "RIGHT"
            else:
                # allow 'q' to quit and detect SPACE
                try:
                    c = ch.decode()
                    if c == 'q' or c == 'Q':
                        raise KeyboardInterrupt()
                    if c == ' ':
                        return 'SPACE'
                except Exception:
                    pass
                return "OTHER"

    def read_key_timeout(self, timeout: float):
        """Non-blocking key read with timeout (seconds). Returns key string or None.

        Uses platform-specific polling: on Windows uses msvcrt.kbhit(), on Unix uses select.
        """
        if platform.system() != "Windows":
            raise RuntimeError("read_key_timeout() only implemented on Windows (msvcrt)")

        end = time.time() + timeout
        import msvcrt
        while time.time() < end:
            if msvcrt.kbhit():
                try:
                    ch = msvcrt.getch()
                    # handle special/arrow keys
                    if ch == b"\x03":
                        raise KeyboardInterrupt()
                    # Do not treat Enter/Return as RIGHT here; only right-arrow is Enter
                    if ch == b"\xe0":
                        ch2 = msvcrt.getch()
                        if ch2 == b"H":
                            return "UP"
                        if ch2 == b"P":
                            return "DOWN"
                        if ch2 == b"K":
                            return "LEFT"
                        if ch2 == b"M":
                            return "RIGHT"
                    else:
                        try:
                            c = ch.decode()
                            if c in ('q', 'Q'):
                                raise KeyboardInterrupt()
                            if c == ' ':
                                return 'SPACE'
                        except Exception:
                            pass
                        return 'OTHER'
                except KeyboardInterrupt:
                    raise
            time.sleep(0.02)
        return None

    def wait_key(self):
        print("\n(Press LEFT ARROW to go back)")
        while True:
            key = self.read_key()
            if key == "LEFT":
                return

    # Menu with arrow keys

    def menu_select(self, title, options, allow_back=False):
        """
        UP/DOWN arrows  = Navigate
        RIGHT arrow     = select / open (returns index)
        LEFT arrow      = back (returns -1, if allow_back=True)
        """
        index = 0
        first_render = True
        self._prev_footer_lines = getattr(self, '_prev_footer_lines', 0)

        def render_full():
            # full clear+draw (for navigation updates)
            self.clear()
            self.header(title)
            # Menu options
            for i, label in enumerate(options):
                marker = "-->" if i == index else "  "
                print(f"{marker} {label}")

            # lidt luft og så "bund-bar" under menuen
            print("\n\n")
            print("[↑/↓] Navigate    [→] Enter    [←] Back")
            # reset footer tracking so next footer overwrite is correct
            self._prev_footer_lines = 0

        while True:
            if first_render:
                render_full()
                first_render = False

            # show footer with recent raw messages (isolated area at bottom)
            try:
                self.draw_footer()
            except Exception:
                pass

            # poll for a key with timeout so UI refreshes live
            key = None
            try:
                key = self.read_key_timeout(0.5)
            except KeyboardInterrupt:
                raise
            except Exception:
                key = None

            if key is None:
                # no navigation input; continue loop so footer keeps updating
                continue

            if key == "UP":
                index = (index - 1) % len(options)
                render_full()
                continue
            elif key == "DOWN":
                index = (index + 1) % len(options)
                render_full()
                continue
            elif key == "SPACE":
                # Toggle show/hide of the entire status/header
                try:
                    self.ctrl.show_status = not self.ctrl.show_status
                except Exception:
                    pass
                render_full()
                continue
            elif key == "LEFT" and allow_back:
                return -1
            elif key == "RIGHT":
                return index
            # OTHER ignored; continue waiting
    def draw_footer(self):
        """Draw the isolated footer area containing recent raw Arduino messages.

        This method attempts an in-place update using ANSI cursor moves so
        that the rest of the screen does not flicker. It hides the cursor
        temporarily while writing, restores it afterwards, and flushes
        stdout to ensure immediate display.
        """
        # Separator to indicate footer region
        # Attempt in-place overwrite of previous footer to avoid full-screen flicker.
        try:
            # hide cursor while updating footer
            print('\x1b[?25l', end='')
            recent = list(self.ctrl.recent_raw)[-5:]
            # build new footer lines
            lines = []
            lines.append('--- Recent Arduino messages ---')
            if not recent:
                lines.append('(no recent messages)')
            else:
                for ln in recent:
                    ln2 = ln.replace('\n', ' ').rstrip()
                    lines.append(_colorize_tokens(ln2))
            # no 'end' marker; build lines
            # If previous footer exists, move cursor up and clear those lines
            prev = getattr(self, '_prev_footer_lines', 0)
            if prev > 0:
                # move cursor up prev lines
                print(f'\x1b[{prev}A', end='')
            # clear and print new lines
            for ln in lines:
                # clear line then print
                print('\x1b[2K' + ln)

            # store count
            self._prev_footer_lines = len(lines)
        except Exception:
            print("(error reading recent messages)")
        finally:
            # restore cursor
            print('\x1b[?25h', end='')
            try:
                sys.stdout.flush()
            except Exception:
                pass

    def _read_numeric_input_with_cancel(self, max_len: int = 4) -> str | None:
        """Read numeric input char-by-char using msvcrt and allow LEFT arrow to cancel.

        Returns the numeric string entered, or None if canceled with LEFT arrow.
        Echoes typed characters to stdout and handles backspace.
        """
        if platform.system() != 'Windows':
            # Fallback to blocking input on non-Windows
            try:
                s = input().strip()
                return s if s.isdigit() else None
            except Exception:
                return None

        import msvcrt
        buf = []
        sys.stdout.write('')
        sys.stdout.flush()
        while True:
            if not msvcrt.kbhit():
                time.sleep(0.02)
                continue
            ch = msvcrt.getch()
            # Ctrl-C
            if ch == b'\x03':
                raise KeyboardInterrupt()
            # Enter/Return -> finish
            # Enter/Return should NOT finish input here; only RIGHT-arrow does.
            if ch in (b'\r', b'\n'):
                # ignore Enter
                continue
            # Special key (arrow/backspace): 0x00 or 0xe0 prefix
            if ch in (b'\x00', b'\xe0'):
                ch2 = msvcrt.getch()
                # LEFT arrow -> cancel
                if ch2 == b'K':
                    return None
                # RIGHT arrow -> finish input (acts as ENTER)
                if ch2 == b'M':
                    s = ''.join(buf).strip()
                    return s if s.isdigit() else None
                # ignore other arrows
                continue
            # Backspace
            if ch == b'\x08':
                if buf:
                    buf.pop()
                    # erase last char from console
                    sys.stdout.write('\b \b')
                    sys.stdout.flush()
                continue
            # Printable chars
            try:
                c = ch.decode()
            except Exception:
                continue
            if c.isdigit() and len(buf) < max_len:
                buf.append(c)
                sys.stdout.write(c)
                sys.stdout.flush()
            # ignore other chars

    # Main menu

    def main_menu(self):
        options = [
            "Power on / off",
            "Settings >",
            "Data >",
            "Help >",
        ]
        choice = self.menu_select("", options, allow_back=False)

        if choice == 0:
            self.menu_power()
        elif choice == 1:
            self.menu_settings()
        elif choice == 2:
            self.menu_data()
        elif choice == 3:
            self.menu_help()

    # Power

    def menu_power(self):
        self.clear()
        self.header("Power on / off")
        ok, msg = self.ctrl.toggle_power()
        print(msg)
        # Send til Arduino:
        if self.ctrl.power_on:
            self.ctrl.send_arduino("POWER ON")
        else:
            self.ctrl.send_arduino("POWER OFF")
        if not ok:
            print("\n[ERROR]")
        self.wait_key()

    # Settings

    def menu_settings(self):
        while True:
            options = [
                "Manual >",
                "Automatic >",
                "Restart system >",
                "Serial settings >",
            ]
            choice = self.menu_select("Settings", options, allow_back=True)

            if choice == -1:
                break
            elif choice == 0:
                self.menu_manual()
            elif choice == 1:
                self.menu_automatic()
            elif choice == 2:
                self.menu_restart()
            elif choice == 3:
                self.menu_serial_settings()

    def menu_serial_settings(self):
        options = [
            "Set COM port (type)",
            "Reconnect (try current)",
            "Close port",
        ]
        choice = self.menu_select("Serial settings", options, allow_back=True)

        if choice == -1:
            return

        if choice == 0:
            # Ask user for COM port number only (blank to cancel)
            self.clear()
            self.header("Set COM port")
            print("Enter COM port number (e.g. 9 for COM9), LEFT arrow cancels while typing:")
            # Read numeric input with ability to cancel using LEFT arrow
            portnum = self._read_numeric_input_with_cancel()
            if portnum is None:
                print("Cancelled.")
                self.wait_key()
                return
            port = f"COM{int(portnum)}"
            try:
                self.ctrl.set_port(port, BAUD)
                print(f"Set port to {port}")
            except Exception as e:
                print(f"Could not set port: {e}")
            self.wait_key()
            return

        if choice == 1:
            # Reconnect attempt
            self.clear()
            self.header("Reconnect")
            # re-set same port to force reopen
            try:
                self.ctrl.set_port(ARDUINO_PORT, BAUD)
                print("Reconnect attempted.")
            except Exception as e:
                print(f"Reconnect failed: {e}")
            self.wait_key()
            return

        if choice == 2:
            self.clear()
            self.header("Close port")
            self.ctrl.stop_reader()
            print("Serial port closed.")
            self.wait_key()
            return

    # Toggle control (used by SPACE in menus)
    def toggle_param(self, idx: int):
        """Toggle a controller display parameter by index mapping:
           0 -> raw, 1 -> telemetry, 2 -> sensors, 3 -> ack
        """
        try:
            if idx == 0:
                self.ctrl.show_raw = not self.ctrl.show_raw
                print(f"Show Raw -> {self.ctrl.show_raw}")
            elif idx == 1:
                self.ctrl.show_telemetry = not self.ctrl.show_telemetry
                print(f"Show Telemetry -> {self.ctrl.show_telemetry}")
            elif idx == 2:
                self.ctrl.show_sensors = not self.ctrl.show_sensors
                print(f"Show Sensors -> {self.ctrl.show_sensors}")
            elif idx == 3:
                self.ctrl.show_ack = not self.ctrl.show_ack
                print(f"Show ACK -> {self.ctrl.show_ack}")
            else:
                pass
        except Exception:
            pass

    def menu_manual(self):
        options = [
            "Low",
            "Medium",
            "High",
        ]
        choice = self.menu_select("Manual – choose light intensity", options, allow_back=True)

        if choice == -1:
            return

        mapping = {0: "low", 1: "medium", 2: "high"}
        level = mapping[choice]
        self.clear()
        self.header("Manual – choose light intensity")
        ok, msg = self.ctrl.set_manual_intensity(level)
        print(msg)
        if ok:
            if level == "low":
                self.ctrl.send_arduino("SET INTENSITY LOW")
            elif level == "medium":
                self.ctrl.send_arduino("SET INTENSITY MEDIUM")
            elif level == "high":
                self.ctrl.send_arduino("SET INTENSITY HIGH")
        self.wait_key()

    def menu_automatic(self):
        options = [
            "Yes",
            "No",
        ]
        choice = self.menu_select("Automatic", options, allow_back=True)

        if choice == -1:
            return

        self.clear()
        self.header("Automatic")
        if choice == 1:
            print("Cancelled.")
            self.wait_key()
            return

        ok, msg = self.ctrl.set_automatic()
        print(msg)
        if ok:
            self.ctrl.send_arduino("SET INTENSITY MEDIUM")
        self.wait_key()

    def menu_restart(self):
        options = [
            "Yes",
            "No",
        ]
        choice = self.menu_select("Restart system", options, allow_back=True)

        if choice == -1:
            return

        self.clear()
        self.header("Restart system")

        if choice == 1:
            print("Cancelled.")
            self.wait_key()
            return

        ok, msg = self.ctrl.restart()
        print(msg)
        self.wait_key()

    # Data

    def menu_data(self):
        def _render_data():
            self.clear()
            self.header("Data – Monitoring")
            data = self.ctrl.get_data()
            stats = self.ctrl.get_data_stats()

            if not data:
                print("There is no data to display.")
                return

            print(f"Current power: {stats['current_power']:.2f} kW")
            print(f"Hourly average: {stats['hourly_avg']:.2f} kW")
            print(f"24h — min: {stats['day_min']:.2f} kW  max: {stats['day_max']:.2f} kW  avg: {stats['day_avg']:.2f} kW")
            print(f"Total energy (last 24h approx): {stats['total_kwh']:.4f} kWh")
            print('\nRecent samples:')
            print("Time                 | Power (kW)")
            print("----------------------------------")
            for ts, val in data[-20:]:
                print(f"{ts} | {val:>6.2f}")

        # initial render
        _render_data()
        # Handle keys directly so SPACE can toggle header and cause a re-render
        while True:
            try:
                key = self.read_key()
            except KeyboardInterrupt:
                raise
            if key == 'LEFT':
                return
            if key == 'SPACE':
                try:
                    self.ctrl.show_status = not self.ctrl.show_status
                except Exception:
                    pass
                _render_data()
                continue
            # ignore other keys
            continue

    # Help

    def menu_help(self):
        while True:
            options = [
                "What is LSS? >",
                "Manual vs Automatic >",
                "Reset / Troubleshooting >",
            ]
            choice = self.menu_select("Help", options, allow_back=True)

            if choice == -1:
                break
            elif choice == 0:
                self.help_about()
            elif choice == 1:
                self.help_modes()
            elif choice == 2:
                self.help_reset()

    def help_about(self):
        self.clear()
        self.header("What is LSS?")
        print("LSS is a lighting control system that automatically adjusts light level,")
        print("shows power usage, and allows manual configuration.")
        self.wait_key()

    def help_modes(self):
        self.clear()
        self.header("Manual vs Automatic")
        print("MANUAL:")
        print("- You choose Low / Medium / High yourself.")
        print("- The system keeps the level until you change it.\n")
        print("AUTOMATIC:")
        print("- The system adjusts light level based on sensor data.")
        print("- Default setting is MEDIUM.")
        self.wait_key()

    def help_reset(self):
        self.clear()
        self.header("Reset / Troubleshooting")
        print("If the system shows an error or behaves strangely:")
        print("1. Try 'Restart system' in Settings.")
        print("2. Restart the program if the problem continues.")
        self.wait_key()

    # Run loop

    def run(self):
        while True:
            self.main_menu()


# ----------------- MAIN -----------------

if __name__ == "__main__":
    print("Starting LSS... (tryk pil op/ned og højre) — press 'q' or Ctrl+C to quit")
    app = LSSApp()
    try:
        app.run()
    except KeyboardInterrupt:
        print('\nReceived interrupt, shutting down...')
        try:
            app.ctrl.stop_reader()
        except Exception:
            pass
        try:
            app.ctrl.stop_data()
        except Exception:
            pass
        sys.exit(0)
