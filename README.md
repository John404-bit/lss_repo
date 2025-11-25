# README: Arduino Mega2560 – Python GUI Integration

## Project Overview
This system connects an **Arduino Mega2560** in hardware to a Python terminal GUI (lls_gui.py) running on your PC. The Python GUI sends commands to the Arduino via USB/COM (UART). The Arduino sketch listens for commands, controls a light (LED), and reads both a PIR motion sensor and an LDR light sensor.

## Relevant Pins
- **LED**: Digital pin **13** (can use onboard LED or connect external)
- **PIR Motion Sensor**: Digital pin **2**  
  - OUT → Arduino pin 2  
  - VCC → Arduino 5V  
  - GND → Arduino GND
- **LDR Light Sensor**: Analog pin **A0**  
  - One end to **A0**, the other to GND (plus pullup resistor between A0 and 5V; typical values 10kΩ–100kΩ)[4][5]

## Arduino Code (.ino)
The sketch file to use is named:  
**`hardware_lss_mega.ino`**

It does the following:
- Listens on UART (Serial) for commands:
    - `POWER ON`, `POWER OFF`, `SET INTENSITY LOW`, `SET INTENSITY MEDIUM`, `SET INTENSITY HIGH`
- Controls the LED based on received command (PWM for intensity)
- Reads PIR and LDR periodically and sends status/data back to PC

**See sketch for pin configuration and logic. Upload it to your Mega2560 before running the Python GUI.**

## Python GUI (lls_gui.py)
- User interacts via arrow keys and menu interface.
- Sends commands to Arduino on COM port (must match your PC settings, e.g. COM9).
- Receives status and sensor feedback from Arduino on the terminal.
- Important: If you see 4 errors like  
  `"tcgetattr" is not a known attribute of module "termios"`  
  or similar, **ignore them** – the program runs fine on Windows regardless.

### Typical Usage
1. Connect hardware: LED (13), PIR (2), LDR (A0) as described above.
2. Upload **hardware_lss_mega.ino** to Arduino Mega2560.
3. Run **lls_gui.py** from PC, ensure `ARDUINO_PORT = 'COM9'` or matching port.
4. Use menu to control power, light intensity, and monitor sensors.

## NOTES
- Only one program can use the COM port at a time. Before uploading .ino, close all serial programs (including the Python GUI).
- You may safely ignore “termios/tty” related errors on Windows.
- Pin definitions must match hardware wiring; double-check fritzing or breadboard layout if issues arise.