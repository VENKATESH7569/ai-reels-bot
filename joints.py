"""Planar joints in portrait scene units. No previous-frame state required."""

from math import sin, cos, pi, hypot


def hinge(root, end, length, bend):
    """Equal-length two-link chain with a fixed bend side and a reach limit."""
    dx, dy = end[0] - root[0], end[1] - root[1]
    distance = hypot(dx, dy)
    nx, ny = (dx / distance, dy / distance) if distance else (0, 1)
    half = min(distance / 2, length - 0.01)
    offset = bend * (length**2 - half**2) ** 0.5
    return (
        (root[0] + nx * half - ny * offset, root[1] + ny * half + nx * offset),
        (root[0] + 2 * nx * half, root[1] + 2 * ny * half),
    )


def stride(distance, side, step=54):
    """Foot relative to hips. Cancel horizontal travel through the support phase."""
    phase = (distance / (2 * step) + (0 if side == 1 else 0.5)) % 1
    swing = max(0.0, (phase - 0.56) / 0.44)
    lift = sin(pi * swing) ** 2
    x = step * (0.56 - 2 * phase + 2 * swing * swing * (3 - 2 * swing))
    return (x + side * 19, 396 - 23 * lift), 17 * sin(2 * pi * swing) * lift, phase


def rise(distance):
    return 3 * cos(2 * pi * distance / 54 - 0.6)


def arm_swing(distance, side):
    return -side * 27 * cos(pi * distance / 54 - 0.43)
