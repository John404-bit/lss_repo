Acceptance test runbook for LSS (Lighting Control System)

Overview
--------
This document describes manual acceptance test steps for the system based on the supplied acceptance test specification. It assumes you have:
- Arduino Mega2560 with firmware uploaded (either integrated `main.cpp`/`microcontroller` firmware or `uart2.cpp` command-sketch).
- PC running the Python terminal GUI `src/lss_gui.py` and Python 3 with `pyserial` installed.
- COM port for Arduino (e.g. `COM9` on Windows).

Quick start
-----------
1. Upload firmware to Arduino using PlatformIO / Arduino IDE.
2. Close PlatformIO Serial Monitor if open (GUI needs the port).
3. Start GUI:

```powershell
python .\src\lss_gui.py
```

4. In GUI: Settings -> Serial settings -> Set COM port (eg `COM9`) -> Reconnect.

Expected serial messages
------------------------
- On start (integrated firmware):
  - `INIT OK`
  - `SENSOR LDR OK: <value>` or `SENSOR LDR FAIL`
  - `SENSOR PIR STATE: HIGH|LOW`
- Periodic updates: `Ambient light: <value>` or `Lux: <value>`
- Motion events: `Motion detected`
- Command acknowledgements: `Power is ON`, `Power is OFF`, `Intensity set LOW` etc.

Acceptance Test Cases (how to record results)
---------------------------------------------
For each Use Case (UC1..UC6) perform the listed steps and fill out the table (Expected / Actual / OK/FAIL).

UC1 - Setup of LSS
- Preconditions: Arduino powered and GUI open.
- Steps:
  1. Start GUI (already running).
  2. Verify GUI header shows INIT: OK and sensor statuses after connect.
  3. Verify Arduino sent sensor readings (`SENSOR LDR ...` and `SENSOR PIR ...`).
  4. Verify Arduino sends initial light measurement or ambient value.
  5. Verify motion sensor responds (trigger motion), check GUI prints `Motion detected`.
  6. Verify light activates and adjusts when motion is detected (watch the hardware or PWM reading).
  7. Verify timer turns light off after no motion.

UC2 - Manual adjustment
- Steps:
  1. GUI -> Settings -> Manual -> choose Low/Medium/High.
  2. Verify GUI sends `SET INTENSITY ...` and Arduino replies `Intensity set ...`.
  3. Verify hardware light brightness changes accordingly.

UC3 - Automatic adjustment
- Steps:
  1. GUI -> Settings -> Automatic -> confirm.
  2. Verify Arduino receives command (or GUI sets automatic mode) and returns acknowledgement.
  3. Verify system resumes automatic regulation based on LDR and motion.

UC4 - Monitoring
- Steps:
  1. GUI -> Data.
  2. Verify GUI requests data and Arduino provides values or GUI displays last stored values.

UC5 - Restart
- Steps:
  1. GUI -> Settings -> Restart system.
  2. Verify Arduino and GUI reinitialize and send `INIT OK` again.

UC6 - Help
- Steps:
  1. GUI -> Help -> open help pages and verify content is shown.

Non-functional tests
--------------------
- Usability: ensure header shows status and most users can perform UC1/UC2/UC4.
- Reliability: test system for an hour; unplug/replug a sensor and verify system recovers.
- Performance: verify light responds to motion in expected time (measure delay).

Filling the form
----------------
For each step write Observed Result and mark OK/FAIL. Save the completed document alongside the project as `ACCEPTANCE_RESULT.md`.

Notes for developers
--------------------
- If you use `uart2.cpp` for quick tests, expect similar messages but behavior will differ from fully integrated `microcontroller` firmware.
- For production, prefer integrated microcontroller firmware with serial parsing in `Microcontroller::handleSerial()`.

Contact
-------
If anything is unclear, update this runbook and the firmware/GUI accordingly.
