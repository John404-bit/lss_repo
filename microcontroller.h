#ifndef MICROCONTROLLER_H
#define MICROCONTROLLER_H
#include "lyssensor.h"
#include "motion.h"
#include "lys.h"

class Microcontroller {

    private:
    MotionSensor motionsensor;
    Lyssensor lyssensor;
    Light light;

    int lastLux = 0;
    bool lastMotionTime = false;
    int sensitivity;
    unsigned long counter;

    public:
    Microcontroller(int motionPin, int lightPin, int luxPin, int pwmPin);

    void setup();

    void update();

    void loop();

    void setLuxSensitivity(int sensitivity);

    void resetCounter();

    void getCounterremaining();

    int LastLux();
    bool isMotionDetected();
    bool isLightOn();

};

#endif