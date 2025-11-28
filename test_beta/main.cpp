#include <Arduino.h>
#include "microcontroller.h"

#define LUX_PIN A0       
#define MOTION_PIN A2    
#define PWM_PIN 9        

// Number of readings you want
#define NUM_READINGS 100   

Microcontroller controller(MOTION_PIN, PWM_PIN, LUX_PIN);

void setup() {
  Serial.begin(9600);
  delay(1000);

  // Initialize controller and report status
  controller.setup();
}

void loop() {
  // Run controller continuously (non-blocking internal timers)
  controller.loop();
  // small yield to let background tasks run
  delay(1);
}
