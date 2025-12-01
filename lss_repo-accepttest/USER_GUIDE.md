# LSS User Guide

## Quick Start

1. **Upload firmware**: `cd lss && pio run --target upload`
2. **Run GUI**: `python GUI/lss_gui.py`
3. **Power on**: Select "Power on / off" from menu
4. **System starts in AUTO mode automatically**

## Features

### Automatic Mode (Default)
- LED brightness adjusts based on ambient light every 5 seconds
- Calibrated for 375-975 lux range
- **375 lux (dark)** → LED at 100% brightness
- **975 lux (bright)** → LED at 0% brightness
- Recalibrates when motion is detected

### Manual Mode
- **Low**: 33% brightness (20 mW)
- **Medium**: 66% brightness (60 mW)  
- **High**: 100% brightness (100 mW)
- **Motion Detection**: LED turns on when motion detected, off after 10 seconds
- **Difference from Auto**: Fixed brightness level (no light-based adjustment)

### Energy Savings
The system calculates how much energy you save vs. running at 100% brightness 24/7:
- **Baseline**: 100 mW × 24h = 2.4 Wh per day
- **Savings**: Shown in Data menu
- **Cost**: Based on 1.8 DKK/kWh (Danish electricity rate)

**Example**: If auto mode averages 60 mW:
- Daily usage: 1.44 Wh
- Daily savings: 0.96 Wh (40% reduction)
- Cost savings: ~0.0017 DKK/day or 0.62 DKK/year

## GUI Navigation

- **↑/↓**: Navigate menu
- **→**: Select/Enter
- **←**: Back
- **SPACE**: Toggle status details
- **Q**: Quit

## Data Monitoring

View in Data menu:
- Current power consumption
- Last hour average
- 24-hour min/max/average
- Energy savings vs. 100% brightness
- Cost savings in DKK

## Data Persistence

- Power data saved to `lss_power_log.csv`
- Survives GUI restarts and crashes
- 30-day automatic retention
- Sample every 10 seconds when powered on

## Hardware Setup

```
Arduino Mega 2560
├── Pin A0: Light Sensor (LDR)
├── Pin A2: Motion Sensor (PIR)
└── Pin 9:  LED (PWM output)
```

## Troubleshooting

**Arduino not detected?**
- Check USB connection
- Verify in Device Manager
- Try Settings → Change COM port

**LED not responding?**
- Ensure system is powered on
- Check sensor connections (LDR on A0, PIR on A2, LED on pin 9)
- Try Settings → Restart System

**LED turns off unexpectedly?**
- This is normal - LED auto-off after 10 seconds without motion
- System stays on, LED turns back on when motion detected

**Data not saving?**
- Check file permissions in GUI folder
- Verify disk space available

## Serial Commands (for debugging)

- `POWER ON` - Enable auto mode
- `POWER OFF` - Turn off LED
- `AUTO` - Enable auto mode (requires power on)
- `SET INTENSITY LOW/MEDIUM/HIGH` - Manual control
