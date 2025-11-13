#include <Arduino.h>
#include "microcontroller.h"
#include "lysregulering.h"
#include "lyssensor.h"
#include "motion.h"
#include "lys.h"

 Microcontroller::Microcontroller(int motionPin, int lightPin, int luxPin, int pwmPin): 
 light(lightPin), 
 motionsensor(motionPin), 
 lyssensor(luxPin),
 sensitivity(500),
 counter(30000)
 {}

 //main loop

 void Microcontroller::loop() {
  //check for bevægelse
  if(motionsensor.isMotionDetected()){
    resetCounter();
  }

void resetCounter(){
    counterEnd = millis() + counter;
  }
  
  unsigned long Microcontroller::getCounterremaining() const {
    unsigned long lastMotiontime = millis();
    if (lastMotiontime >= counterEnd) {
      return 0;
  }

  
 }

}



 
