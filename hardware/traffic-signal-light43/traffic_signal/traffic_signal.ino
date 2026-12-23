#include <Arduino.h>

// 가로 4등 · Uno R3 · USB 시리얼 9600 baud
// 운전자 기준 왼쪽부터 D2 빨강, D3 노랑, D4 좌회전, D5 직진.
// 음극 네 가닥 → 330 Ω 1개 → GND. 두 출력을 동시에 켜지 마세요.
// a 자동, r/x 정지, y 노랑, l 좌회전, s 직진, ? 현재 상태
// Uno R3. Each anode has its own pin. All four cathodes share R1 (330 ohms to GND).
// Inactive anodes float with pull-ups off. Keep exactly one active output.
enum Lamp : uint8_t { Red = 2, Amber = 3, Left = 4, Straight = 5 };
struct Phase { Lamp light; uint16_t ms; };
constexpr uint16_t redMs = 1000;
constexpr Phase cycle[] = {
  {Red, redMs}, {Straight, 7000}, {Amber, 2000},
  {Red, redMs}, {Left, 5000}, {Amber, 2000}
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

// Keep status queries read-only, including during the one-second red interval.
void printStatus() {
  if (mode == Automatic) Serial.print(F("AUTO"));
  else if (mode == Clearance) Serial.print(F("WAIT"));
  else Serial.print(F("FIXED"));
  Serial.print(F(" D"));
  Serial.print(activePin);
  switch (activePin) {
    case Red:      Serial.println(F(" RED")); break;
    case Amber:    Serial.println(F(" YELLOW")); break;
    case Left:     Serial.println(F(" LEFT")); break;
    case Straight: Serial.println(F(" STRAIGHT")); break;
  }
}

void command(char ch, uint32_t now) {
  switch (ch) {
    case '?': printStatus(); return;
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
  // During clearance the latest command wins without shortening the red interval.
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
  } else if (mode == Clearance && elapsed >= redMs) {
    showLamp(requested);
    mode = Fixed;
  }
}
