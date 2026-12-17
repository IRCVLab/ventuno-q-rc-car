#include <Arduino.h>
#include <Arduino_HardwareServo.h>
#include <Arduino_RouterBridge.h>

// MDD3A uses PWM on input A and direction on input B. Each A/B pair is adjacent.
constexpr pin_size_t kLeftPwm = D3;
constexpr pin_size_t kLeftDirection = D4;
constexpr pin_size_t kRightPwm = D5;
constexpr pin_size_t kRightDirection = D6;
constexpr pin_size_t kServo = D9;
constexpr pin_size_t kLeftA = D10, kLeftB = D11;
constexpr pin_size_t kRightA = D12, kRightB = D13;

// Verify polarity and steering center with the chassis lifted.
constexpr int kLeftDriveSign = 1, kRightDriveSign = -1;
constexpr int kLeftEncoderSign = 1, kRightEncoderSign = -1;
constexpr int kSteerMinUs = 1000, kSteerCenterUs = 1500, kSteerMaxUs = 2000;
constexpr int kSteerTravelUs = 120, kSteerSign = 1;
constexpr int kDriveDuty = 77;                 // 30% of 255
constexpr int kFpvRange = 100;
constexpr int kInsideReductionPercent = 32;   // Cap the reduction before real-car tuning.
constexpr int kRampStep = 10;
constexpr uint32_t kRampIntervalMs = 20;
constexpr uint32_t kCommandTimeoutMs = 300;
constexpr uint32_t kReverseDelayMs = 100;

struct Encoder {
  pin_size_t a, b;
  int sign;
  volatile uint8_t previous;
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

uint8_t encoderState(const Encoder &encoder) {
  return (digitalRead(encoder.a) << 1) | digitalRead(encoder.b);
}

void updateEncoder(Encoder &encoder) {
  static constexpr int8_t transitions[] = {
       0,  1, -1,  0,
      -1,  0,  0,  1,
       1,  0,  0, -1,
       0, -1,  1,  0,
  };
  const uint8_t state = encoderState(encoder);
  const int step = transitions[(encoder.previous << 2) | state] * encoder.sign;
  if ((step > 0 && encoder.count < INT32_MAX) || (step < 0 && encoder.count > INT32_MIN)) {
    encoder.count += step;
  }
  encoder.previous = state;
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

  const bool reverse = direction < 0;
  // Equal input levels brake. In reverse, low time on A produces drive.
  analogWrite(pwmPin, reverse ? 255 - magnitude : magnitude);
  digitalWrite(directionPin, reverse ? HIGH : LOW);
}

void writeDrive(int magnitude) {
  const int reduction = fpvOwnsDrive ? magnitude * abs(steer) * kInsideReductionPercent / 10000 : 0;
  const int left = steer < 0 ? magnitude - reduction : magnitude;
  const int right = steer > 0 ? magnitude - reduction : magnitude;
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
  return kSteerCenterUs + steerPercent * kSteerTravelUs * kSteerSign / kFpvRange;
}

void setSteering(int next, int pulseUs) {
  steer = next;
  if (steeringReady && steering.readMicroseconds() != pulseUs) {
    steering.writeMicroseconds(pulseUs);
  }
}

void stopDrive(uint32_t now) {
  commandActive = false;
  fpvOwnsDrive = false;
  throttle = 0;
  brake(now);
  setSteering(0, kSteerCenterUs);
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
      pulseUs < kSteerMinUs || pulseUs > kSteerMaxUs || (nextSteer == 0 && pulseUs != kSteerCenterUs)) {
    stopDrive(now);
    return String("ERR");
  }
  applyCommand(nextThrottle * kFpvRange, nextSteer * kFpvRange, pulseUs, now);

  noInterrupts();
  const int32_t left = leftEncoder.count, right = rightEncoder.count;
  interrupts();
  return String(left) + "," + String(right);
}

String setDrive(int nextThrottle, int nextSteer) {
  const int steerPercent = constrain(nextSteer, -1, 1) * kFpvRange;
  return setKeyboardDrive(nextThrottle, nextSteer, proportionalSteeringPulse(steerPercent));
}

void configureEncoder(Encoder &encoder, void (*handler)()) {
  pinMode(encoder.a, INPUT_PULLUP);
  pinMode(encoder.b, INPUT_PULLUP);
  encoder.previous = encoderState(encoder);
  attachInterrupt(digitalPinToInterrupt(encoder.a), handler, CHANGE);
  attachInterrupt(digitalPinToInterrupt(encoder.b), handler, CHANGE);
}

void setup() {
  analogWriteResolution(8);
  writeDrive(0);
  configureEncoder(leftEncoder, onLeftEdge);
  configureEncoder(rightEncoder, onRightEdge);
  steering.attach(kServo, kSteerMinUs, kSteerMaxUs);
  steeringReady = steering.attached();
  if (steeringReady) steering.writeMicroseconds(kSteerCenterUs);

  if (Bridge.begin()) {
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
