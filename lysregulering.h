#ifndef LYSREGULERING_H
#define LYSREGULERING_H

#include <Arduino.h>
#include "lyssensor.h"

class Lysregulering {
private:
    int pwmPin;          // PWM pin til LED/transistor
    Lyssensor& sensor;   // Reference til lysmåler
    int sensitivity;     // Lysfølsomhed (0–1023)

public:
    Lysregulering(int pwmPin, Lyssensor& sensor, int sensitivity = 500);
    void updateBrightness(); // Kaldes gentagne gange i loop()
};

#endif