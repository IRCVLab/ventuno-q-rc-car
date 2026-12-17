"""RC v1 steering geometry in mm and degrees. Positive angles turn left.

Supply horn angles, or run without arguments for a horn-indexed LUT.
Use --inner for inside-wheel input or its one-degree sweep if no angles are supplied.
The CAD sweep does not give measured PWM or mechanical limits.
"""
import argparse
from math import acos, atan2, ceil, cos, degrees, dist, floor, isfinite, radians, sin

LEFT_PIVOT, RIGHT_PIVOT = (-67.0, 92.0), (67.0, 92.0)
LEFT_TIE, RIGHT_TIE = (-58.417540407, 73.0), (58.417540407, 73.0)
SERVO_AXIS = (2.0, 78.5)
HORN_PIN = (0.1295405772415592, 69.2879762512348)
TIE_PUSHROD_PIN = (30.0, 59.0)
INNER_SWEEP_DEG = 42.0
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inner", action="store_true", help="supply inside wheel angles")
    parser.add_argument("angles", nargs="*", type=float, help="signed degrees, positive left")
    args = parser.parse_args()
    try:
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
