#include <Arduino.h>
#include <Arduino_HardwareServo.h>
#include "SteeringTable.h"
#include <Arduino_RouterBridge.h>
#include <zephyr/drivers/pwm.h>
#include <zephyrPinctrl.h>

// MDD3A signal header, front to rear: M1A D6, M1B D5, M2A D4, M2B D3.
// Both B inputs are TIM3 PWM outputs. A selects the direction.
constexpr pin_size_t kLeftDirection = D6, kLeftPwm = D5;
constexpr pin_size_t kRightDirection = D4, kRightPwm = D3;
constexpr pin_size_t kServo = D9;
constexpr pin_size_t kLeftA = D10, kLeftB = D11;
constexpr pin_size_t kRightA = D12, kRightB = D13;

// VENTUNO Q device-tree entries for D3 (TIM3 CH4) and D5 (TIM3 CH2).
constexpr size_t kD3Index = 0, kD5Index = 1;
const pwm_dt_spec kMotorPwm[] = {
  PWM_DT_SPEC_GET_BY_IDX(DT_PATH(zephyr_user), 0),
  PWM_DT_SPEC_GET_BY_IDX(DT_PATH(zephyr_user), 1),
};
constexpr uint32_t kMotorPeriodNs = PWM_HZ(20000);

// Verify polarity and steering center with the chassis lifted.
constexpr int kLeftDriveSign = 1, kRightDriveSign = -1;
constexpr int kLeftEncoderSign = 1, kRightEncoderSign = -1;
constexpr int kSteerCenterUs = kDefaultCenterUs;
constexpr int kServoMinUs = kSteerMinUs, kServoMaxUs = kSteerMaxUs;
constexpr int kCenterMinUs = kServoMinUs + (kDefaultCenterUs - kDefaultRightUs);
constexpr int kCenterMaxUs = kServoMaxUs - (kDefaultLeftUs - kDefaultCenterUs);
constexpr uint32_t kCalibrationTimeoutMs = 2000;
constexpr uint32_t kSteeringTestHoldMs = 500;
constexpr int kFullScale = 255;
constexpr int kFpvForwardDuty = kFullScale * 60 / 100;  // Phone and legacy fast key.
constexpr int kKeyboardPercentBase = 100;  // 101..200 encode 1..100%. Zero is stop.
// Round down: 77/255 would exceed 30%. Keep the original low-end response.
constexpr int kDriveDuty = kFullScale * 30 / 100;  // Normal key, reverse and large turns.
constexpr int kFpvRange = 100;
constexpr int kRampStep = 10;  // Keyboard.
constexpr int kFpvRise = 4, kFpvLaunchRise = 3, kFpvFall = 32;
constexpr int kFpvSteerStep = 5;  // Per 20 ms servo frame, including return to center.
constexpr uint32_t kDriveFreshMs = 140;  // Do not keep accelerating on a delayed packet.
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
bool calibrating = false;
bool testingSteering = false;
int steerCenterUs = kSteerCenterUs;
int targetDuty = 0, steer = 0, driveDirection = 1, duty = 0;
bool commandActive = false;
bool fpvOwnsDrive = false;
int fpvSteerTarget = 0;
bool returningToCenter = false;
uint32_t lastSteerMs = 0;
bool motorPwmFault = false;
// A measuring run is a single encoder-limited stroke. Polls cannot start a new stroke.
// 0 idle, 1 moving, 2 reached, 3 cancelled, 4 expired, 5 encoder fault, 6 PWM fault.
int alignState = 0, alignSign = 1, alignTicks = 0;
int32_t alignLeft = 0, alignRight = 0;
uint32_t alignStarted = 0, alignLease = 0;
uint32_t lastCommandMs = 0, lastRampMs = 0, stoppedMs = 0;
uint32_t lastCalibrationMs = 0, steeringTestStartedMs = 0;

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

void stopMotor(pin_size_t pwmPin, pin_size_t directionPin) {
  // Reclaim the PWM pin as GPIO so a stop explicitly drives both inputs low.
  pinMode(pwmPin, OUTPUT);
  pinMode(directionPin, OUTPUT);
  digitalWrite(pwmPin, LOW);
  digitalWrite(directionPin, LOW);
}

bool initializeMotorPwm() {
  // Check the driver with both PWM pads still held low as GPIO.
  for (const pwm_dt_spec &pwm : kMotorPwm) {
    if (!pwm_is_ready_dt(&pwm) && device_init(pwm.dev) != 0) return false;
    if (pwm_set_dt(&pwm, kMotorPeriodNs, 0) != 0) return false;
  }
  return true;
}

bool writeMotor(size_t pwmIndex, pin_size_t pwmPin, pin_size_t directionPin,
                int direction, int magnitude) {
  if (magnitude == 0) {
    stopMotor(pwmPin, directionPin);
    return true;
  }

  const pwm_dt_spec &pwm = kMotorPwm[pwmIndex];
  const bool aHigh = direction > 0;
  // Equal levels brake. A high drives during B low, A low during B high.
  const uint32_t activeNs = kMotorPeriodNs * magnitude / kFullScale;
  const uint32_t pulseNs = aHigh ? kMotorPeriodNs - activeNs : activeNs;
  if (pwm_set_dt(&pwm, kMotorPeriodNs, pulseNs) != 0) return false;
  digitalWrite(directionPin, aHigh ? HIGH : LOW);
  using namespace zephyr::arduino;
  return init_dev_apply_channel_pinctrl(
      pwm.dev, state_pin_index_from_spec_index(kMotorPwm, pwmIndex)) == 0;
}

int appliedLeft = 0, appliedRight = 0;

// Both encoders count down in forward travel on this chassis. Track only
// the current straight segment. Positive error means the left wheel leads.
bool trackingStraight = false;
int32_t previousLeft = 0, previousRight = 0;
uint32_t previousSampleMs = 0;
int leadTicks = 0;

int forwardTrim(int magnitude) {
  if (driveDirection != 1 || steer != 0 || magnitude == 0) {
    trackingStraight = false;
    return 0;
  }
  const uint32_t now = millis();
  noInterrupts();
  const int32_t leftNow = leftEncoder.count, rightNow = rightEncoder.count;
  interrupts();
  const int64_t dl = int64_t(previousLeft) - leftNow;
  const int64_t dr = int64_t(previousRight) - rightNow;
  const uint32_t elapsed = now - previousSampleMs;
  previousLeft = leftNow;
  previousRight = rightNow;
  previousSampleMs = now;
  if (!trackingStraight || elapsed == 0 || elapsed > 60 ||
      dl < 0 || dr < 0 || dl > 8 * elapsed || dr > 8 * elapsed ||
      (dl == 0 && dr == 0) || (dl == 0 && dr > 3) || (dr == 0 && dl > 3)) {
    trackingStraight = true;
    leadTicks = 0;
    return 0;
  }
  // Distance error with damping from the last 20 ms. Limit stored error
  // and never raise either wheel above the driver's requested duty.
  const int delta = int(dl - dr);
  leadTicks = constrain(leadTicks + delta, -16, 16);
  const int cap = min(12, magnitude * 12 / 100);
  const int demand = (3 * (leadTicks + delta)) / 4;
  if (leadTicks > 0) return constrain(demand, 0, cap);
  if (leadTicks < 0) return constrain(demand, -cap, 0);
  return 0;
}

int fpvRiseStep() {
  if (millis() - lastCommandMs >= kDriveFreshMs) return 0;
  return duty < 40 || steer != fpvSteerTarget ? kFpvLaunchRise : kFpvRise;
}

int driveCeiling() {
  // Maintain the lower limit while the servo is still returning from a turn.
  if (driveDirection < 0 || abs(steer) >= 30 ||
      (fpvOwnsDrive && abs(fpvSteerTarget) >= 30)) return kDriveDuty;
  return fpvOwnsDrive ? kFpvForwardDuty : kFullScale;
}

void writeDrive(int magnitude) {
  magnitude = constrain(magnitude, 0, driveCeiling());
  // Apply the same open-loop differential in either direction, keyboard or FPV.
  const int inside = (magnitude * kRearRatio[abs(steer)] + kSteerScale / 2) / kSteerScale;
  const int reduction = magnitude - inside;
  const int trim = forwardTrim(magnitude);
  int left = magnitude - (steer < 0 ? reduction : 0) - max(0, trim);
  int right = magnitude - (steer > 0 ? reduction : 0) - max(0, -trim);
  // Releasing encoder trim or inside-wheel reduction must not bypass the ramp.
  if (magnitude > 0) {
    const int rise = fpvOwnsDrive ? fpvRiseStep() : kRampStep;
    left = min(left, abs(appliedLeft) + rise);
    right = min(right, abs(appliedRight) + rise);
  }
  appliedLeft = driveDirection * left;
  appliedRight = driveDirection * right;
  if (!writeMotor(kD5Index, kLeftPwm, kLeftDirection, driveDirection * kLeftDriveSign, left) ||
      !writeMotor(kD3Index, kRightPwm, kRightDirection, driveDirection * kRightDriveSign, right)) {
    stopMotor(kLeftPwm, kLeftDirection);
    stopMotor(kRightPwm, kRightDirection);
    appliedLeft = appliedRight = 0;
    motorPwmFault = true;
    fpvOwnsDrive = false;
    fpvSteerTarget = 0;
    returningToCenter = steer != 0;
    duty = 0;
    targetDuty = 0;
    commandActive = false;
  }
}

void brake(uint32_t now) {
  if (duty > 0) {
    duty = 0;
    stoppedMs = now;
    writeDrive(0);
  }
}

int requestedSteeringPulse(int amount) {
  static_assert(kFpvRange == 100, "Regenerate steering lookup for a different range");
  const int index = constrain(abs(amount), 0, kFpvRange);
  const int fraction = amount < 0 ? kLeftTravel[index] : kRightTravel[index];
  const int delta = (amount < 0 ? kDefaultLeftUs : kDefaultRightUs) - kDefaultCenterUs;
  const int travel = (abs(delta) * fraction + kSteerScale / 2) / kSteerScale;
  return steerCenterUs + (delta < 0 ? -travel : travel);
}

int steeringPulse(int amount) {
  return constrain(requestedSteeringPulse(amount), kServoMinUs, kServoMaxUs);
}

String steeringTargets() {
  if (!steeringReady) return String("ERR");
  return String(requestedSteeringPulse(-kFpvRange)) + "," + String(steerCenterUs) + "," +
         String(requestedSteeringPulse(kFpvRange)) + "," + String(kServoMinUs) + "," +
         String(kServoMaxUs);
}

void setSteering(int next) {
  if (next != 0) trackingStraight = false;
  steer = next;
  const int pulse = steeringPulse(steer);
  if (steeringReady && steering.readMicroseconds() != pulse) {
    steering.writeMicroseconds(pulse);
  }
}

void stopDrive(uint32_t now) {
  commandActive = false;
  returningToCenter = (fpvOwnsDrive || returningToCenter) && steer != 0;
  fpvSteerTarget = 0;
  fpvOwnsDrive = false;
  targetDuty = 0;
  brake(now);
  if (!returningToCenter) setSteering(0);
}

bool previewSteering(int pulse) {
  if (!steeringReady || testingSteering || fpvOwnsDrive ||
      pulse < kCenterMinUs || pulse > kCenterMaxUs) return false;
  stopDrive(millis());
  returningToCenter = false;
  steer = 0;
  calibrating = true;
  lastCalibrationMs = millis();
  steering.writeMicroseconds(pulse);
  return true;
}

bool configureSteeringCenter(int center) {
  if (!steeringReady || testingSteering || fpvOwnsDrive ||
      center < kCenterMinUs || center > kCenterMaxUs) return false;
  stopDrive(millis());
  returningToCenter = false;
  steer = 0;
  steerCenterUs = center;
  steering.writeMicroseconds(steerCenterUs);
  calibrating = false;
  return true;
}

void finishSteeringTest() {
  if (!testingSteering) return;
  setSteering(0);
  testingSteering = false;
}

String testSteering(int direction) {
  if (!steeringReady || direction < -1 || direction > 1) return String("ERR");
  if (direction == 0) {
    finishSteeringTest();
    return String(steerCenterUs) + ",0";
  }
  if (calibrating || testingSteering || fpvOwnsDrive) return String("BUSY");
  stopDrive(millis());
  returningToCenter = false;
  setSteering(direction * kFpvRange);
  testingSteering = true;
  steeringTestStartedMs = millis();
  return String(steeringPulse(steer)) + "," + String(kSteeringTestHoldMs);
}

void applyCommand(int signedDuty, int nextSteer, uint32_t now) {
  commandActive = true;
  lastCommandMs = now;
  targetDuty = constrain(signedDuty, -kDriveDuty, fpvOwnsDrive ? kFpvForwardDuty : kFullScale);
  if (targetDuty * driveDirection <= 0) brake(now);
  returningToCenter = false;
  if (fpvOwnsDrive) fpvSteerTarget = nextSteer;
  else setSteering(nextSteer);
}

bool setFpvDrive(int nextThrottle, int nextSteer) {
  const uint32_t now = millis();
  if (!steeringReady || calibrating || testingSteering || (motorPwmFault && nextThrottle != 0) ||
      nextThrottle < -kFpvRange || nextThrottle > kFpvRange ||
      nextSteer < -kFpvRange || nextSteer > kFpvRange) return false;
  if (alignState == 1) {
    if (nextThrottle != 0 || nextSteer != 0) return false;
    alignState = 3;
    stopDrive(now);
  }
  if (!fpvOwnsDrive && (nextThrottle != 0 || nextSteer != 0)) return false;
  if (!fpvOwnsDrive) stopDrive(now);
  fpvOwnsDrive = true;
  // Reverse follows the requested percentage up to the existing 30% limit.
  const int signedDuty = nextThrottle < 0 ? -min(kDriveDuty, (-nextThrottle * kFullScale + 50) / 100)
      : (nextThrottle * kFullScale + kFpvRange / 2) / kFpvRange;
  // The Linux guard also sends 30 when pre-limiting a hard turn.
  applyCommand(nextThrottle == 30 ? kDriveDuty : signedDuty, nextSteer, now);
  return true;
}

bool beginAlignment(int power, int ticks) {
  const uint32_t now = millis();
  if (power == 0 || power < -16 || power > 16 || ticks < 20 || ticks > 260 ||
      alignState == 1 || !steeringReady || motorPwmFault || calibrating || testingSteering ||
      fpvOwnsDrive || commandActive || returningToCenter || steer != 0 ||
      duty || appliedLeft || appliedRight || now - stoppedMs < 200) return false;
  noInterrupts();
  alignLeft = leftEncoder.count;
  alignRight = rightEncoder.count;
  interrupts();
  alignSign = power > 0 ? 1 : -1;
  alignTicks = ticks;
  alignLease = alignStarted = now;
  alignState = 1;
  fpvOwnsDrive = true;
  trackingStraight = false;
  applyCommand(power * kFullScale / 100, 0, now);
  return true;
}

void updateAlignment(uint32_t now) {
  if (alignState != 1) return;
  noInterrupts();
  const int32_t l = leftEncoder.count, r = rightEncoder.count;
  interrupts();
  const int64_t dl = (int64_t(alignLeft) - l) * alignSign;
  const int64_t dr = (int64_t(alignRight) - r) * alignSign;
  if (motorPwmFault) alignState = 6;
  else if (now - alignLease >= 140 || now - alignStarted >= 850) alignState = 4;
  else if (dl < -4 || dr < -4 || dl - dr > 48 || dr - dl > 48 ||
           (now - alignStarted > 500 && (dl < 3 || dr < 3))) alignState = 5;
  else if (dl >= alignTicks || dr >= alignTicks) alignState = 2;
  if (alignState != 1) stopDrive(now);
}

// Only poll(1) renews a live stroke. poll(0) is read-only, poll(-1) cancels.
String alignmentStatus(int request) {
  const uint32_t now = millis();
  updateAlignment(now);
  if (alignState == 1) {
    if (request == 1) alignLease = lastCommandMs = now;
    else if (request != 0) {
      alignState = 3;
      stopDrive(now);
    }
  }
  noInterrupts();
  const int32_t l = leftEncoder.count, r = rightEncoder.count;
  interrupts();
  return String(alignState) + "," + String(l) + "," + String(r) + "," +
         String(steerCenterUs) + "," + String(appliedLeft) + "," + String(appliedRight) + "," + String(steer);
}

String setDrive(int nextThrottle, int nextSteer) {
  if (calibrating) return String("CALIBRATING");
  if (testingSteering) return String("STEERING_TEST");
  if (motorPwmFault && (nextThrottle != 0 || nextSteer == 0)) return String("MOTOR_PWM");
  if (fpvOwnsDrive) return String("ERR");
  const uint32_t now = millis();
  // Old pages use -1/0/1/2 for reverse, stop, normal and fast forward.
  const bool forwardPercent = nextThrottle > kKeyboardPercentBase && nextThrottle <= kKeyboardPercentBase + 100;
  const bool legacy = nextThrottle >= -1 && nextThrottle <= 2;
  if (!steeringReady || (!legacy && !forwardPercent) || nextSteer < -1 || nextSteer > 1) {
    stopDrive(now);
    return String("ERR");
  }
  const int signedDuty = forwardPercent ? (nextThrottle - kKeyboardPercentBase) * kFullScale / 100
      : (nextThrottle == 2 ? kFpvForwardDuty : nextThrottle * kDriveDuty);
  applyCommand(signedDuty, nextSteer * kFpvRange, now);

  noInterrupts();
  const int32_t left = leftEncoder.count, right = rightEncoder.count;
  interrupts();
  return String(left) + "," + String(right);
}

// Read the D9 pad without changing its alternate function or issuing a motion.
// Only sample at rest. micros() subtraction is unsigned across rollover.
String servoSignal() {
  if (!steeringReady || alignState == 1 || fpvOwnsDrive || commandActive ||
      testingSteering || calibrating || returningToCenter || duty || targetDuty ||
      appliedLeft || appliedRight || steer) return String("BUSY");
  const uint32_t start = micros();
  uint32_t rising[4], high[3];
  for (int i=0; i<4; ++i) {
    while (digitalRead(kServo) == HIGH) {
      if (uint32_t(micros()-start) > 95000) return String("HIGH");
    }
    while (digitalRead(kServo) != HIGH) {
      if (uint32_t(micros()-start) > 95000) return String("LOW");
    }
    rising[i] = micros();
    if (i == 3) break;
    while (digitalRead(kServo) == HIGH) {
      if (uint32_t(micros()-start) > 95000) return String("HIGH");
    }
    high[i] = micros()-rising[i];
  }
  String report = String(steerCenterUs) + "," + String(steering.readMicroseconds());
  for (int i=0; i<3; ++i) {
    report += "," + String(high[i]) + "," + String(rising[i+1]-rising[i]);
  }
  return report;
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
  writeDrive(0);
  motorPwmFault = !initializeMotorPwm();
  configureEncoder(leftEncoder, onLeftEdge);
  configureEncoder(rightEncoder, onRightEdge);
  steering.attach(kServo, kServoMinUs, kServoMaxUs);
  steeringReady = steering.attached();
  if (steeringReady) steering.writeMicroseconds(kSteerCenterUs);

  if (Bridge.begin()) {
    Bridge.provide_safe("rc_motor_pins", motorPins);
    Bridge.provide_safe("rc_wheels", wheelSnapshot);
    Bridge.provide_safe("rc_servo_signal", servoSignal);
    Bridge.provide_safe("rc_align_start", beginAlignment);
    Bridge.provide_safe("rc_align_status", alignmentStatus);
    Bridge.provide_safe("rc_set_drive", setDrive);
    Bridge.provide_safe("rc_fpv_drive", setFpvDrive);
    Bridge.provide_safe("rc_steering_targets", steeringTargets);
    Bridge.provide_safe("rc_preview_steering", previewSteering);
    Bridge.provide_safe("rc_configure_steering_center", configureSteeringCenter);
    Bridge.provide_safe("rc_test_steering", testSteering);
  }
}

void loop() {
  const uint32_t now = millis();
  if (testingSteering && now - steeringTestStartedMs >= kSteeringTestHoldMs) {
    finishSteeringTest();
  }
  if (calibrating && now - lastCalibrationMs >= kCalibrationTimeoutMs) {
    steering.writeMicroseconds(steerCenterUs);
    calibrating = false;
  }
  updateAlignment(now);
  if (commandActive && now - lastCommandMs >= kCommandTimeoutMs) {
    stopDrive(now);
  }
  if ((fpvOwnsDrive || returningToCenter) && !calibrating && !testingSteering &&
      now - lastSteerMs >= kRampIntervalMs) {
    if (steer != fpvSteerTarget) {
      const int delta = fpvSteerTarget - steer;
      setSteering(steer + constrain(delta, -kFpvSteerStep, kFpvSteerStep));
      lastSteerMs = now;
    }
    if (steer == 0) returningToCenter = false;
  }
  if (commandActive && targetDuty != 0 && now - lastRampMs >= kRampIntervalMs) {
    const int requestedDirection = targetDuty > 0 ? 1 : -1;
    if (requestedDirection != driveDirection && now - stoppedMs >= kReverseDelayMs) {
      driveDirection = requestedDirection;
      writeDrive(0);
    }
    if (requestedDirection == driveDirection) {
      if (fpvOwnsDrive) {
        // Neutral, reversal and timeout already brake immediately. Only smooth
        // non-zero reductions. Reverse and turn limits take priority.
        const int goal = abs(targetDuty);
        duty = constrain(goal, duty - kFpvFall, duty + fpvRiseStep());
      } else {
        const int rise = now - lastCommandMs < kDriveFreshMs ? kRampStep : 0;
        duty = min(duty + rise, abs(targetDuty));
      }
      duty = min(duty, driveCeiling());
      writeDrive(duty);
    }
    lastRampMs = now;
  }
  delay(2);
}
