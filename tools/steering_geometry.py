"""Calculate the nominal front-wheel angles of the 2026-12-08 CATIA linkage."""

import argparse
from math import atan2, cos, degrees, hypot, radians, sin


# Neutral joint centers from the STEP parts, in millimetres.
LEFT_PIVOT = (-67.0, 92.0)
RIGHT_PIVOT = (67.0, 92.0)
LEFT_TIE = (-58.417540407, 73.0)
RIGHT_TIE = (58.417540407, 73.0)
SERVO_AXIS = (0.0, 74.0)
HORN_PIN = (0.0, 60.0)
TIE_PUSHROD_PIN = (30.0, 59.0)
CAD_SWEEP_DEG = 32.0


def rotate(point, center, angle):
    x, y = point[0] - center[0], point[1] - center[1]
    c, s = cos(angle), sin(angle)
    return center[0] + x * c - y * s, center[1] + x * s + y * c


def wheel_angles(horn_deg):
    """Return signed left and right wheel angles in degrees. Positive is a left turn."""
    if not -CAD_SWEEP_DEG <= horn_deg <= CAD_SWEEP_DEG:
        raise ValueError(f"horn angle must be within ±{CAD_SWEEP_DEG:g}°")

    horn_angle = radians(horn_deg)
    horn_pin = rotate(HORN_PIN, SERVO_AXIS, horn_angle)
    tie_length = hypot(RIGHT_TIE[0] - LEFT_TIE[0], RIGHT_TIE[1] - LEFT_TIE[1])
    pushrod_length = hypot(TIE_PUSHROD_PIN[0] - HORN_PIN[0], TIE_PUSHROD_PIN[1] - HORN_PIN[1])

    def residual(left, right):
        a = rotate(LEFT_TIE, LEFT_PIVOT, left)
        b = rotate(RIGHT_TIE, RIGHT_PIVOT, right)
        dx, dy = b[0] - a[0], b[1] - a[1]
        midpoint = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        tie_angle = atan2(dy, dx)
        pin = rotate((midpoint[0] + 30.0, midpoint[1] - 14.0), midpoint, tie_angle)
        return hypot(dx, dy) - tie_length, hypot(pin[0] - horn_pin[0], pin[1] - horn_pin[1]) - pushrod_length

    left = right = horn_angle
    delta = 1e-6
    for _ in range(24):
        a, b = residual(left, right)
        if max(abs(a), abs(b)) < 1e-9:
            return degrees(left), degrees(right)
        al, bl = residual(left + delta, right)
        ar, br = residual(left, right + delta)
        j00, j10 = (al - a) / delta, (bl - b) / delta
        j01, j11 = (ar - a) / delta, (br - b) / delta
        det = j00 * j11 - j01 * j10
        left -= (j11 * a - j01 * b) / det
        right -= (j00 * b - j10 * a) / det
    raise RuntimeError("rigid linkage did not converge")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("horn_deg", nargs="*", type=float, help="Signed servo horn angles, positive left")
    args = parser.parse_args()
    samples = args.horn_deg or [-32, -30, -20, -10, 0, 10, 20, 30, 32]
    print("horn_deg,left_wheel_deg,right_wheel_deg")
    for horn in samples:
        left, right = wheel_angles(horn)
        print(f"{horn:.2f},{left:.4f},{right:.4f}")


if __name__ == "__main__":
    main()
