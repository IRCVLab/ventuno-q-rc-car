#include <Arduino.h>

// Physical order: horizontal left to right, then right-turn top to bottom.
enum Lamp : uint8_t {
  MainRed, MainAmber, LeftGreen, MainGreen, RightRed, RightAmber, RightGreen
};

const uint8_t pins[] = {2, 3, 4, 5, 6, 7, 8};
constexpr uint8_t lamp(Lamp index) { return 1U << index; }

constexpr uint8_t stopBoth = lamp(MainRed) | lamp(RightRed);
constexpr uint8_t straight = lamp(MainGreen) | lamp(RightRed);
constexpr uint8_t turnLeft = lamp(MainRed) | lamp(LeftGreen) | lamp(RightRed);
constexpr uint8_t turnRight = lamp(MainRed) | lamp(RightGreen);

struct Phase {
  uint8_t lights;
  unsigned long durationMs;
};

const Phase cycle[] = {
  {stopBoth, 1000},
  {straight, 7000},
  {lamp(MainAmber) | lamp(RightRed), 2000},
  {stopBoth, 1000},
  {turnLeft, 5000},
  {stopBoth, 1000},
  {turnRight, 4000},
  {lamp(MainRed) | lamp(RightAmber), 2000},
};
constexpr uint8_t phaseCount = sizeof(cycle) / sizeof(cycle[0]);
constexpr unsigned long changeoverMs = 1000;

uint8_t phaseIndex = 0;
uint8_t fixedLights = stopBoth;
unsigned long phaseStarted = 0;
bool autoCycle = true;
bool changeover = false;

void setLights(uint8_t lights) {
  for (uint8_t i = 0; i < sizeof(pins); ++i) {
    digitalWrite(pins[i], (lights & (1U << i)) ? HIGH : LOW);
  }
}

void setFixed(uint8_t lights, unsigned long now) {
  if (!autoCycle && fixedLights == lights) return;
  autoCycle = false;
  fixedLights = lights;
  phaseStarted = now;
  changeover = lights != stopBoth;
  setLights(stopBoth);
}

void readCommand(char cmd, unsigned long now) {
  switch (cmd) {
    case 'a': case 'A':
      autoCycle = true;
      changeover = false;
      phaseIndex = 0;
      phaseStarted = now;
      setLights(stopBoth);
      break;
    case 's': case 'S': setFixed(straight, now); break;
    case 'l': case 'L': setFixed(turnLeft, now); break;
    case 'r': case 'R': setFixed(turnRight, now); break;
    case 'x': case 'X': setFixed(stopBoth, now); break;
  }
}

void setup() {
  for (uint8_t pin : pins) pinMode(pin, OUTPUT);
  setLights(stopBoth);
  Serial.begin(9600);
  phaseStarted = millis();
}

void loop() {
  unsigned long now = millis();
  if (Serial.available()) readCommand(Serial.read(), now);

  if (autoCycle && now - phaseStarted >= cycle[phaseIndex].durationMs) {
    phaseIndex = (phaseIndex + 1) % phaseCount;
    phaseStarted = now;
    setLights(cycle[phaseIndex].lights);
  }
  if (changeover && now - phaseStarted >= changeoverMs) {
    changeover = false;
    setLights(fixedLights);
  }
}
