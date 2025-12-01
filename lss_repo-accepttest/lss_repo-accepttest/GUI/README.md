# LSS GUI - Python Terminal Interface

Windows-focused terminal GUI for the LSS (Light Sensing System) lighting controller.

## Overview

This GUI provides a user-friendly interface to control and monitor the Arduino-based LSS lighting system. It features real-time telemetry, power monitoring, data visualization, and persistent data logging.

## Files

- **lss_gui.py** - Main application with terminal UI and menus
- **uart.py** - Serial communication wrapper with auto-detection
- **lss_power_log.csv** - Persistent power data storage (generated at runtime)

## Requirements

### Python Dependencies

**⚠️ REQUIRED (GUI will NOT run without this):**
```bash
pip install pyserial
```
You MUST install `pyserial` before running the GUI terminal. Without it, you'll get an import error.

**Optional (for enhanced features):**
```bash
pip install colorama  # Colored terminal output
pip install psutil    # Detailed system info in System Information menu
```

**Note:** The GUI works fully without optional packages. Missing packages will show friendly messages instead of features.

### Hardware Requirements
- Arduino Mega 2560 connected via USB
- Windows OS (GUI uses `msvcrt` for keyboard input)

## Installation & Setup

1. **Navigate to GUI directory:**
   ```powershell
   cd GUI
   ```

2. **Install required dependencies (MUST DO THIS FIRST):**
   ```powershell
   pip install pyserial
   ```
   **⚠️ CRITICAL:** The GUI terminal will not start without `pyserial`. This is mandatory!

3. **(Optional) Install enhanced features:**
   ```powershell
   pip install psutil colorama
   ```
   Skip this if you want minimal installation. GUI works without these.

4. **Run the application:**
   ```powershell
   python lss_gui.py
   ```

4. **First-time setup:**
   - If Arduino isn't auto-detected, go to Settings → Serial settings
   - Select "Set COM port (type)" and enter your COM port number
   - Power ON the system from the main menu

## Features

### Core Functionality
- **Power Control:** ON/OFF system power management
- **Auto Mode:** Automatic brightness based on ambient light
- **Manual Mode:** Direct control (LOW/MEDIUM/HIGH)
- **Brightness Lock:** Prevent accidental brightness changes

### Monitoring & Data
- **Real-time Status:** Power, mode, intensity, sensor readings
- **Telemetry Display:** Categorized messages (Events/Sensors/Other)
- **Power Graphs:** Text-based hourly power usage visualization
- **Data Export:** CSV and JSON export options
- **Energy Savings:** Cost analysis in DKK (1.8 DKK/kWh)

### Advanced Features
- **System Information:** Uptime, versions, connection status
- **Alert System:** Disconnect alerts, savings milestones
- **Data Retention:** 30-day automatic data cleanup
- **Calibration Wizard:** Guided lux sensor calibration
- **Motion Sensitivity:** Configuration guidance

## GUI Navigation

### Keyboard Controls
- **Arrow Keys (↑/↓):** Navigate menus
- **ENTER:** Select menu option
- **LEFT ARROW (←):** Go back
- **SPACE:** Toggle status bar visibility
- **ESC / q:** Quit (from main menu)

### Main Menu Structure
```
Main Menu
├── Settings >
│   ├── Manual > (LOW/MEDIUM/HIGH + Brightness Lock)
│   ├── Automatic >
│   ├── Calibration Wizard >
│   ├── Motion Sensitivity >
│   ├── Restart System
│   └── Serial settings >
├── Data >
│   ├── View Monitoring Data
│   ├── View Power Graphs
│   └── Export Data >
│       ├── Export as CSV (custom location)
│       ├── Export as JSON
│       └── Clear old data (keep last 7 days)
├── System Info >
└── Help >
```

## Status Bar

Toggle with **SPACE** to show/hide detailed status:

**Power Status Line:**
- Power: ON/OFF
- Mode: AUTO/MANUAL
- Intensity: LOW/MEDIUM/HIGH/AUTO
- Arduino: CONNECTED/DISCONNECTED

**Message Categories (when visible):**
- **Events:** Motion detection, recalibration events
- **Sensors:** LDR readings, lux values
- **Other:** LED brightness updates, system messages

## Data Persistence

### CSV Data Logging
- **File:** `lss_power_log.csv`
- **Format:** `timestamp, power_watts`
- **Retention:** 30 days (automatic cleanup)
- **Sample Rate:** Every 10 seconds
- **Location:** Same directory as `lss_gui.py`

### Export Options
1. **CSV Export:** Copy to custom location
2. **JSON Export:** Includes metadata (GUI version, sample count, timestamps)
3. **Data Clearing:** Remove samples older than 7 days

## Power Calculations

### LED Power Levels
- **LOW:** 20 mW (0.02 W)
- **MEDIUM:** 60 mW (0.06 W)
- **HIGH:** 100 mW (0.1 W)
- **OFF:** 0 W

### Statistics Displayed
- Current power consumption
- Last hour average
- Last 24h min/max/average
- Total energy consumption (Wh)
- Energy savings vs 100% brightness baseline
- Cost savings in DKK (@ 1.8 DKK/kWh)

## Serial Communication

### Auto-Detection
The GUI automatically scans for Arduino Mega 2560 devices by:
- Checking device descriptions for "arduino"
- Matching USB VID:PID (2341, 2a03)
- Fallback to "USB Serial Device" generic match

### Manual Configuration
If auto-detection fails:
1. Open Device Manager (Windows)
2. Find Arduino under "Ports (COM & LPT)"
3. Note the COM port number (e.g., COM5)
4. In GUI: Settings → Serial settings → Set COM port
5. Enter just the number (e.g., `5`)

### Serial Protocol
- **Baud Rate:** 9600
- **Format:** Newline-terminated ASCII
- **Timeout:** 0.5 seconds
- **Commands:** See main README for command list

## Background Threads

The GUI runs three background threads:

1. **Serial Reader Thread:** Continuously reads from Arduino, categorizes messages
2. **Data Logger Thread:** Samples power every 10 seconds, saves to CSV
3. **Main UI Thread:** Handles keyboard input, renders display

All threads are daemon threads and terminate when GUI exits.

## Troubleshooting

### GUI won't start
- **Error:** `No module named 'serial'`
  - **Fix:** `pip install pyserial` (required)
- **Error:** COM port access denied
  - **Fix:** Close other programs using the serial port (Arduino IDE, PlatformIO Monitor)
- **Message:** "(Install 'psutil' for detailed system info)"
  - **Not an error:** This is optional. GUI works fine without it. Install only if you want detailed CPU/RAM info in System Information menu.

### Display Issues
- **Flickering:** Press SPACE to toggle status bar off
- **Colors not working:** Install colorama: `pip install colorama`
- **Garbled text:** Ensure Windows Terminal or PowerShell (not old cmd.exe)

### Data Problems
- **No data displayed:** System must be powered ON and running
- **CSV file missing:** Will be created automatically on first power-on
- **Old data not clearing:** Use Data → Export Data → Clear old data

### Connection Issues
- **"No connection to Arduino":**
  1. Check USB cable connection
  2. Verify Arduino is powered
  3. Settings → Serial settings → Reconnect
  4. If still failing, manually set COM port
- **"Arduino disconnected" alert:**
  - Check physical connection
  - Verify Arduino hasn't reset
  - Try reconnecting from serial settings

## Code Structure

### LSSController Class
Main model class managing:
- Serial communication (`uart` attribute)
- System state (`power_on`, `mode`, `intensity`)
- Message queues (telemetry, sensors, other)
- Data logging (`data_log` list, CSV persistence)
- Background threads (reader, data sampler)
- Alert tracking

### LSSApp Class
Terminal UI application:
- Menu system with navigation
- Keyboard input handling
- Header/status rendering
- All menu methods (`menu_*`, `submenu_*`)
- Helper methods (clear, wait_key, etc.)

### Key Methods
- `init_system()` - Initialize and power on
- `toggle_power()` - Power on/off control
- `set_manual_intensity(level)` - Set brightness
- `set_automatic()` - Enable auto mode
- `get_data()` - Retrieve logged data
- `get_data_stats()` - Calculate statistics
- `send_arduino(cmd)` - Send serial command

## Customization

### Changing Power Values
Edit `LSSController.get_data_stats()`:
```python
mapping = {"low": 0.02, "medium": 0.06, "high": 0.1, "auto": 0.06}
```

### Adjusting Data Sample Rate
Edit `LSSController._data_loop()`:
```python
time.sleep(10)  # Change 10 to desired seconds
```

### Modifying Data Retention
Edit `LSSController._data_loop()`:
```python
cutoff = datetime.now() - timedelta(days=30)  # Change 30 to desired days
```

### Changing Electricity Rate
Search for `1.8` in code and replace with your rate (in currency per kWh).

## Known Limitations

1. **Windows Only:** Uses `msvcrt` for keyboard input (no Linux/Mac support)
2. **No Color on Old Terminals:** ANSI colors require modern terminal
3. **Single Arduino:** Cannot control multiple devices simultaneously
4. **CSV Only:** Historical data format is CSV (JSON export is snapshot only)
5. **No Remote Access:** Must run locally with USB connection

## Development Notes

### Threading Considerations
- All background threads are daemon threads
- Use `reader_stop` and `data_stop` events for graceful shutdown
- Message queues are thread-safe (`queue.Queue`, `deque`)

### Serial State Management
- Controller handles reconnection automatically
- `sensors_ok` flag tracks connection state
- Disconnect messages are rate-limited (1 per minute)

### Display Updates
- Status bar toggles with SPACE key
- Conditional re-rendering reduces flicker
- 0.5-second timeout keeps display responsive

## Version History

**v1.0.0** (Current)
- Initial release with full feature set
- System info menu
- Export options (CSV/JSON)
- Brightness lock
- Power graphs
- Alert system
- Calibration wizard
- Motion sensitivity guidance

## Support

For issues, questions, or contributions, refer to the main project README.

## See Also

- [Main Project README](../README.md) - Full system overview
- [Arduino Firmware README](../LSS/README.md) - Firmware documentation
- [USER_GUIDE.md](../USER_GUIDE.md) - End-user guide
