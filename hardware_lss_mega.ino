// Pin-definitioner
#define LED_PIN 9        // Indbygget LED eller ekstern via pin 13
#define PIR_PIN A2         // Motion sensor input (digital pin 2)
#define LDR_PIN A0        // Lyssensor input (analog pin A0)

void setup() {
  Serial.begin(9600);            // Match Python baud i pc-koden!
  pinMode(LED_PIN, OUTPUT);
  pinMode(PIR_PIN, INPUT);
}

void loop() {
  // Modtag og håndter kommandoer over UART
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    if (cmd.equalsIgnoreCase("POWER ON")) {
      digitalWrite(LED_PIN, HIGH);
      Serial.println("Power is ON");
    } else if (cmd.equalsIgnoreCase("POWER OFF")) {
      digitalWrite(LED_PIN, LOW);
      Serial.println("Power is OFF");
    } else if (cmd.equalsIgnoreCase("SET INTENSITY LOW")) {
      analogWrite(LED_PIN, 64);   // Svag lysstyrke
      Serial.println("Intensity set LOW");
    } else if (cmd.equalsIgnoreCase("SET INTENSITY MEDIUM")) {
      analogWrite(LED_PIN, 128);  // Medium lysstyrke
      Serial.println("Intensity set MEDIUM");
    } else if (cmd.equalsIgnoreCase("SET INTENSITY HIGH")) {
      analogWrite(LED_PIN, 255);  // Kraftig lysstyrke
      Serial.println("Intensity set HIGH");
    } else {
      Serial.println("Unknown command");
    }
  }

  // Motion-sensor status (send kun når PIR er HIGH for at undgå spam)
  if (digitalRead(PIR_PIN) == HIGH) {
    Serial.println("Motion detected");
    delay(500); // Undgå gentagelser!
  }

  // Lys-sensor feedback (hver 2. sekund for overskuelig output)
  static unsigned long lastSend = 0;
  if (millis() - lastSend > 2000) {
    int ambient = analogRead(LDR_PIN);
    Serial.print("Ambient light: ");
    Serial.println(ambient);
    lastSend = millis();
  }
}
