#include <Arduino.h>
#include "motion.h"
#include "lyssensor.h"
#include "lysregulering.h"



  MotionSensor sensor(A2);
int motionPin = A2;
unsigned long lastMotionTime = 0;
int lightPin = A0;
int ledPin =  // ? 
int PWMPin =  //?

  void setup(){
    pinMode(motionPin, INPUT);
    pinMode(ledPin, OUTPUT);

  
  }

void loop() {
  if(sensor.isMotionDetected() && ){ 
    lastMotionTime = millis(); // Update 
  }

  if(millis() - lastMotionTime < 2000){
      lysRegu.updateBrightness(); 
  }
  else {
    analogWrite(pwmPin, 0); 
  }

}
