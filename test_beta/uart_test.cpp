// Pin-definitioner
#define LED_PIN 9        // Indbygget LED eller ekstern via pin 13
#define PIR_PIN A2         // Motion sensor input (digital pin 2)
#define LDR_PIN A0        // Lyssensor input (analog pin A0)

// Non-blocking command parser + periodic reporters
void setup() {
  Serial.begin(9600);            // Match Python baud i pc-koden!
  pinMode(LED_PIN, OUTPUT);
  pinMode(PIR_PIN, INPUT);
}

void loop() {
  static char cmdBuf[64];
  static uint8_t idx = 0;
  // Read incoming bytes non-blocking
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\r') continue;
    if (c == '\n' || idx >= sizeof(cmdBuf) - 1) {
      if (idx > 0) {
        cmdBuf[idx] = '\0';
        // create upper-case copy for case-insensitive compare
        char up[64];
        for (uint8_t i = 0; i <= idx && i < sizeof(up)-1; ++i) {
          char ch = cmdBuf[i];
          if (ch >= 'a' && ch <= 'z') ch = ch - 'a' + 'A';
          up[i] = ch;
          if (cmdBuf[i] == '\0') { up[i] = '\0'; break; }
        }
        up[ idx < (sizeof(up)-1) ? idx : (sizeof(up)-1) ] = '\0';

        if (strncmp(up, "POWER ON", 8) == 0) {
          digitalWrite(LED_PIN, HIGH);
          Serial.println("Power is ON");
        } else if (strncmp(up, "POWER OFF", 9) == 0) {
          digitalWrite(LED_PIN, LOW);
          Serial.println("Power is OFF");
        } else if (strncmp(up, "SET INTENSITY LOW", 17) == 0) {
          analogWrite(LED_PIN, 64);   // Svag lysstyrke
          Serial.println("Intensity set LOW");
        } else if (strncmp(up, "SET INTENSITY MEDIUM", 20) == 0) {
          analogWrite(LED_PIN, 128);  // Medium lysstyrke
          Serial.println("Intensity set MEDIUM");
        } else if (strncmp(up, "SET INTENSITY HIGH", 18) == 0) {
          analogWrite(LED_PIN, 255);  // Kraftig lysstyrke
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

  // Motion-sensor reporting with simple debounce (no delay)
  static int lastPirState = LOW;
  static unsigned long lastPirReport = 0;
  int pir = digitalRead(PIR_PIN);
  unsigned long now = millis();
  if (pir == HIGH && (now - lastPirReport) > 500) {
    Serial.println("Motion detected");
    lastPirReport = now;
  }
  lastPirState = pir;

  // Ambient light periodic reporting every 2s
  static unsigned long lastSend = 0;
  if (now - lastSend > 2000) {
    int ambient = analogRead(LDR_PIN);
    Serial.print("Ambient light: ");
    Serial.println(ambient);
    lastSend = now;
  }
}
