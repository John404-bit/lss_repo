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
  delay(5000);

  Serial.println("=== Test: Taking a fixed number of readings ===");
}

void loop() {
  static int count = 0;

  if (count < NUM_READINGS) {
    controller.loop();  
    count++;

    Serial.print("Reading ");
    Serial.println(count);

    delay(5000);  // spacing between readings (optional)
  }
  else {
    // When finished
    Serial.println("=== DONE: Finished all readings ===");

    while (true) {
      // Stop the program permanently
    }
  }
}
