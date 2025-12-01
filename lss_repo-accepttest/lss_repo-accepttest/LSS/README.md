# LSS Firmware - Arduino Implementation

Arduino Mega 2560 firmware for the LSS (Light Sensing System) adaptive lighting controller.

## Overview

This firmware implements an intelligent LED brightness controller that responds to ambient light levels and motion detection. It communicates with a Python GUI via serial commands and automatically adjusts LED output using PWM.

## Hardware Configuration

### Microcontroller
- **Board:** Arduino Mega 2560
- **Chip:** ATmega2560
- **Clock:** 16 MHz
- **RAM:** 8 KB SRAM
- **Flash:** 256 KB

### Pin Assignments
- **A0:** LDR (Light Dependent Resistor) - Analog input
- **A2:** PIR (Passive Infrared) Motion Sensor - Analog input
- **Pin 9:** LED PWM Output (5mm LED, 20-100mW)
- **Serial:** USB (pins 0/1) - 9600 baud

### Sensors
- **LDR Range:** 375-975 lux (calibrated)
- **PIR Detection:** Digital HIGH on motion
- **PWM Range:** 0-255 (inversely mapped to lux)

## File Structure

```
lss/
├── platformio.ini          # PlatformIO project configuration
├── include/
│   └── README              # PlatformIO includes info
├── lib/
│   └── README              # PlatformIO libraries info
├── src/
│   ├── main.cpp            # ✏️ EDITABLE - Main firmware logic
│   ├── lys.cpp/.h          # ⚠️ DO NOT EDIT - LED control
│   ├── lyssensor.cpp/.h    # ⚠️ DO NOT EDIT - LDR sensor
│   ├── motion.cpp/.h       # ⚠️ DO NOT EDIT - PIR motion
│   └── microcontroller.cpp/.h  # ⚠️ DO NOT EDIT - Hardware abstraction
└── test/
    └── README              # PlatformIO testing info
```

## Important Development Rules

### ✏️ You Can Edit: `main.cpp`
This is the only file you should modify. It contains:
- Main loop logic
- Command parsing
- Mode switching (auto/manual)
- Calibration parameters
- Timing intervals

### ⚠️ DO NOT EDIT: Other `.cpp/.h` Files
These files are hardware abstraction layers:
- **lys.cpp/.h** - LED PWM control interface
- **lyssensor.cpp/.h** - LDR reading and lux conversion
- **motion.cpp/.h** - PIR motion detection
- **microcontroller.cpp/.h** - Pin configuration and initialization

**Why?** These are provided as black-box modules for the assignment. Modifying them may break hardware compatibility or violate project constraints.

## Building & Uploading

### Using PlatformIO

1. **Build firmware:**
   ```powershell
   cd lss
   platformio run
   ```

2. **Upload to Arduino:**
   ```powershell
   platformio run --target upload
   ```

3. **Monitor serial output:**
   ```powershell
   platformio device monitor
   ```

### Using Arduino IDE

1. Open `src/main.cpp` in Arduino IDE
2. Select **Tools → Board → Arduino Mega or Mega 2560**
3. Select correct COM port
4. Click **Upload**

## Serial Protocol

### Baud Rate
- **Speed:** 9600 baud
- **Format:** 8N1 (8 data bits, no parity, 1 stop bit)
- **Line Ending:** Newline (`\n`)

### Commands (Python → Arduino)

| Command | Description | Response |
|---------|-------------|----------|
| `POWER ON` | Enable system power | `Power is now ON` |
| `POWER OFF` | Disable system power | `Power is now OFF` |
| `AUTO` | Enable automatic mode | `Automatic mode enabled` |
| `SET INTENSITY LOW` | Manual brightness: LOW (20mW) | `Intensity set to LOW` |
| `SET INTENSITY MEDIUM` | Manual brightness: MEDIUM (60mW) | `Intensity set to MEDIUM` |
| `SET INTENSITY HIGH` | Manual brightness: HIGH (100mW) | `Intensity set to HIGH` |
| `STATUS` | Request current state | (Sends sensor readings) |

### Arduino → Python Messages

**Telemetry:**
- `Motion detected at HH:MM:SS`
- `Recalibrated: Lux = XXX, LED Brightness = YYY`

**Sensor Readings:**
- `Light sensor: Lux = XXX`
- `Motion sensor: HIGH/LOW`

**System Status:**
- `INIT: System ready`
- `Power is now ON/OFF`
- `Automatic mode enabled`
- `Intensity set to LOW/MEDIUM/HIGH`

## Firmware Behavior

### Power-On Sequence
1. System starts with `powerOn = false`
2. LED is OFF until `POWER ON` command received
3. Auto mode starts disabled (`autoMode = false`)
4. Upon power-on, auto mode is enabled by default
5. First ambient light reading taken
6. LED brightness set according to lux level

### Automatic Mode
When enabled:
- Reads ambient light every 2-5 seconds (motion-dependent)
- Maps lux inversely to PWM: `map(luxLevel, 375, 975, 255, 0)`
  - 375 lux → 255 PWM (brightest)
  - 975 lux → 0 PWM (dimmest)
- Checks for motion detection
- Prints recalibration messages (motion-aware)
- **Auto LED off:** Turns off LED after 10 seconds without motion (system stays powered on, LED reactivates on motion)

### Motion Detection
- **Method:** State-based (LOW → HIGH transition)
- **Anti-spam:** Only triggers on rising edge
- **Recalibration Impact:**
  - **With motion:** 2-second intervals (faster response)
  - **Without motion:** 5-second intervals (normal)
- **Auto LED Off:** LED turns off after 10 seconds without motion (AUTO mode only)
- **Timer Reset:** Motion detection resets the 10-second inactivity timer
- **LED Reactivation:** LED turns back on automatically when motion is detected
- **System State:** System remains powered on, only LED output is controlled
- **Message:** "Motion detected at HH:MM:SS"

### Manual Mode
When set:
- Disables automatic adjustments
- Sets fixed PWM values:
  - LOW: 51 PWM (~20% brightness)
  - MEDIUM: 153 PWM (~60% brightness)
  - HIGH: 255 PWM (100% brightness)
- Motion detection still monitored (affects auto mode timing if re-enabled)

### Power Off
- Sets LED to 0 PWM (completely off)
- Stops all automatic adjustments
- Maintains sensor readings for GUI display

## Customization Guide

All customizations should be made in `main.cpp`:

### 1. Adjust Lux Calibration Range

**Location:** Line ~100-110 in `main.cpp`
```cpp
int pwmValue = map(luxLevel, 375, 975, 255, 0);
```

**To Change:**
- Replace `375` with your minimum lux (dark environment)
- Replace `975` with your maximum lux (bright environment)
- Use Calibration Wizard in GUI to measure values

**Example:**
```cpp
int pwmValue = map(luxLevel, 300, 1000, 255, 0);  // Wider range
```

### 2. Modify Recalibration Intervals

**Location:** Line ~90-95 in `main.cpp`
```cpp
unsigned long recalInterval = motionDetectedSinceLastUpdate ? 2000 : 5000;
```

**To Change:**
- Replace `2000` (2 seconds) with desired interval when motion detected
- Replace `5000` (5 seconds) with desired interval without motion

**Recommendations:**
- With motion: 1000-3000 ms (1-3 seconds)
- Without motion: 3000-10000 ms (3-10 seconds)

**Example:**
```cpp
unsigned long recalInterval = motionDetectedSinceLastUpdate ? 1500 : 8000;
```

### 2b. Adjust Auto LED Off Timer

**Location:** Line ~13 in `main.cpp`
```cpp
const unsigned long AUTO_OFF_DELAY = 10000; // 10 seconds without motion
```

**To Change:**
- Replace `10000` (10 seconds) with desired delay in milliseconds
- Only applies in AUTO mode
- LED turns off after this delay, system stays powered on
- LED automatically reactivates on motion detection

**Recommendations:**
- Short delay: 5000-15000 ms (5-15 seconds) - for quick response
- Medium delay: 30000-60000 ms (30-60 seconds) - for normal use
- Long delay: 120000-300000 ms (2-5 minutes) - for infrequent areas

**Example:**
```cpp
const unsigned long AUTO_OFF_DELAY = 30000; // 30 seconds without motion
```

### 3. Change Manual Mode PWM Values

**Location:** Lines ~130-145 in `main.cpp`
```cpp
if (level == "low") {
    lys.setBrightness(51);      // ~20% brightness
} else if (level == "medium") {
    lys.setBrightness(153);     // ~60% brightness
} else if (level == "high") {
    lys.setBrightness(255);     // 100% brightness
}
```

**To Change:**
- Modify the PWM values (0-255 range)
- Lower values = dimmer LED
- Higher values = brighter LED

### 4. Adjust Motion Detection Sensitivity

**Hardware-level** - Cannot be changed in firmware for PIR sensors.

**Software-level** - Motion detection uses LOW→HIGH state changes. The logic is optimized and shouldn't need changes, but if you want to modify:

**Location:** Line ~70-80 in `main.cpp`
```cpp
bool motionDetectedNow = (motionState == HIGH && lastMotionState == LOW);
```

This ensures motion only triggers once per detection event.

## Memory Optimization

The firmware is optimized for 8KB SRAM:
- Minimal String usage (use C strings where possible)
- No dynamic memory allocation in loops
- Fixed-size buffers for command parsing
- Serial output is immediate (no buffering)

**Current Usage:**
- Global variables: ~200 bytes
- Stack (estimated): ~500 bytes
- Available for dynamic: ~7.3 KB

## Timing & Performance

### Loop Frequency
- Main loop runs continuously (no delays in loop)
- Timing controlled by `millis()` checks (non-blocking)
- Typical loop iteration: <1ms

### Recalibration Timing
- **Auto mode with motion:** Every 2 seconds
- **Auto mode without motion:** Every 5 seconds
- **Manual mode:** No recalibration

### Command Response Time
- Serial commands processed immediately
- Response sent within 10ms typically

## Debugging

### Enable Debug Output
Add to top of `main.cpp`:
```cpp
#define DEBUG_MODE 1
```

Then add debug prints:
```cpp
#ifdef DEBUG_MODE
  Serial.print("DEBUG: luxLevel = ");
  Serial.println(luxLevel);
#endif
```

### Monitor Serial Output
```powershell
platformio device monitor
```

Or use Arduino IDE Serial Monitor (9600 baud).

### Common Issues

**LED not changing brightness:**
1. Check `powerOn` flag is true
2. Verify auto mode is enabled or manual intensity set
3. Check LDR connection (pin A0)
4. Verify PWM pin 9 connection

**Motion not detected:**
1. Check PIR sensor power (5V)
2. Verify pin A2 connection
3. Check PIR sensor has warmed up (30-60 seconds)
4. Ensure `motionDetectedSinceLastUpdate` logic is working

**Serial commands not working:**
1. Verify baud rate is 9600
2. Check command strings match exactly (case-sensitive)
3. Ensure newline termination (`\n`)
4. Check serial buffer isn't full

## Technical Specifications

### LED Control
- **Type:** 5mm LED
- **Power Range:** 20-100 mW (0.02-0.1 W)
- **PWM Frequency:** ~490 Hz (default Arduino PWM)
- **Resolution:** 8-bit (0-255)

### LDR Sensor
- **Type:** Photoresistor (analog)
- **Range:** 375-975 lux (calibrated for indoor use)
- **Read Time:** ~100 μs (analogRead)
- **Voltage Divider:** Internal to sensor module

### PIR Sensor
- **Type:** Passive Infrared
- **Detection Range:** ~7 meters (typical)
- **Angle:** ~120° cone
- **Output:** Digital (HIGH/LOW via analog pin)
- **Warm-up Time:** 30-60 seconds after power-on

## Power Consumption

**Arduino Board:** ~50 mA (via USB)

**LED Power (controlled):**
- LOW: 20 mW
- MEDIUM: 60 mW  
- HIGH: 100 mW

**Total System:** ~0.25-0.35 W (Arduino + LED at max)

## Code Quality Guidelines

When editing `main.cpp`:

1. **Comments:** Explain complex logic, especially timing calculations
2. **Constants:** Use `const` for magic numbers
3. **Naming:** Use descriptive variable names
4. **Memory:** Avoid String class in loops (use char arrays)
5. **Delays:** Never use `delay()` (use `millis()` instead)
6. **Serial:** Keep output concise (limited bandwidth)

## Version Control

When modifying firmware:
1. Comment your changes with date and description
2. Test thoroughly before committing
3. Document any changed behaviors in this README
4. Update calibration values in GUI/README.md if changed

## Testing Checklist

Before finalizing changes:
- [ ] Firmware compiles without errors
- [ ] Uploads successfully to Arduino Mega 2560
- [ ] Power ON/OFF commands work
- [ ] Auto mode adjusts brightness with light changes
- [ ] Manual modes (LOW/MEDIUM/HIGH) set correct brightness
- [ ] Motion detection triggers recalibration
- [ ] Serial communication with GUI functions
- [ ] No memory leaks (check free RAM)
- [ ] LED brightness inversely matches ambient light

## Known Limitations

1. **Single LED:** Firmware controls one LED only
2. **Fixed Pins:** Hardware pins cannot be changed (abstraction layer)
3. **No EEPROM:** Settings don't persist across power cycles
4. **Limited RAM:** 8KB constrains buffer sizes
5. **PIR Sensitivity:** Hardware-dependent, cannot be adjusted in software

## Future Improvements

Potential enhancements (within `main.cpp` constraints):
- Smooth LED transitions (PWM fading)
- Configurable lux thresholds via serial commands
- Time-of-day scheduling (requires RTC)
- Power usage reporting (calculate from PWM values)
- Multiple brightness profiles

## Support

For questions about:
- **Hardware setup:** See main project README
- **GUI integration:** See GUI/README.md  
- **Compilation errors:** Check PlatformIO installation
- **Behavioral issues:** Review main.cpp logic and serial output

## See Also

- [Main Project README](../README.md) - Full system documentation
- [Python GUI README](../GUI/README.md) - Interface documentation  
- [USER_GUIDE.md](../USER_GUIDE.md) - End-user instructions
