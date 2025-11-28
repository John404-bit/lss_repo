#include <Arduino.h>
#include "microcontroller.h"
#include "lyssensor.h"
#include "motion.h"
#include "lys.h"


 Microcontroller::Microcontroller(int motionPin, int PWMpin , int luxPin): 
 motionsensor(motionPin), 
 light(PWMpin),
 lyssensor(luxPin), 
 sensitivity(500),
 counter(5000),
 manualOverride(false)
 {}

// Initialization: check sensors and announce startup
void Microcontroller::setup() {
  // Brief delay to allow serial monitor to attach
  delay(100);
  Serial.println("INIT OK");

  // Check LDR (analog) reading
  int ldr = lyssensor.getLuxLevel();
  if (ldr >= 0 && ldr <= 1023) {
    Serial.print("SENSOR LDR OK: ");
    Serial.println(ldr);
  } else {
    Serial.println("SENSOR LDR FAIL");
  }

  // Check motion sensor (digital) by reading current state
  // Use MotionSensor API to determine current state
  Serial.print("SENSOR PIR STATE: ");
  Serial.println(motionsensor.isMotionDetected() ? "HIGH" : "LOW");

  // Ensure counters are reset
  resetCounter();
}

 //main loop

 void Microcontroller::loop() {
  // First, always check for incoming serial commands so GUI can control the device
  handleSerial();

  static unsigned long lastRecalibrationTime = 0;
unsigned long now = millis();

if (now - lastRecalibrationTime >= 5000) {
    lastRecalibrationTime = now;
    int rawLux = lyssensor.getLuxLevel();
    int lux = constrain(rawLux, 0, 1023);
    int targetPwm = constrain(map(lux, 0, sensitivity, 255, 0), 0, 255);
    light.regulateBrightness(targetPwm);
}

  // If manual override is enabled (set by GUI), skip motion-driven behavior
  if (manualOverride) {
    // Keep time accounting and return
    light.updateTimeOn();
    return;
  }

  // Motion-driven behavior
  if (motionsensor.isMotionDetected()){
    resetCounter();
    light.turnOn();
  }

  // If there is time left, regulate brightness, otherwise turn off
  if(getCounterRemaining() > 0) {
    int rawLux = lyssensor.getLuxLevel();
    int lux = constrain(rawLux, 0 , 1023);
    int targetPwm = constrain(map(lux, 0, sensitivity, 255, 0), 0, 255);
    light.regulateBrightness(targetPwm);

    Serial.print("Lux: ");
    Serial.print(lux);
    Serial.print("  TargetPWM: ");
    Serial.println(targetPwm);
  } else {
    light.turnOff();
  }

  light.updateTimeOn();
 }


// Read and handle incoming serial text commands
void Microcontroller::handleSerial() {
  if (!Serial) return;

  // Static buffer to accumulate incoming bytes between calls
  static char cmdBuf[64];
  static uint8_t idx = 0;

  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\r') continue;
    if (c == '\n' || idx >= sizeof(cmdBuf) - 1) {
      if (idx > 0) {
        cmdBuf[idx] = '\0';
        // Process command (case-insensitive by copying and uppercasing)
        char cmdUpper[64];
        for (uint8_t i = 0; i <= idx && i < sizeof(cmdUpper)-1; ++i) {
          char ch = cmdBuf[i];
          if (ch >= 'a' && ch <= 'z') ch = ch - 'a' + 'A';
          cmdUpper[i] = ch;
          if (cmdBuf[i] == '\0') { cmdUpper[i] = '\0'; break; }
        }
        cmdUpper[ idx < (sizeof(cmdUpper)-1) ? idx : (sizeof(cmdUpper)-1) ] = '\0';

        if (strncmp(cmdUpper, "POWER ON", 8) == 0) {
          manualOverride = true;
          light.manuelTurnOn(_MEDIUM);
          Serial.println("Power is ON");
        } else if (strncmp(cmdUpper, "POWER OFF", 9) == 0) {
          manualOverride = false;
          light.turnOff();
          Serial.println("Power is OFF");
        } else if (strncmp(cmdUpper, "SET INTENSITY LOW", 17) == 0) {
          manualOverride = true;
          light.manuelTurnOn(_LOW);
          Serial.println("Intensity set LOW");
        } else if (strncmp(cmdUpper, "SET INTENSITY MEDIUM", 20) == 0) {
          manualOverride = true;
          light.manuelTurnOn(_MEDIUM);
          Serial.println("Intensity set MEDIUM");
        } else if (strncmp(cmdUpper, "SET INTENSITY HIGH", 18) == 0) {
          manualOverride = true;
          light.manuelTurnOn(_HIGH);
          Serial.println("Intensity set HIGH");
        } else {
          Serial.println("Unknown command");
        }
      }
      idx = 0;
    } else {
      cmdBuf[idx++] = c;
    }
  }
}

void Microcontroller::setManualOverride(bool en) {
  manualOverride = en;
}

//reset timer for getCounterRemaining 
void Microcontroller::resetCounter(){
    lastMotionTime = millis();
    counterEnd = lastMotionTime + counter;
  }
  
unsigned long Microcontroller::getCounterRemaining() {
    unsigned long now = millis();
    if (now >= counterEnd) {
      return 0;
    }
    return counterEnd - now;
}


//Get time of light on (seconds)
int Microcontroller::getCounterOn() {
  return light.getTimeOn(); 
}
//Check if light is on 
bool Microcontroller::isLightOn() {
  return light.isOn();
}

// Manual brightness control - set light to fixed brightness level
void Microcontroller::manuelTurnOn(BrightnessLevel level) {
  light.manuelTurnOn(level);
}
