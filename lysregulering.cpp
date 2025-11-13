#include "lysregulering.h"

Lysregulering::Lysregulering(int pwmPin, Lyssensor& sensor, int sensitivity)
    : pwmPin(pwmPin), sensor(sensor), sensitivity(sensitivity) {
    pinMode(pwmPin, OUTPUT);
}

void Lysregulering::updateBrightness() {
    int luxLevel = sensor.getLuxLevel();
    int lux = constrain(map(luxLevel, 0, 1023, 255, 0), 0, 255);  // Inverter: mere lys = lavere PWM

    analogWrite(pwmPin, lux);

    Serial.print("Lux: ");
    Serial.print(luxLevel);
    Serial.print("  PWM: ");
    Serial.println(lux);
}