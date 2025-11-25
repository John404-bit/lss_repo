import os
import platform
import time
import sys
import serial

ARDUINO_PORT = 'COM9'
BAUD = 9600
ser = serial.Serial(ARDUINO_PORT, BAUD, timeout=1)

class LLSController:
    """Simulated microcontroller + sensors """

    def send_arduino(self, cmd):
        ser.write((cmd + '\n').encode())
        # Vent kort og læs evt. svar
        import time
        time.sleep(0.3)
        if ser.in_waiting:
            response = ser.readline().decode().strip()
            print(f"[Arduino]: {response}")
            # Du kan også vise svaret i GUI-bund eller statusområde

    def __init__(self):
        self.initialised = False
        self.power_on = False
        self.mode = "auto"
        self.intensity = "medium"
        self.sensors_ok = True
        self.data_log = []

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

        base = {"low": 5, "medium": 10, "high": 15}[self.intensity]
        value = base  # ingen random-simulering
        ts = time.strftime("%H:%M:%S")
        self.data_log.append((ts, value))

        if len(self.data_log) > 20:
            self.data_log = self.data_log[-20:]

    def get_data(self):
        self.generate_data_if_running()
        return list(self.data_log)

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
        if not self.initialised:
            status = "Not initialized"
        elif not self.power_on:
            status = "Powered off"
        else:
            status = "Powered on"

        mode = "AUTO" if self.mode == "auto" else "MANUAL"
        sensor_status = "OK" if self.sensors_ok else "ERROR"

        return (
            f"Status: {status} | Mode: {mode} | "
            f"Intensity: {self.intensity.upper()} | Sensors: {sensor_status}"
        )


# ----------------- GUI APP -----------------

class LSSApp:
    def __init__(self):
        self.ctrl = LLSController()

    # Terminal helpers

    def clear(self):
        if platform.system() == "Windows":
            os.system("cls")
        else:
            os.system("clear")

    def header(self, title):
        print("GUI - LSS Lighting Control System")
        if title:
            print(title)
        print("+--------------------------------------+\n")
        print(self.ctrl.status_text())
        print("----------------------------------------\n")

    # Key reading (arrow keys)

    def read_key(self):
        """
        Returns one of: 'UP', 'DOWN', 'LEFT', 'RIGHT', 'OTHER'
        Cross-platform (Windows + Linux/mac).
        """
        if platform.system() == "Windows":
            import msvcrt
            while True:
                ch = msvcrt.getch()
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
                    return "OTHER"
        else:
            import termios
            import tty

            fd = sys.stdin.fileno()
            old_settings = termios.tcgetattr(fd)
            try:
                tty.setraw(fd)
                ch = sys.stdin.read(1)
                if ch == "\x1b":  # escape sequence
                    rest = sys.stdin.read(2)  # e.g. "[A", "[B", "[C", "[D"
                    seq = ch + rest
                    if seq == "\x1b[A":
                        return "UP"
                    elif seq == "\x1b[B":
                        return "DOWN"
                    elif seq == "\x1b[D":
                        return "LEFT"
                    elif seq == "\x1b[C":
                        return "RIGHT"
                    else:
                        return "OTHER"
                else:
                    return "OTHER"
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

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
        while True:
            self.clear()
            self.header(title)

            # Menu options
            for i, label in enumerate(options):
                marker = "-->" if i == index else "  "
                print(f"{marker} {label}")

            # lidt luft og så "bund-bar" under menuen
            print("\n\n")
            print("[↑/↓] Navigate    [→] Enter    [←] Back")

            # Read key
            key = self.read_key()
            if key == "UP":
                index = (index - 1) % len(options)
            elif key == "DOWN":
                index = (index + 1) % len(options)
            elif key == "LEFT" and allow_back:
                return -1
            elif key == "RIGHT":
                return index
            # OTHER ignored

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
        self.clear()
        self.header("Data – Monitoring")
        data = self.ctrl.get_data()

        if not data:
            print("There is no data to display.")
            self.wait_key()
            return

        print("Time      | Power (kW)")
        print("-----------------------")
        for ts, val in data:
            print(f"{ts} | {val:>3}")

        avg = sum(v for _, v in data) / len(data)
        print(f"\nAverage usage: {avg:.1f} kW")

        self.wait_key()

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
    print("Starting LSS... (tryk pil op/ned og højre)")
    app = LSSApp()
    app.run()
