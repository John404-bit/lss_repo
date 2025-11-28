"""Run the LSSApp using FakeUART so you can test GUI logic without hardware.

Usage:
  python src/fake_test_runner.py

This script creates the TUI app, replaces its UART with FakeUART,
and starts the app. The FakeUART emits INIT and periodic SENSOR/Ambient/Motion messages
and replies to simple commands.
"""
import sys

from lss_gui import LSSApp
from fake_uart import FakeUART


def main():
    app = LSSApp(open_serial=False)

    # Stop any real reader and replace with fake UART
    try:
        app.ctrl.stop_reader()
    except Exception:
        pass

    fake = FakeUART()
    app.ctrl.uart = fake
    app.ctrl.sensors_ok = True

    # Start reader (it will use the FakeUART.read_line() method)
    app.ctrl.start_reader()

    print('Starting LSSApp with FakeUART (no hardware required).')
    try:
        app.run()
    except KeyboardInterrupt:
        # Clean shutdown when user presses Ctrl+C
        print('\nReceived interrupt, shutting down...')
    finally:
        try:
            app.ctrl.stop_reader()
        except Exception:
            pass
        try:
            app.ctrl.stop_data()
        except Exception:
            pass
        sys.exit(0)


if __name__ == '__main__':
    main()
