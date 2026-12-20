"""Shiva and Ganga. Original cut-paper sets and jointed shadow puppets."""

from functools import lru_cache
from math import cos, pi, sin
from random import Random

import skia as sk

import sudama_motion as g
from joints import hinge
from sudama_motion import at, blend, dot, ease, line, oval, path, rect

INK = "100d20"
GOLD = "ffc363"
LIGHT = "fff1b5"
BLUE = "83f8ff"
TAU = 2 * pi
SETS = [
    ("051935", "2a84a7", "ffcf84", 268, 365),
    ("060623", "312761", "ac5a79", 405, 410),
    ("461939", "e95f39", "ffde80", 391, 354),
    ("26225b", "db6682", "ffe49a", 342, 384),
    ("151045", "4f75b8", "ffd397", 128, 438),
    ("020e23", "266288", "ffac50", 275, 403),
    ("0a0621", "57305b", "fd9c57", 288, 482),
    ("100f35", "7c4183", "ffb473", 155, 372),
    ("082659", "29aaba", "fff1ab", 145, 340),
    ("852d41", "ff8642", "fff7a9", 325, 364),
]


def glow(x, y, r, c):
    dot(x, y, r, (c, "25" + c[-6:], "00" + c[-6:], x, y, r))


def pine(x, y, h, c):
    with at(x, y, h / 100):
        path(c, (-2, 0), (0, -106), (3, 0))
        for i in range(8):
            a = i * 9 - 100
            w = 6 + i * 2
            path(
                c,
                (0, a),
                (-w * 0.4, a + 15, -w, a + 23),
                (0, a + 18),
                (w, a + 24),
                (w * 0.4, a + 16, 0, a),
            )


def temple(x, y, size, c):
    with at(x, y, size):
        rect(-46, -52, 92, 52, c)
        for i in range(9):
            w = 40 - i * 4
            rect(-w, -58 - 8 * i, w * 2, 9, c, 3)
        dot(0, -128, 6, c)
        line((0, -132), (0, -159), 2, c)
        path(
            c, (0, -159), (29, -166, 25, -149, 45, -155), (18, -140, 18, -154, 0, -147)
        )


@lru_cache(2)
def backdrop(i, width, variant=None, place=""):
    old = getattr(g, "C", None)
    surf = sk.Surface(width, width * 16 // 9)
    g.C = surf.getCanvas()
    g.C.scale(width / 540, width / 540)
    rng = Random(120 + i if variant is None else variant)
    a, b, c, x, y = SETS[i]
    if variant is not None:
        x = rng.randint(92, 448)
        y = rng.randint(242, 408)
    rect(0, 0, 540, y, (a, b, 0, y))
    rect(0, y, 540, 960, (b, c, y, 568))
    glow(x, y, 334, "bb" + c)
    for _ in range(480):
        dot(rng.random() * 540, rng.random() * 410, rng.uniform(0.25, 1.2), "75fff5cc")
    if i != 1:
        for j in range(38):
            with at(x, y, 1, j * 360 / 38):
                path("13fffccb", (0, 0), (-rng.randint(4, 38), -720), (32, -720))
        dot(x, y, 81, ("fffdea", c, y - 44, y + 72))
        for r in (90, 94, 121, 151):
            oval(x, y, r, r, "62fff1ab", 0.9)
        for j in range(50):
            xx = rng.uniform(-50, 560)
            yy = rng.uniform(105, 490)
            oval(xx, yy, rng.uniform(10, 130), rng.uniform(0.6, 4), "22fff1bd")
        if place == "sky":
            for j in range(14):
                xx, yy = rng.randrange(540), rng.randrange(415, 750)
                for k in range(5):
                    oval(xx + 40 * k - 80, yy, 91, 21 + 18 * sin(k), "24fff6d5")
        elif place in ("sea", "grove"):
            for j in range(3):
                for k in range(9):
                    xx = k * 80 - 40
                    h = rng.randint(40, 141)
                    if place == "sea":
                        path(
                            ("43", "78", "ab")[j] + a,
                            (xx - 95, 590),
                            (xx, 560 - h + j * 29),
                            (xx + 122, 590),
                        )
                    else:
                        oval(xx, 580, 99, h + 110 - j * 49, ("44", "77", "ad")[j] + a)
            if place == "grove":
                for j in range(28):
                    xx = rng.uniform(0, 540)
                    pine(xx, 565, rng.uniform(32, 129), "9717152a")
        else:
            for layer in range(3):
                for k in range(-1, 7):
                    xx = k * 105 + rng.randint(-38, 38)
                    yy = (
                        495 + layer * 64 - rng.randrange(30, 135) - abs(270 - xx) * 0.25
                    )
                    w = rng.randint(117, 205)
                    tone = ["55" + a, "89" + a, "cd" + a][layer]
                    path(
                        tone,
                        (xx - w, 740),
                        (xx - w * 0.51, yy + 94),
                        (xx - w * 0.34, yy + 85),
                        (xx, yy),
                        (xx + w * 0.25, yy + 48),
                        (xx + w, 700),
                    )
                    path(
                        "380a1234",
                        (xx, yy),
                        (xx - 11, yy + 68),
                        (xx + 15, yy + 95),
                        (xx - 7, yy + 110),
                        (xx + w * 0.45, yy + 177),
                        (xx + w * 0.25, yy + 48),
                    )
                    if i not in (2, 7, 9):
                        path(
                            "aefff4d8",
                            (xx, yy),
                            (xx - w * 0.34, yy + 85),
                            (xx - 18, yy + 47),
                            (xx - 13, yy + 60),
                            (xx, yy + 15),
                            (xx + 23, yy + 48),
                            (xx + 16, yy + 27),
                            (xx + w * 0.25, yy + 48),
                        )
            for side in (-1, 1):
                for j in range(38):
                    xx = 270 + side * rng.uniform(92, 290)
                    yy = 663 - abs(xx - 270) * 0.34 + rng.uniform(-15, 20)
                    pine(xx, yy, rng.uniform(25, 120), INK)
        if i in (2, 3, 7, 9) and place not in ("sea", "sky"):
            for j in range(4):
                temple(
                    [0, 0, 420, 60, 0, 0, 0, 434, 0, 102][i] + j * 25 - 34,
                    552,
                    0.47 + 0.52 * (j == 1),
                    "29162f",
                )
        if place != "sky":
            path(
                INK, (-44, 560), (220, 708, 325, 607, 590, 553), (600, 990), (-50, 990)
            )
    g.C = old
    return surf.makeImageSnapshot()


def mandala(x, y, r, t):
    glow(x, y, r * 1.8, "dfffbc4a")
    with at(x, y, r / 100, t * 5):
        for j in range(28):
            with at(0, 0, 1, j * 360 / 28):
                path("abffe798", (0, -68), (-12, -82, 0, -110), (12, -82, 0, -68), w=1)
                dot(0, -115, 1.6, LIGHT)
        for n in (67, 72, 97, 120):
            oval(0, 0, n, n, "bfffeab3", 1.25)


def planet(t):
    with at(251, 482, 1 + 0.025 * t):
        glow(0, 0, 328, "ff5accff")
        dot(0, 0, 189, ("63f9ff", "1463a0", "061737", -54, -104, 270))
        for x, y, s in [
            (-85, -101, 0.81),
            (49, -64, 1.12),
            (-102, 5, 0.7),
            (81, 92, 0.38),
        ]:
            with at(x, y, s, 12):
                path(
                    "65a885",
                    (-51, -33),
                    (-26, -52),
                    (5, -38),
                    (26, -59),
                    (74, -20),
                    (57, 14),
                    (26, 5),
                    (16, 38),
                    (7, 24),
                    (-14, 87),
                    (-31, 39),
                    (-22, 18),
                    (-52, 3),
                )
        for j in range(15):
            y = sin(j * 31) * 150
            x = sin(j * 89 + t * 0.45) * 98
            path("8ce1ffff", (x - 46, y), (x + 6, y + 16, x + 53, y - 6), w=2 + j % 5)
        dot(0, 0, 189, ("00111133", "22181833", "ee050921", -40, -130, 300))
        oval(0, 0, 190, 190, BLUE, 3)


def current(points, t, w, rate=0.5):
    """Flow along a cubic, with breaking foam following its tangent."""
    a, b, c, d = points
    curve = (a, b + c + d)
    for col, m in [
        ("2220e4ff", 1.47),
        ("6652ebff", 1.14),
        ("108fc4", 1),
        ("79f5fb", 0.72),
        ("d9ffff", 0.32),
    ]:
        path(col, *curve, w=w * m)

    def pos(u):
        v = 1 - u
        return tuple(
            v**3 * p + 3 * v * v * u * q + 3 * v * u * u * r + u**3 * s
            for p, q, r, s in zip(*points)
        )

    for j in range(42):
        u = (j * 0.618 + t * rate * (0.8 + 0.065 * (j % 7))) % 1
        x, y = pos(u)
        v, z = pos(min(1, u + 0.05))
        dx = w * 0.51 * sin(j * 7)
        dy = w * 0.22 * cos(j * 13)
        line((x + dx, y + dy), (v + dx, z + dy), max(1, w * 0.034), "b3ffffff")


def spray(x, y, t, scale):
    for j in range(94):
        f = (t * 1.68 + j * 0.381) % 1
        dx = (1 - 2 * (j % 2)) * (45 + j % 13 * 10) * f
        dy = f * (f * 198 - 145 - 85 * sin(j * 47))
        dot(x + dx * scale, y + dy * scale, (1 - f) * (2 + j % 4) * scale, "d5e3ffff")


def hand(x, y, angle, side):
    with at(x, y, 1, angle, side):
        oval(0, -8, 8, 12, INK)
        for j, h in enumerate([23, 28, 26, 21]):
            line((j * 4 - 6, -11), (j * 5 - 8, -h), 3.8, INK)
        line((-4, -6), (-14, -16), 5, INK)
        oval(0, -9, 3, 4, GOLD, 1)
        rect(-8, 0, 16, 4, GOLD)


def limb(start, knee, end, size):
    for p, q, w in [(start, knee, size), (knee, end, size * 0.78)]:
        line(p, q, w + 2, "b56a38")
        line(p, q, w, INK)
    for v in (0.36, 0.43, 0.89):
        x, y = blend(start if v < 0.5 else knee, knee if v < 0.5 else end, v)
        dot(x, y, size * (0.51 if v < 0.5 else 0.4), GOLD)
        dot(x, y, size * (0.44 if v < 0.5 else 0.33), INK)


def face(t, shiva, tilt):
    with at(0, -193, 1, tilt):
        for side in [-1, 1]:
            with at(0, 0, 1, 0, side):
                for j in range(8):
                    f = sin(t * 2 + j * 0.45)
                    pts = (
                        (17, -22),
                        (52, 5, 18, 53, 63 + j * 5 + f * 12, 71 + j * 6 + f * 9),
                    )
                    path(INK, *pts, w=11)
                    path("825344", *pts, w=1)
        oval(0, -73, 25, 32, INK)
        for j in range(5):
            oval(0, -85 + j * 7, 23 + sin(j * 0.8) * 4, 8, "9e623c", 1.5)
        oval(0, -49, 23, 5, GOLD, 3)
        oval(0, -8, 39, 47, INK)
        path(
            "1b1429",
            (-32, -19),
            (-12, -32, 5, -23, 31, -22),
            (27, 15),
            (12, 35, 0, 36),
            (-20, 33, -30, 10),
        )
        for side in (-1, 1):
            with at(0, 0, 1, 0, side):
                oval(34, 14, 6, 11, GOLD, 2)
                dot(34, 25, 3, LIGHT)
                path("e4ac68", (5, -4), (14, -10, 25, -7), w=1.6)
                path(LIGHT, (6, 3), (14, 8, 23, 0), w=1.7)
                path("b48553", (31, -10), (28, 24, 5, 36), w=1)
        path("bd7356", (-7, 21), (0, 24, 7, 21), w=1.6)
        if shiva:
            for j in range(3):
                line((-14, -19 + j * 4), (14, -19 + j * 4), 2, LIGHT)
            oval(0, -15, 2.5, 8, "fb5427")
            path(
                LIGHT,
                (12, -79),
                (23, -54, 52, -60, 59, -88),
                (62, -45, 15, -39, 12, -79),
            )
        else:
            path(INK, (-27, 18), (0, 41, 28, 16), (19, 52, 1, 68), (-18, 54, -27, 18))
            line((0, -19), (0, -9), 3, GOLD)


def puppet(x, y, s, t, pose, progress=0, distance=0):
    divine = pose in ("lord", "bless", "free")
    kneeled = pose == "kneel"
    walk = pose == "walk"
    prayer = pose in ("tree", "kneel", "pray")
    phase = distance * pi / 68
    breath = sin(3 * t)
    bob = 3 * cos(2 * phase) if walk else 0
    with at(x, y + bob, s):
        if divine:
            with at(-109, 0, 1, 3):
                rect(-3, -244, 6, 408, GOLD)
                path(
                    GOLD,
                    (-31, -275),
                    (-34, -227, 34, -227, 31, -275),
                    (47, -213, -47, -213, -31, -275),
                )
                path(LIGHT, (0, -291), (-8, -257), (0, -240), (8, -257))
                path("ba391c", (-19, -189), (19, -206), (19, -189), (-19, -206))
        for side in (-1, 1):
            hip = (side * 16, 0)
            if kneeled:
                knee = (side * 45, 75)
                foot = (side * 101, 69)
            elif pose == "tree" and side == 1:
                knee = blend((47, 80), (88, 51), distance)
                foot = blend((36, 166), (5, 87), distance)
            elif walk:
                p = (distance / 136 + (0.5 if side == 1 else 0)) % 1
                f = max(0, (p - 0.5) * 2)
                foot = (
                    34 - 136 * p + 136 * ease(f),
                    165 - 28 * sin(pi * f) ** 2 - bob / s,
                )
                knee, foot = hinge(hip, foot, 89, -1)
            else:
                foot = ((side * 54 if pose != "tree" else -6), 166)
                knee, foot = hinge(hip, foot, 86, -side)
            limb(hip, knee, foot, 33)
            with at(*foot, 1, 0, 1 if walk else side):
                path(
                    INK, (-10, -9), (9, -8), (14, 3, 30, 4), (35, 13, 24, 13), (-10, 13)
                )
                line((-11, -4), (10, -4), 3, GOLD)
            path(
                "692434",
                (0, -14),
                (side * 35, -13),
                (knee[0] + side * 17, knee[1] - 6),
                (knee[0], knee[1] + 7),
                (0, 46),
            )
            line((side * 18, 9), knee, 2, GOLD)
        sway = 12 * sin(t * 3)
        path(
            "c54a27",
            (-24, -10),
            (-86, 4, -91, 84 + sway, -168, 48 + sway),
            (-123, 103 + sway, -57, 51, -19, 0),
        )
        with at(0, 0, 1, (-9 * progress if kneeled else 0) + breath * 0.65):
            rect(-18, -174, 36, 58, INK)
            path(
                INK,
                (-31, 6),
                (-24, -72, -87, -128, -45, -138),
                (0, -147),
                (45, -138),
                (88, -122, 23, -66, 31, 6),
            )
            for side in [-1, 1]:
                with at(0, 0, 1, 0, side):
                    path("794633", (2, -85), (31, -82, 40, -93), w=1.6)
                    path("f8a243", (0, -17), (22, -12, 36, -23), (32, -9), (0, -5))
            face(t, divine, breath * 2 + progress * 4)
            for j in range(25):
                f = j / 24
                dot(
                    -42 + 84 * f, -132 + sin(f * pi) * 72, 3.9, GOLD if j % 3 else LIGHT
                )
            if divine:
                path(
                    "448495",
                    (-32, -151),
                    (-29, -109, 52, -105, 45, -145),
                    (38, -165, 57, -175, 59, -149),
                    w=8,
                )
                dot(56, -153, 2, LIGHT)
            for side in (-1, 1):
                root = (side * 49, -121 + breath * 2)
                angle = side * 161
                if prayer:
                    end = (side * (8 + 39 * (1 - progress)), -82 - 38 * progress)
                    angle = -side * (1 - progress) * 33
                elif walk:
                    end = (
                        side * 46 + 48 * side * sin(phase),
                        -5 - 20 * abs(sin(phase)),
                    )
                elif divine and side < 0:
                    end = (-113, -81)
                    angle = -18
                elif divine:
                    end = (76 + 25 * progress, -6 - 136 * progress)
                    angle = 166 * (1 - progress)
                else:
                    end = (side * 65, -9)
                elbow, end = hinge(root, end, 65, side)
                if prayer:
                    elbow = (side * (73 - 6 * progress), -58)
                if divine and side == 1:
                    elbow = (98, -62)
                limb(root, elbow, end, 23)
                hand(*end, angle, side)
            rect(-35, -11, 70, 11, GOLD, 4)
            dot(0, -6, 11, GOLD)
            dot(0, -6, 6, "b92724")


def chariot(x, y, t):
    with at(x, y, 0.79):
        puppet(-69, -59, 0.48, t, "ride")
        path(
            "3a1725", (-136, -99), (-123, -49, -31, -51, -2, -94), (-14, -3), (-109, -3)
        )
        path(GOLD, (-136, -99), (-123, -49, -31, -51, -2, -94), w=5)
        line((-44, -60), (166, -105), 2, INK)
        line((-18, -20), (121, -48), 7, INK)
        with at(-66, -9, 1, t * 239):
            dot(0, 0, 38, INK)
            for j in range(14):
                line((0, 0), (34 * cos(j * TAU / 14), 34 * sin(j * TAU / 14)), 2, GOLD)
            oval(0, 0, 34, 34, GOLD, 3)
            dot(0, 0, 7, GOLD)
        with at(100, -47 + sin(15 * t) * 4):
            for side in [-1, 1]:
                for j in [-1, 1]:
                    h = side * 35
                    v = sin(7.5 * t + side * 1.2) * j
                    limb(
                        (h, 0), (h + v * 24, 34), (h + v * 40, 70 - 22 * max(0, v)), 10
                    )
            oval(0, 0, 60, 27, INK)
            path(
                INK,
                (12, -18),
                (50, -69),
                (50, -91),
                (66, -74),
                (93, -44),
                (84, -30),
                (60, -42),
                (50, 6),
            )
            path(GOLD, (30, -39), (39, -22, 57, -24), w=4)
            dot(68, -57, 2, LIGHT)
            path(
                INK,
                (-42, -12),
                (-78, -35, -74, 19, -104, 18 + sin(10 * t) * 10),
                (-70, 33, -60, -4, -43, 3),
            )


def stage(i, u, t):
    if i == 1:
        planet(u)
        current(((33, -50), (500, 40), (98, 96), (205, 173 + 119 * u)), t, 69, 1)
        glow(220, 290, 160, "bbe7ffff")
    if i in (0, 4, 5, 6):
        size = [1.64, 0, 0, 0, 0.84, 0.97, 2.08][i]
        y = [671, 0, 0, 0, 462, 461, 812][i]
        top = y - size * 295
        mandala(270, y - 188 * size, 128 * size, t)
        puppet(270, y, size, t, "lord", 0.04 + 0.04 * sin(t * 2))
        if i == 6:
            for j in range(4):
                with at(270, top + 47, 1, t * 67 + j * 90):
                    current(((0, 10), (121, -121), (146, 64), (42, 59)), t, 12)
            return
        fall = ease((u - 0.46) / 0.32) if i == 4 else 1
        w = 87 + 15 * sin(t * 6)
        for side in (-1, 1):
            current(
                (
                    (270 + side * 147, -130),
                    (270 + side * 235, -25),
                    (270 + side * 22 + sin(t * 5) * 32, top * fall * 0.52),
                    (270, -52 + (top + 52) * fall),
                ),
                t,
                w,
                1.3,
            )
        if fall > 0.95:
            spray(270, top, t, 1.1)
            glow(270, top, 98, "ddbcffff")
        if i == 4 and u < 0.55:
            with at(
                266,
                70 + 87 * ease(u * 2),
                0.6 * (1 - ease((u - 0.43) * 8)),
                sin(4 * t) * 8,
            ):
                mandala(0, -47, 94, t)
                path(
                    "144473",
                    (-16, -30),
                    (-39, 12, -29, 80, -123, 132),
                    (92, 93, 52, -5, 20, -30),
                )
                oval(0, -53, 23, 30, INK)
                path(GOLD, (-21, -69), (0, -111), (21, -69))
                for d in [-1, 1]:
                    limb((14 * d, -18), (52 * d, 4), (89 * d, -21), 12)
                    line((d * 5, -14), (d * 61, 76), 4, BLUE)
    if i == 2:
        dist = 226 * ease(u * 1.68)
        x = 61 + dist
        for j in range(25):
            oval(406 + 57 * cos(13 * j), 624 - j * 0.87, 22, 8, "8c6c66")
        if u < 0.60:
            puppet(x, 510, 0.71, t, "walk", distance=dist / 0.71)
        else:
            puppet(x, 510, 0.71, t, "pray", ease((u - 0.6) * 5))
        for j in range(40):
            p = (t * 0.32 + j * 0.37) % 1
            dot(410 + 42 * sin(j + t), 603 - p * 220, 3 * (1 - p), LIGHT)
        glow(407, 600, 113, "99ff9348")
    if i in (3, 7):
        reveal = ease((u - (0.55 if i == 3 else 0.68)) * 4)
        mandala(372, 287, 109 * reveal + 0.1, t)
        if reveal:
            puppet(
                372,
                299 + 158 * reveal,
                0.82 * reveal,
                t,
                "bless",
                ease((reveal - 0.25) * 1.6),
            )
            glow(372, 270, 160, "70ffcc66")
        if i == 3:
            puppet(
                142, 497, 0.76, t, "tree", ease((u - 0.12) * 3.8), ease((u - 0.17) * 5)
            )
        else:
            puppet(153, 565, 0.96, t, "kneel", ease(u * 2))
        for j in range(9):
            x = 13 + 67 * j
            dot(x, 661, 9, "963726")
            oval(x, 651, 3, 7 + 2 * sin(j + t * 10), LIGHT)
            glow(x, 650, 31, "bbffa21a")
    if i == 8:
        mandala(160, 288, 101, t)
        puppet(160, 413, 0.70, t, "free", ease(u * 3))
        f = ease((u - 0.14) * 3.3)
        if f:
            current(((164, 210), (320, 168), (431, 244), (333, 501)), t, 28 * f)
            spray(333, 502, t, 0.60 * f)
            for j in range(9):
                oval(
                    321,
                    516,
                    140 - j * 10,
                    33 - j * 2,
                    ("125798" if j == 0 else "8ce1ffff"),
                    0 if j == 0 else 2,
                )
        for j in range(-3, 4):
            a = ease((u - 0.49 - 0.025 * j) * 4)
            if a:
                current(
                    (
                        (322 + j * 19, 534),
                        (305 + j * 27, 583),
                        (233 + j * 59, 608),
                        (251 + j * 97, 798),
                    ),
                    t,
                    16 * a,
                )
    if i == 9:
        x = 54 + 535 * ease(u * 1.56)
        current(((-50, 671), (122, 564), (225, 725), (x - 61, 618)), t, 35)
        chariot(x, 565, t)
        f = ease((u - 0.25) * 1.4)
        if f:
            for j in range(5):
                xx = 264 + (j - 2) * 72
                yy = 609 - (272 + 54 * sin(j * 5)) * f
                glow(xx, yy, 65, "ffffefac")
                dot(xx, yy, 7, LIGHT)
                path(
                    "abfff5bc",
                    (xx - 7, yy + 9),
                    (xx, yy + 1, xx + 7, yy + 9),
                    (xx + 12, yy + 48),
                    (xx, yy + 59),
                    (xx - 12, yy + 48),
                )
                line((xx, yy + 40), (xx, yy + 95), 2, "78ffecad")
            for j in range(33):
                yy = 665 + j * 8
                oval(265, yy, 420, 9, "aa0e627c")
                oval(269 + 100 * sin(j + t), yy, 50 + 20 * cos(j), 1.2, "d6ffe090")


def render_beat(i, u, t, width=720):
    surf = sk.Surface(width, width * 16 // 9)
    old = getattr(g, "C", None)
    try:
        g.C = surf.getCanvas()
        bg = backdrop(i, width)
        g.C.scale(width / 540, width / 540)
        with at(270, 410, 1 + 0.13 * (1 - u if i in (0, 4, 8) else u)):
            g.C.translate(-270, -410)
            g.C.drawImageRect(bg, sk.Rect.MakeWH(540, 960))
            stage(i, u, t)
            for j in range(96):
                x = (j * 77.47 + 22 * sin(t * 0.8 + j)) % 540
                y = 765 - (j * 53.3 + t * (12 + 7 * (j % 6))) % 806
                dot(x, y, 1.3 + sin(t * 3 + j), "99fffbbb" if i != 5 else BLUE)
        rect(0, 651, 540, 330, ("00100d20", "f0080519", 651, 785))
        rect(0, 0, 540, 160, ("85050718", "00051023", 0, 160))
        foreground(i, t)
        return surf.makeImageSnapshot()
    finally:
        g.C = old


def foreground(i, t):
    # Underlit proscenium, with a distinct foreground for each location.
    if i == 7:
        for x in (8, 532):
            rect(x - 15, 0, 30, 700, INK)
            for y in (143, 169, 547, 575):
                rect(x - 26, y, 52, 12, INK, 3)
                line((x - 22, y + 2), (x + 22, y + 2), 1, GOLD)
        for j in range(9):
            x = 34 + 59 * j
            y = 113 + 39 * sin(j * pi / 8)
            path(INK, (x - 32, y - 6), (x, y + 21, x + 32, y - 6), w=5)
            line((x, y), (x, y + 10), 2, INK)
            dot(x, y + 12, 5, GOLD)
    if i in (2, 7, 9):
        for side in (-1, 1):
            with at(270, 0, 1, 0, side):
                path(
                    INK,
                    (272, 395),
                    (214, 230, 290, 147, 12, 74),
                    (204, 83, 228, 126, 271, 183),
                )
                for j in range(40):
                    x = 12 + 6.6 * j
                    y = 77 + 0.0017 * x * x + 24 * sin(j * 32)
                    with at(x, y, 1, 23 * sin(j + t * 2)):
                        path(INK, (0, -22), (-33, 12, 0, 46), (21, 14, 0, -22))
                        line((0, 0), (0, 29), 1, "5c3825")
    if i in (0, 1, 4, 5, 6, 8, 9):
        for j in range(34):
            y = 766 + 6 * j
            x = 260 + 152 * sin(5 * j + t * 0.9)
            oval(x, y, 172 + 100 * cos(j), 10, "35267d9c")
            oval(x, y, 100 + 76 * sin(j), 1, "487cecff")
    for j in range(24):
        x = 270 + (-1) ** j * (115 + j * 8)
        y = 980 - j * 5 + 9 * sin(j * 5)
        with at(x, y, 0.75 + sin(j) * 0.19, 28 * sin(j + t * 0.8)):
            path("080917", (0, 59), (-54, -10, 0, -95), (43, -24, 0, 59))
            line((0, -85), (0, 30), 1, "533244")
    for side in (-1, 1):
        with at(270, 0, 1, 0, side):
            for j in range(6):
                x = 218 - j * 22
                y = 888 + 22 * sin(j + t)
                dot(x, y, 4, "e39542")
                glow(x, y, 37, "99ff9132")
