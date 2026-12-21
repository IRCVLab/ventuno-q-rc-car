#include <Arduino.h>

// Uno R3. Each anode has its own pin. All four cathodes share R1 (330 ohms to GND).
// Inactive anodes float with pull-ups off. Keep exactly one active output.
enum Lamp : uint8_t { Red = 2, Amber = 3, Left = 4, Straight = 5 };
struct Phase { Lamp light; uint16_t ms; };
constexpr Phase cycle[] = {
  {Red, 1000}, {Straight, 7000}, {Amber, 2000},
  {Red, 1000}, {Left, 5000}, {Amber, 2000}
};
constexpr uint8_t count = sizeof(cycle) / sizeof(cycle[0]);
enum Mode : uint8_t { Automatic, Clearance, Fixed };
Mode mode = Automatic;
uint8_t phase = 0;
uint8_t activePin = 0;
Lamp requested = Red;
uint32_t started;

void showLamp(Lamp light) {
  if (activePin == light) return;
  // Break before make, including changes between manual and automatic operation.
  if (activePin) {
    digitalWrite(activePin, LOW);
    pinMode(activePin, INPUT);
  }
  pinMode(light, OUTPUT);
  digitalWrite(light, HIGH);
  activePin = light;
}

void command(char ch, uint32_t now) {
  switch (ch) {
    case 'a': case 'A':
      phase = 0;
      mode = Automatic;
      showLamp(Red);
      started = now;
      return;
    case 'x': case 'X': case 'r': case 'R': requested = Red; break;
    case 's': case 'S': requested = Straight; break;
    case 'l': case 'L': requested = Left; break;
    case 'y': case 'Y': requested = Amber; break;
    default: return; // Ignore line endings and unrelated serial traffic.
  }
  if (mode == Fixed && activePin == requested) return;
  if (mode == Clearance && requested != Red) return;
  showLamp(Red);
  mode = requested == Red ? Fixed : Clearance;
  started = now;
}

void setup() {
  for (uint8_t pin = Red; pin <= Straight; ++pin) {
    digitalWrite(pin, LOW);
    pinMode(pin, INPUT);
  }
  showLamp(Red);
  Serial.begin(9600);
  started = millis();
}

void loop() {
  const uint32_t now = millis();
  if (Serial.available()) command(Serial.read(), now);
  const uint32_t elapsed = now - started;
  if (mode == Automatic && elapsed >= cycle[phase].ms) {
    phase = (phase + 1) % count;
    showLamp(cycle[phase].light);
    started = now;
  } else if (mode == Clearance && elapsed >= 1000) {
    showLamp(requested);
    mode = Fixed;
  }
}
