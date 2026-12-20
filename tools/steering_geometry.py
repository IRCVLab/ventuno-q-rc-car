"""RC v1 steering geometry in mm and degrees. Positive angles turn left.

Supply horn angles, or run without arguments for a horn-indexed LUT.
Use --inner for inside-wheel input or its one-degree sweep if no angles are supplied.
Use --commands or --header to regenerate the controller tables from the CAD sweep.
Pulse endpoints are programmable references, not measurements of the servo.
"""
import argparse
from math import acos, atan2, ceil, cos, degrees, dist, floor, isfinite, radians, sin

LEFT_PIVOT, RIGHT_PIVOT = (-67.0, 92.0), (67.0, 92.0)
LEFT_TIE, RIGHT_TIE = (-58.417540407, 73.0), (58.417540407, 73.0)
SERVO_AXIS = (2.0, 78.5)
HORN_PIN = (1.790571122752598, 66.5018276581233)
TIE_PUSHROD_PIN = (33.37915491168525, 67.0)
INNER_SWEEP_DEG = 50.0
TIE_LENGTH = dist(LEFT_TIE, RIGHT_TIE)
PUSHROD_LENGTH = dist(HORN_PIN, TIE_PUSHROD_PIN)
RADIUS = dist(SERVO_AXIS, HORN_PIN)


def bearing(center, point):
    return atan2(point[1] - center[1], point[0] - center[0])


def rotate(point, center, angle):
    x, y = point[0] - center[0], point[1] - center[1]
    c, s = cos(angle), sin(angle)
    return center[0] + x * c - y * s, center[1] + x * s + y * c


def triangle_angle(a, b, opposite):
    cosine = (a * a + b * b - opposite * opposite) / (2 * a * b)
    if abs(cosine) > 1 + 1e-10:
        raise ValueError("rigid linkage cannot reach this position")
    return acos(max(-1.0, min(1.0, cosine)))


def pose(inner_deg):
    """Return horn, left and right angles for the signed inner-wheel angle."""
    if not -INNER_SWEEP_DEG <= inner_deg <= INNER_SWEEP_DEG:
        raise ValueError(f"inside wheel outside the ±{INNER_SWEEP_DEG:g}° CAD range")
    if inner_deg == 0:
        return 0.0, 0.0, 0.0
    # Solve a left turn first. The two knuckles mirror each other.
    inner = radians(abs(inner_deg))
    a = rotate(LEFT_TIE, LEFT_PIVOT, inner)
    beta = triangle_angle(dist(RIGHT_PIVOT, a), dist(RIGHT_PIVOT, RIGHT_TIE), TIE_LENGTH)
    outer = bearing(RIGHT_PIVOT, a) + beta - bearing(RIGHT_PIVOT, RIGHT_TIE)
    left, right = (inner, outer) if inner_deg > 0 else (-outer, -inner)
    a = rotate(LEFT_TIE, LEFT_PIVOT, left)
    b = rotate(RIGHT_TIE, RIGHT_PIVOT, right)
    # The pushrod joint is offset from the line through the tie-rod eyes.
    x, y = rotate(TIE_PUSHROD_PIN, LEFT_TIE, bearing(a, b))
    joint = a[0] + x - LEFT_TIE[0], a[1] + y - LEFT_TIE[1]
    # The servo axis is off centre. Keep the branch through the neutral pin.
    alpha = triangle_angle(dist(SERVO_AXIS, joint), RADIUS, PUSHROD_LENGTH)
    horn = bearing(SERVO_AXIS, joint) - alpha - bearing(SERVO_AXIS, HORN_PIN)
    return degrees(horn), degrees(left), degrees(right)


MIN_HORN = pose(-INNER_SWEEP_DEG)[0]
MAX_HORN = pose(INNER_SWEEP_DEG)[0]


def wheel_angles(horn_deg):
    """Return signed (left, right) wheel angles for a signed horn angle."""
    if not isfinite(horn_deg) or not MIN_HORN - 1e-8 <= horn_deg <= MAX_HORN + 1e-8:
        raise ValueError(f"horn outside CAD sweep [{MIN_HORN:.8f}, {MAX_HORN:.8f}]°")
    if horn_deg == 0:
        return 0.0, 0.0
    low, high = -INNER_SWEEP_DEG, INNER_SWEEP_DEG
    for _ in range(48):
        mid = (low + high) / 2
        if pose(mid)[0] < horn_deg:
            low = mid
        else:
            high = mid
    return pose((low + high) / 2)[1:]


# The controller uses the reverse sign of pose(): negative means turn left.
# Scale each independent measured horn span, retaining the non-linear linkage.
# Same nominal MG996R conversion and polarity as the car installation.
# Confirm the real shaft's neutral and both endpoints before driving.
DEFAULT_US = (1500 + round(MAX_HORN * 2000 / 180), 1500,
              1500 + round(MIN_HORN * 2000 / 180))
LIMITS_US = (500, 2500)
SCALE = 10000


def command(percent, pulses=DEFAULT_US):
    if not -100 <= percent <= 100:
        raise ValueError("steering percentage outside -100..100")
    left, center, right = pulses
    if not (LIMITS_US[0] <= min(pulses) and max(pulses) <= LIMITS_US[1]
            and min(left, right) < center < max(left, right)):
        raise ValueError("center must be between valid, distinct left and right pulses")
    angles = pose(-percent * INNER_SWEEP_DEG / 100)
    span = MAX_HORN if percent < 0 else MIN_HORN
    fraction = round(angles[0] / span * SCALE)
    delta = (left if percent < 0 else right) - center
    travel = (abs(delta) * fraction + SCALE // 2) // SCALE
    return angles, fraction, center + (travel if delta > 0 else -travel)


def rear_ratio(inner_deg):
    """Ratio of rear inside to outside speeds for the fitted turn centre."""
    if not inner_deg:
        return 1.0
    _, left, right = pose(abs(inner_deg))
    # Minimise the sum of squared lateral velocities at both front pivots.
    numerator = denominator = 0.0
    for angle, x in ((left, LEFT_PIVOT[0]), (right, RIGHT_PIVOT[0])):
        a = radians(angle)
        arm = 157 * cos(a) - x * sin(a)
        numerator += arm * sin(a)
        denominator += arm * arm
    k = 85.5 * numerator / denominator
    return (1 - k) / (1 + k)


def header():
    print("// Generated by tools/steering_geometry.py --header. Do not tune the geometry here.")
    print("#pragma once")
    print("#include <stdint.h>")
    print(f"constexpr int kInnerLimitDeg = {int(INNER_SWEEP_DEG)};")
    print(f"constexpr int kSteerMinUs = {LIMITS_US[0]}, kSteerMaxUs = {LIMITS_US[1]};")
    print("constexpr int kDefaultLeftUs = %d, kDefaultCenterUs = %d, kDefaultRightUs = %d;" % DEFAULT_US)
    print(f"constexpr int kSteerScale = {SCALE};")
    print("constexpr uint16_t kRearRatio[101] = {")
    values = [str(round(SCALE * rear_ratio(i * INNER_SWEEP_DEG / 100))) for i in range(101)]
    for i in range(0, len(values), 10):
        print("  " + ", ".join(values[i:i+10]) + ",")
    print("};")
    for sign, name in ((-1, "Left"), (1, "Right")):
        print(f"constexpr uint16_t k{name}Travel[101] = {{")
        values = [str(command(sign * i)[1]) for i in range(101)]
        for i in range(0, len(values), 10):
            print("  " + ", ".join(values[i:i+10]) + ",")
        print("};")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--header", action="store_true", help="generate the STM32 linkage table")
    modes.add_argument("--commands", action="store_true", help="generate the -100..100 steering table")
    parser.add_argument("--pulses", nargs=3, type=int, metavar=("LEFT", "CENTER", "RIGHT"))
    modes.add_argument("--inner", action="store_true", help="supply inside wheel angles")
    parser.add_argument("angles", nargs="*", type=float, help="signed degrees, positive left")
    args = parser.parse_args()
    if args.pulses and not args.commands:
        parser.error("--pulses requires --commands")
    if (args.header or args.commands) and args.angles:
        parser.error("do not supply angles in table mode")
    try:
        if args.header:
            return header()
        if args.commands:
            pulses = args.pulses or DEFAULT_US
            command(0, pulses)
            print("steer_percent,inner_target_deg,horn_deg,left_wheel_deg,right_wheel_deg,command_us,rear_inner_over_outer")
            for percent in range(-100, 101):
                (h, left, right), _, us = command(percent, pulses)
                print(f"{percent},{-percent * INNER_SWEEP_DEG / 100:.2f},{h:.8f},{left:.8f},{right:.8f},{us},{rear_ratio(percent * INNER_SWEEP_DEG / 100):.6f}")
            return
        if args.inner:
            limit = int(INNER_SWEEP_DEG)
            rows = [pose(i) for i in (args.angles or range(-limit, limit + 1))]
        else:
            horn_angles = args.angles or [MIN_HORN, *range(ceil(MIN_HORN), floor(MAX_HORN) + 1), MAX_HORN]
            rows = [(h, *wheel_angles(h)) for h in horn_angles]
    except ValueError as exc:
        parser.error(str(exc))
    print("horn_deg,left_wheel_deg,right_wheel_deg")
    for horn, left, right in rows:
        print(f"{horn:.8f},{left:.8f},{right:.8f}")


if __name__ == "__main__":
    main()
