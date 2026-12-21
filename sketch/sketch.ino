#include <Arduino.h>
#include <Arduino_HardwareServo.h>
#include <Arduino_RouterBridge.h>
#include "SteeringTable.h"

// MDD3A signal header, front to rear: M1A D6, M1B D5, M2A D4, M2B D3.
// Both B inputs are TIM3 PWM outputs. A selects the direction.
constexpr pin_size_t kLeftDirection = D6, kLeftPwm = D5;
constexpr pin_size_t kRightDirection = D4, kRightPwm = D3;
constexpr pin_size_t kServo = D9;
constexpr pin_size_t kLeftA = D10, kLeftB = D11;
constexpr pin_size_t kRightA = D12, kRightB = D13;

// Verify polarity and steering center with the chassis lifted.
constexpr int kLeftDriveSign = 1, kRightDriveSign = -1;
constexpr int kLeftEncoderSign = 1, kRightEncoderSign = -1;
// A/D, the legacy two-argument RPC and the FPV stick share these endpoints.
int steerLeftUs = kDefaultLeftUs, steerCenterUs = kDefaultCenterUs, steerRightUs = kDefaultRightUs;
constexpr int kDriveDuty = 255 * 30 / 100;  // Stay within 30% on both apps.
constexpr int kFpvRange = 100;
constexpr int kRampStep = 10;
constexpr uint32_t kRampIntervalMs = 20;
constexpr uint32_t kCommandTimeoutMs = 300;
constexpr uint32_t kReverseDelayMs = 100;

struct Encoder {
  pin_size_t a, b;
  int sign;
  volatile uint8_t previousA;
  volatile int32_t count;
};

Encoder leftEncoder{kLeftA, kLeftB, kLeftEncoderSign, 0, 0};
Encoder rightEncoder{kRightA, kRightB, kRightEncoderSign, 0, 0};
HardwareServo steering;
bool steeringReady = false;
int throttle = 0, steer = 0, driveDirection = 1, duty = 0;
bool commandActive = false;
bool fpvOwnsDrive = false;
uint32_t lastCommandMs = 0, lastRampMs = 0, stoppedMs = 0;

// EXTI13 belongs to the board power key (PK13). D13/PB13 is read as
// a level only. Use both edges of A on BOTH wheels, preserving the old
// sign convention. Counts now have two ticks per electrical cycle.
void updateEncoder(Encoder &encoder) {
  const uint8_t a = digitalRead(encoder.a);
  if (a == encoder.previousA) return;
  encoder.previousA = a;
  const int step = (a == digitalRead(encoder.b) ? 1 : -1) * encoder.sign;
  if ((step > 0 && encoder.count < INT32_MAX) || (step < 0 && encoder.count > INT32_MIN)) {
    encoder.count += step;
  }
}

void onLeftEdge() { updateEncoder(leftEncoder); }
void onRightEdge() { updateEncoder(rightEncoder); }

void writeMotor(pin_size_t pwmPin, pin_size_t directionPin, int direction, int magnitude) {
  if (magnitude == 0) {
    // Reclaim the PWM pin as GPIO so a stop explicitly drives both inputs low.
    pinMode(pwmPin, OUTPUT);
    pinMode(directionPin, OUTPUT);
    digitalWrite(pwmPin, LOW);
    digitalWrite(directionPin, LOW);
    return;
  }

  const bool aHigh = direction > 0;
  // Equal levels brake. A high drives during B low, A low during B high.
  analogWrite(pwmPin, aHigh ? 255 - magnitude : magnitude);
  digitalWrite(directionPin, aHigh ? HIGH : LOW);
}

int appliedLeft = 0, appliedRight = 0;

void writeDrive(int magnitude) {
  // Apply the same open-loop differential in either direction, keyboard or FPV.
  const int inside = (magnitude * kRearRatio[abs(steer)] + kSteerScale / 2) / kSteerScale;
  const int reduction = magnitude - inside;
  const int left = steer < 0 ? magnitude - reduction : magnitude;
  const int right = steer > 0 ? magnitude - reduction : magnitude;
  appliedLeft = driveDirection * left;
  appliedRight = driveDirection * right;
  writeMotor(kLeftPwm, kLeftDirection, driveDirection * kLeftDriveSign, left);
  writeMotor(kRightPwm, kRightDirection, driveDirection * kRightDriveSign, right);
}

void brake(uint32_t now) {
  if (duty > 0) {
    duty = 0;
    stoppedMs = now;
    writeDrive(0);
  }
}

int proportionalSteeringPulse(int steerPercent) {
  static_assert(kFpvRange == 100, "Regenerate steering lookup for a different range");
  const int percent = constrain(steerPercent, -kFpvRange, kFpvRange);
  const int delta = (percent < 0 ? steerLeftUs : steerRightUs) - steerCenterUs;
  const int fraction = percent < 0 ? kLeftTravel[-percent] : kRightTravel[percent];
  const int travel = (abs(delta) * fraction + kSteerScale / 2) / kSteerScale;
  return steerCenterUs + (delta < 0 ? -travel : travel);
}

void setSteering(int next, int pulseUs) {
  steer = next;
  if (steeringReady && steering.readMicroseconds() != pulseUs) {
    steering.writeMicroseconds(pulseUs);
  }
}

// A zero triple reads the controller configuration without taking ownership.
String steeringProfile(int left, int center, int right) {
  if (!steeringReady) return String("ERR");
  if (left || center || right) {
    if (fpvOwnsDrive || throttle != 0 || steer != 0 ||
        min(left, right) < kSteerMinUs || max(left, right) > kSteerMaxUs ||
        center <= min(left, right) || center >= max(left, right)) return String("ERR");
    steerLeftUs = left;
    steerCenterUs = center;
    steerRightUs = right;
    setSteering(0, steerCenterUs);
  }
  return String(steerLeftUs) + "," + String(steerCenterUs) + "," + String(steerRightUs)
         + "," + String(kInnerLimitDeg);
}

// Live keyboard trimming may only reduce the active throw. Increasing the
// calibrated limit requires a separate operation at rest.
bool steeringPulseAllowed(int direction, int pulseUs) {
  if (direction == 0) return pulseUs == steerCenterUs;
  const int end = direction < 0 ? steerLeftUs : steerRightUs;
  return pulseUs >= min(steerCenterUs, end) && pulseUs <= max(steerCenterUs, end);
}

void stopDrive(uint32_t now) {
  commandActive = false;
  fpvOwnsDrive = false;
  throttle = 0;
  brake(now);
  setSteering(0, steerCenterUs);
}

void applyCommand(int nextThrottle, int nextSteer, int pulseUs, uint32_t now) {
  commandActive = true;
  lastCommandMs = now;
  throttle = nextThrottle;
  if (throttle == 0 || throttle * driveDirection < 0) brake(now);
  setSteering(nextSteer, pulseUs);
}

bool setFpvDrive(int nextThrottle, int nextSteer) {
  const uint32_t now = millis();
  if (!steeringReady || nextThrottle < -kFpvRange || nextThrottle > kFpvRange ||
      nextSteer < -kFpvRange || nextSteer > kFpvRange) return false;
  if (!fpvOwnsDrive && (nextThrottle != 0 || nextSteer != 0)) return false;
  if (!fpvOwnsDrive) stopDrive(now);
  fpvOwnsDrive = true;
  applyCommand(nextThrottle, nextSteer, proportionalSteeringPulse(nextSteer), now);
  return true;
}

String setKeyboardDrive(int nextThrottle, int nextSteer, int pulseUs) {
  if (fpvOwnsDrive) return String("ERR");
  const uint32_t now = millis();
  if (!steeringReady || nextThrottle < -1 || nextThrottle > 1 || nextSteer < -1 || nextSteer > 1 ||
      !steeringPulseAllowed(nextSteer, pulseUs)) {
    stopDrive(now);
    return String("ERR");
  }
  // Q/E can temporarily trim a keyboard endpoint. Match the differential to
  // the closest actual pulse, also for reversed or asymmetric calibration.
  int actual = 0;
  if (nextSteer && pulseUs != steerCenterUs) {
    int best = abs(steerCenterUs - pulseUs);
    for (int i = 1; i <= kFpvRange; ++i) {
      const int error = abs(proportionalSteeringPulse(nextSteer * i) - pulseUs);
      if (error <= best) { best = error; actual = nextSteer * i; }
    }
  }
  applyCommand(nextThrottle * kFpvRange, actual, pulseUs, now);

  noInterrupts();
  const int32_t left = leftEncoder.count, right = rightEncoder.count;
  interrupts();
  return String(left) + "," + String(right);
}

String setDrive(int nextThrottle, int nextSteer) {
  const int steerPercent = constrain(nextSteer, -1, 1) * kFpvRange;
  return setKeyboardDrive(nextThrottle, nextSteer, proportionalSteeringPulse(steerPercent));
}

// Independent read-only snapshot. Does not arm, steer or refresh the watchdog.
String wheelSnapshot() {
  noInterrupts();
  const int32_t left = leftEncoder.count, right = rightEncoder.count;
  interrupts();
  return String(millis()) + "," + String(left) + "," + String(right) + "," +
         String(appliedLeft) + "," + String(appliedRight) + "," + String(steer);
}

void configureEncoder(Encoder &encoder, void (*handler)()) {
  pinMode(encoder.a, INPUT_PULLUP);
  pinMode(encoder.b, INPUT_PULLUP);
  encoder.previousA = digitalRead(encoder.a);
  attachInterrupt(digitalPinToInterrupt(encoder.a), handler, CHANGE);
}

// Read-only wiring check. Querying the route never energizes the motors.
String motorPins() {
  return String(kLeftDirection) + "," + String(kLeftPwm) + "," +
         String(kRightDirection) + "," + String(kRightPwm);
}

void setup() {
  analogWriteResolution(8);
  writeDrive(0);
  configureEncoder(leftEncoder, onLeftEdge);
  configureEncoder(rightEncoder, onRightEdge);
  steering.attach(kServo, kSteerMinUs, kSteerMaxUs);
  steeringReady = steering.attached();
  if (steeringReady) steering.writeMicroseconds(steerCenterUs);

  if (Bridge.begin()) {
    Bridge.provide_safe("rc_steer_profile", steeringProfile);
    Bridge.provide_safe("rc_motor_pins", motorPins);
    Bridge.provide_safe("rc_wheels", wheelSnapshot);
    Bridge.provide_safe("rc_set_drive", setDrive);
    Bridge.provide_safe("rc_keyboard_drive", setKeyboardDrive);
    Bridge.provide_safe("rc_fpv_drive", setFpvDrive);
  }
}

void loop() {
  const uint32_t now = millis();
  if (commandActive && now - lastCommandMs >= kCommandTimeoutMs) {
    stopDrive(now);
  }
  if (commandActive && throttle != 0 && now - lastRampMs >= kRampIntervalMs) {
    const int requestedDirection = throttle > 0 ? 1 : -1;
    if (requestedDirection != driveDirection && now - stoppedMs >= kReverseDelayMs) {
      driveDirection = requestedDirection;
      writeDrive(0);
    }
    if (requestedDirection == driveDirection) {
      const int target = (abs(throttle) * kDriveDuty + kFpvRange / 2) / kFpvRange;
      duty = min(duty + kRampStep, target);
      writeDrive(duty);
    }
    lastRampMs = now;
  }
  delay(2);
}
