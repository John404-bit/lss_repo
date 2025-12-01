# LSS - Light Sensing System

An intelligent LED lighting control system that automatically adjusts brightness based on ambient light and motion detection.

## Overview

LSS combines Arduino firmware with a Python GUI to create an adaptive lighting system. The system monitors ambient light levels via an LDR sensor and motion via a PIR sensor, then automatically adjusts LED brightness for optimal energy efficiency.

**Key Features:**
- Automatic brightness adjustment based on ambient light (375-975 lux range)
- Manual control modes (LOW/MEDIUM/HIGH) with motion detection
- Auto-off after 10 seconds without motion (all modes)
- Motion-aware recalibration in auto mode (2s with motion, 5s without)
- Real-time power monitoring and energy savings tracking
- Windows-based terminal GUI with live status updates
- CSV data logging with 30-day retention

## Project Structure

```
lss_repo-accepttest/
├── README.md                    # This file (full system overview)
├── USER_GUIDE.md               # End-user documentation
├── GUI/
│   ├── README.md               # Python GUI documentation
│   ├── lss_gui.py              # Main GUI application
│   ├── uart.py                 # Serial communication wrapper
│   └── lss_power_log.csv       # Data persistence file
└── lss/
    ├── README.md               # Arduino firmware documentation
    ├── platformio.ini          # PlatformIO configuration
    └── src/
        ├── main.cpp            # Main firmware (editable)
        ├── lys.cpp/.h          # LED control (DO NOT EDIT)
        ├── lyssensor.cpp/.h    # LDR sensor (DO NOT EDIT)
        ├── motion.cpp/.h       # PIR sensor (DO NOT EDIT)
        └── microcontroller.cpp/.h  # Hardware abstraction (DO NOT EDIT)
```

## Getting Started

### Prerequisites

**Hardware:**
- Arduino Mega 2560 (ATmega2560, 16MHz)
- LDR (Light Dependent Resistor) on analog pin A0
- PIR (Passive Infrared) motion sensor on analog pin A2
- 5mm LED connected to PWM pin 9
- USB cable for serial communication

**Software:**
- Python 3.x with `pyserial` library (required)
- PlatformIO (for Arduino development)
- Windows OS (GUI is Windows-focused)
- Optional: `psutil` for enhanced system information (not required)

### Quick Start

1. **Upload Arduino Firmware:**
   ```powershell
   cd lss
   platformio run --target upload
   ```

2. **Install Python dependencies (REQUIRED):**
   ```powershell
   pip install pyserial
   ```
   **Note:** The GUI terminal will NOT run without pyserial installed.

3. **Run Python GUI:**
   ```powershell
   cd GUI
   python lss_gui.py
   ```

4. **Initial Setup:**
   - If Arduino isn't auto-detected, go to Settings → Change COM port
   - Power ON the system from main menu (defaults to AUTO mode)
   - LED brightness adjusts automatically based on ambient light
   - LED turns off after 10 seconds without motion in all modes
   - Press SPACE in menus to toggle detailed status visibility

## System Architecture

### Arduino Firmware (`/LSS`)
- **Main Loop:** Reads sensors, processes commands, controls LED
- **Auto Mode:** Automatic brightness adjustment based on ambient light (recalibrates every 2s with motion, 5s without)
- **Manual Modes:** Fixed brightness levels (LOW/MEDIUM/HIGH) with motion detection
- **Auto LED Off:** LED turns off after 10 seconds without motion (all modes, system stays powered on)
- **Motion Detection:** Only active when system is powered on
- **PWM Control:** Inversely mapped to lux (375-975 range → 255-0 PWM)
- **Serial Protocol:** 9600 baud, newline-terminated commands
- **Memory:** ~8KB RAM, optimized for ATmega2560

### Python GUI (`/GUI`)
- **Architecture:** Background serial reader + terminal UI with live updates
- **Display:** Categorized telemetry (Events/Sensors/Other), power graphs
- **Data Logging:** Persistent CSV storage (30-day retention, 10s sampling)
- **Features:** Manual/auto modes, COM port switching, data viewing, system restart

## Usage

See [USER_GUIDE.md](USER_GUIDE.md) for detailed end-user instructions.

**Basic Commands:**
- `POWER ON` / `POWER OFF` - Control system power
- `AUTO` - Enable automatic brightness mode
- `SET INTENSITY LOW/MEDIUM/HIGH` - Manual brightness control
- `STATUS` - Request current sensor readings

## Development

### Modifying Firmware
**⚠️ IMPORTANT:** Only edit `main.cpp`. Do not modify other `.cpp/.h` files.

Customization options in `main.cpp`:
- Lux calibration range (currently 375-975)
- Recalibration intervals (currently 2s/5s)
- Motion detection sensitivity
- PWM mapping curve

### Modifying GUI
Edit files in `/GUI` directory:
- `lss_gui.py` - Main application logic and menus
- `uart.py` - Serial communication (auto-detection)

## Data & Monitoring

**Power Calculations:**
- LOW: 20mW (0.02W)
- MEDIUM: 60mW (0.06W)
- HIGH: 100mW (0.1W)

**Energy Savings:** Calculated against 100% brightness baseline (2.4 Wh/day)

**Cost Analysis:** Danish electricity rates (1.8 DKK/kWh)

## Troubleshooting

**Arduino not detected:**
1. Check USB connection
2. Use GUI → Settings → Serial settings → Set COM port
3. Verify Arduino shows up in Device Manager

**LED not responding:**
1. Ensure system is powered ON
2. Check sensor connections (A0 for LDR, A2 for PIR)
3. Verify LED connection to pin 9

**GUI freezing:**
- Press SPACE to toggle status display
- Check serial connection stability
- Restart GUI if needed

## Component Documentation

- **Full System:** This README
- **GUI Only:** [GUI/README.md](GUI/README.md)
- **Firmware Only:** [lss/README.md](lss/README.md)
- **User Guide:** [USER_GUIDE.md](USER_GUIDE.md)

## License

Educational project - Arduino University
