"""Narasimha shadow theatre, timed to each narrated beat. No publishing or network calls."""

from functools import lru_cache
from math import atan2, cos, degrees, exp, pi, sin

import skia as sk

import sudama_motion as g
from joints import hinge, stride
from sudama_motion import at, blend, dot, ease, line, oval, path, rect

I = "100e1b"
D = "281320"
G = "eb9e42"
L = "ffe09a"
A = "a85024"
R = "9b2831"


def step(a, b):
    return ease((t - a) / (b - a))


@lru_cache(maxsize=12)
def wash(width, height, gradient):
    surface = sk.Surface(width, height)
    surface.getCanvas().drawPaint(g.paint(gradient))
    return surface.makeImageSnapshot()


def field(x, y, w, h, gradient):
    tex = wash(w, h, gradient)
    g.C.drawImageRect(tex, sk.Rect.MakeXYWH(x, y, w, h))


def glow(x, y, r, col="ffb750", strength="95"):
    tex = wash(256, 256, (strength + col, "25" + col, "00" + col, 128, 128, 128))
    g.C.drawImageRect(tex, sk.Rect.MakeXYWH(x - r, y - r, 2 * r, 2 * r))


def rim(c, *pts, w=1.4):
    path(c, *pts)
    path(G, *pts, pts[0], w=w)


def medallion(x, y, r):
    dot(x, y, r, I)
    oval(x, y, r, r, G, 1.4)
    dot(x, y, r * 0.58, A)
    dot(x, y, r * 0.28, L)


def crown(s=1):
    with at(0, -28, s):
        rim(
            ("81351c", I, -72, 3),
            (-41, 8),
            (-38, -7),
            (-30, -15),
            (-29, -33),
            (-22, -39),
            (-20, -48),
            (0, -69),
            (20, -48),
            (22, -39),
            (29, -33),
            (30, -15),
            (38, -7),
            (41, 8),
            (0, 0),
        )
        for y, r in [(-6, 38), (-14, 32), (-31, 28), (-39, 22)]:
            path(G, (-r, y), (0, y - 8, r, y), w=2)
            for j in range(-4, 5):
                dot(j * r / 5, y - 4 + 3 * (j / 5) ** 2, 1.1, L)
        for j in range(-2, 3):
            with at(11 * j, -19, 1, j * 9):
                oval(0, -5, 4, 7, G, 1)
                dot(0, -5, 1.6, L)
        path(G, (-12, -45), (0, -65), (12, -45), (0, -36))
        medallion(0, -48, 6)
        medallion(0, -9, 8)
        medallion(0, -73, 5)


def face(boy, nod, speak=False, sage=False):
    with at(0, 0, 1.12 if boy else 1, nod):
        for j in range(10):
            dot(-25 + 6 * sin(j * 2), -24 + j * 8, 13 + 3 * sin(j), I)
        if boy:
            dot(-13, -33, 21, I)
            dot(-17, -55, 12, I)
            line((-27, -47), (-6, -45), 3, G)
        jaw = (3 + 3 * sin(t * 18)) if speak else 0
        rim(
            I,
            (-21, 30),
            (-36, -25),
            (7, -43),
            (27, -32),
            (33, -16),
            (31, -7),
            (39, 3),
            (32, 5),
            (31, 10),
            (34, 13),
            (30, 16 + jaw),
            (29, 25 + jaw),
            (24, 29 + jaw),
            (12, 28 + jaw),
            (8, 42),
        )
        if not boy:
            crown()
        else:
            for j in range(8):
                dot(-30 + j * 8, -24 - 12 * sin(j * 0.45), 8, I)
        path(G, (10, -12), (20, -14, 30, -9), w=2)
        if sin(t * 3) < 0.985:
            path(L, (14, -6), (27, -8), (25, -3))
        line((29, -20), (30, -12), 2, L)
        if sage:
            path("e9cba0", (1, 1), (22, 20), (36, 12), (50, 36, 20, 72), (-9, 40))
        elif not boy:
            path("56211b", (33, 7), (12, 4, 12, 25, -13, 16), (2, 30, 21, 13, 33, 12))
            path(G, (33, 7), (14, 6, 14, 25, -12, 16), w=1.4)
            path(I, (10, 25), (30, 21), (22, 39))
        with at(-7, 6, 1, 6 * sin(4 * t)):
            oval(0, 7, 6, 11, G, 1.7)
            medallion(0, 19, 4)


def limb(root, target, bend, length, width, kind="feet", angle=0):
    joint, end = hinge(root, target, length, bend)
    for a, b, w in [(root, joint, width), (joint, end, width * 0.76)]:
        line(a, b, w + 2, A)
        line(a, b, w, I)
        with at(*blend(a, b, 0.77), 1, degrees(atan2(b[1] - a[1], b[0] - a[0]))):
            for i in (-4, 0, 3):
                line((i, -w * 0.5), (i, w * 0.5), 2, G if i else L)
    if kind == "feet":
        with at(*end, 1, angle):
            path(I, (-9, -7), (7, -7), (17, 2), (32, 5), (34, 11), (-10, 11))
        return
    with at(*end, 1, angle):
        if kind == "fist":
            rect(-5, -12, 26, 25, I, 7)
            for j in range(4):
                line((13, -9 + 6 * j), (20, -8 + 6 * j), 1, A)
        else:
            oval(6, 0, 12, 8, I)
            for j in range(4):
                a = (j - 1.5) * (3 if kind == "pray" else 6)
                x = 28 - abs(j - 1) * 3 if kind != "point" or j == 0 else 16
                line((9, (j - 1.5) * 3.7), (x, a), 4, I)
                if kind == "claw":
                    path(L, (x - 2, a - 2), (x + 9, a - 1, x + 10, a + 9), (x, a + 2))
            line((3, -4), (12, -13), 5, I)


def body(boy=False):
    # Brocade, crossed sash, gold collar and strings of pierced beads.
    rim(
        (D, I, 44, 166),
        (-16, 24),
        (14, 24),
        (18, 43),
        (46, 54),
        (49, 80),
        (28, 148),
        (-29, 150),
        (-47, 81),
        (-46, 55),
        (-17, 42),
    )
    for j in range(3):
        path(G, (-35, 52), (-14, 97 + 16 * j, 34, 54), w=1.6)
    medallion(-2, 88, 5)
    path(
        ("ef9937", "71321c", 50, 150) if boy else ("ce4929", "6e1d28", 50, 150),
        (-38, 49),
        (28, 131),
        (23, 144),
        (-46, 64),
    )
    for j in range(9):
        dot(-38 + 7 * j, 59 + 9 * j, 1.4, L)
    rim(("682027", I, 147, 248), (-29, 139), (28, 139), (45, 201), (8, 235), (-46, 209))
    for j in range(-4, 5):
        path(A, (j * 5, 148), (j * 6, 178, j * 9, 206 - abs(j) * 2), w=1.35)
    rect(-34, 139, 68, 10, G, 3)
    medallion(0, 144, 9)
    for j in range(2):
        path(
            "a73528" if not j else "f4ae42",
            (-28, 144),
            (-65, 140, -64, 202, -119 + 9 * j, 181 + 14 * sin(3 * t + j)),
            (-74, 235 + 12 * sin(t * 4), -53, 158, -26, 158),
        )


def human(
    x,
    y,
    s,
    d=1,
    mode="royal",
    nod=0,
    arm=(81, 148),
    hand="open",
    angle=30,
    lean=0,
    travel=0,
    kneel=0,
    talk=False,
    sage=False,
):
    boy = mode == "child"
    with at(x, y, s, 0, d):
        g.fit_cast(-98,-140,142,330)
        for sign in (-1, 1):
            foot, turn, _ = stride(travel, sign)
            dst = blend((foot[0], foot[1] - 82), (-63 + sign * 9, 302), kneel)
            limb((sign * 15, 150 + 100 * kneel), dst, -1, 86, 34, "feet", turn)
        with at(0, 148 + 100 * kneel, 1, lean), at(0, -148):
            praying = hand == "pray"
            if not praying:
                limb((27, 60), (47, 174 + 4 * sin(t * 4)), 1, 64, 21, "open", 74)
            body(boy)
            face(boy, nod, talk, sage)
            if praying:
                for j in (1, -1):
                    limb(
                        (j * 25, 57),
                        (74 + 6 * j, 61 + 5 * sin(t * 2)),
                        1,
                        58,
                        18,
                        "pray",
                        -83,
                    )
            else:
                limb((-24, 63), arm, 1, 72, 25 if not boy else 19, hand, angle)
            medallion(-25, 61, 14 if not boy else 9)


def aureole(x, y, r):
    glow(x, y, r * 2, "ffbf42", "dc")
    with at(x, y, r / 100, t * 5):
        for j in range(48):
            with at(0, 0, 1, j * 7.5):
                path("65ffed9c", (0, -(150 if j % 2 else 125)), (-4, -98), (4, -98))
                dot(0, -105, 1.8, L)
        for n in [85, 91, 97]:
            oval(0, 0, n, n, L, 1)


def lion(roar, calm):
    for j in range(36):
        with at(0, 0, 1, j * 10 + 3 * sin(4 * t + j * 0.6)):
            size = 94 + 13 * sin(7 * j) + 8 * cos(2 * t + j) + 9 * roar
            rim(
                ("36101c", "9d431d", 34, 105),
                (-16, 35),
                (-23, 71, 9, 71, -8, size),
                (14, 74, 18, 46, 14, 35),
                w=0.9,
            )
    oval(0, 0, 57, 62, I)
    crown(1.22)
    jaw = roar * 21
    oval(0, 32 + jaw, 26, 19, D)
    oval(0, 34 + jaw, 18, 9, R)
    for d in (-1, 1):
        with at(0, 0, 1, 0, d):
            path("a04a1e", (0, -30), (40, -27), (53, 6), (27, 30), (12, 4))
            path(I, (6, -10), (42, -23), (28, 1), (17, 0))
            path(L, (10, -8 + 6 * calm), (32, -14 + 7 * calm), (22, -2 + calm * 4))
            dot(20, -8 + 5 * calm, 2, I)
            path(G, (8, -13), (40, -25), w=2)
            if roar > 0.08:
                path(L, (13, 33), (20, 34), (15, 36 + roar * 13))
            oval(13, 23, 17, 14, ("ffcc76", "b66235", 12, 35))
            for j in range(3):
                path(G, (19, 20 + j * 5), (34, 18 + j * 6, 56, 21 + j * 8), w=1)
    path(I, (-14, 11), (14, 11), (0, 23))
    path(L, (-6, -30), (-5, -15, 0, -14), (6, -15, 6, -30), w=2.3)
    dot(0, -24, 2, R)


def deity(x, y, s, spread=0, roar=0, calm=0, bless=0, walk=0, slay=0, lap=False):
    with at(x, y, s):
        g.fit_cast(-174,-176,174,342)
        aureole(0, 0, 144)
        for d in (-1, 1):
            with at(0, 0, 1, 0, d):
                foot = (59 + walk * 12 * d, 308 + walk * 15 * d)
                limb((16, 146), foot, -1, 90, 36)
                top = (130 + 9 * sin(t * 2), -26 - 24 * spread + 7 * cos(t * 3))
                limb((32, 63), top, 1, 81, 25, "open", -92)
                with at(top[0], top[1] - 45):
                    if d == 1:
                        path(
                            L,
                            (-12, -18),
                            (22, -25, 25, 4, 4, 9),
                            (0, 22),
                            (-8, 6),
                            (-21, -4, -12, -18),
                        )
                        oval(2, -6, 8, 9, A, 2)
                        path(A, (-9, -15), (16, 1), w=2)
                    else:
                        with at(0, 0, 1, t * 87):
                            for j in range(16):
                                with at(0, 0, 1, j * 22.5):
                                    path(L, (0, -33), (-5, -20), (4, -20))
                            for r in (11, 20, 23):
                                oval(0, 0, r, r, L, 2)
        with at(0, 0, 1.32):
            g.C.scale(1, 0.8)
            body()
        for d in (-1, 1):
            with at(0, 0, 1, 0, d):
                h = (98 + spread * 87, 179 - 91 * spread + 8 * sin(t * 2))
                if d < 0:
                    h = blend(h, (154, 117), bless)
                if d > 0:
                    h = blend(h, (34, 155), slay)
                if not lap:
                    limb(
                        (43, 65),
                        h,
                        1,
                        81,
                        32,
                        "open" if calm else "claw",
                        58 - 41 * spread - 53 * bless + 45 * slay,
                    )
                medallion(43, 65, 15)
                for i in range(11):
                    a = i / 10
                    dot(
                        43 * (1 - a**2), 67 + 72 * a, 5, "fdf1b5" if i % 4 else "b92228"
                    )
        with at(0, 0, 1, calm * -9 + sin(2 * t) * 3):
            lion(roar, calm)


def backdrop():
    dusk = step(48, 54)
    rect(-100, -100, 740, 1180, I)
    sky = 600 if dusk else 396
    if g.set_scene:
        g.set_scene()
    else:
        field(
            0,
            0,
            540,
            658,
            ("ffdf86" if t < 50 else "ff964e", "b84a24", "251329", 270, sky, 484),
        )
    for j in range(17):
        x = j * 36 - 25
        y = 585 - 35 * sin(j * 3) - 28 * cos(j)
        for k in range(6):
            rect(x - 21 + 3 * k, y - k * 9, 44 - 6 * k, 140, "6e3929")
        dot(x, y - 57, 3, G)
    if 49.8 < t < 55:
        g.sun(273, 399 + dusk * 180, 73)
        for i in range(9):
            x = (i * 34 - 240 + 120 * (t - 50)) % 800 - 110
            y = 400 + sin(i) * 45 - 10 * (t - 50)
            path(
                I,
                (x - 11, y + 6 * sin(t * 9 + i)),
                (x, y),
                (x + 12, y + 6 * sin(t * 9 + i)),
                w=1.6,
            )
    for d in (-1, 1):
        with at(270, 0, 1, 0, d):
            for j in range(4):
                x = 154 + 45 * j
                rect(x, 0, 17 + j * 9, 655, ("3b1722", "7c3324", 80, 600))
                for z in (166, 188, 530, 600, 632):
                    rect(x - 6, z, 29 + j * 9, 6, "b36336")
            path(
                I,
                (0, 0),
                (0, 62),
                (46, 121, 129, 85, 153, 178),
                (224, 179, 226, 246, 237, 276),
                (237, 659),
                (329, 659),
                (330, 0),
            )
            for k in (0, 7, 16):
                path(
                    G,
                    (0, 61 + k),
                    (46, 120 + k, 129, 84 + k, 153, 177 + k),
                    (224, 178 + k, 226, 245 + k, 237, 275 + k),
                    w=1.6,
                )
            for i in range(12):
                x = 14 + i * 13
                y = 81 + 100 * (i / 13) ** 2 + 13 * sin(i / 4)
                dot(x, y, 3, A)
            for j in range(3):
                x = 185 + 31 * j
                y = 236 + 86 * j
                with at(x, 0, 1, 2.1 * sin(t * 1.4 + j)):
                    line((0, 0), (0, y), 1, I)
                    path(I, (-14, y), (14, y), (8, y + 10), (-8, y + 10))
                    glow(0, y, 43)
                    oval(0, y - 6, 3, 7 + sin(t * 12 + j) * 2, L)
    field(-100, 650, 800, 400, ("511f22", "0a0b17", 0, 155))
    for k in range(7):
        line((0, 655 + k * k * 3), (540, 655 + k * k * 3), 1.5, "975031")
    oval(270, 668, 249, 9, "90140c13")


def pillar(center, split=0):
    with at(center, 0):
        for side in (-1, 1):
            with at(side * split * 220, 0, 1, -15 * split, side):
                g.C.save()
                g.C.clipRect(sk.Rect.MakeXYWH(0, -20, 100, 700))
                rect(-67, -30, 134, 690, D)
                # Carved relief built on the runner without local artwork.
                for row in range(11):
                    y = row * 53 + 18
                    for x in [0, 25, 50]:
                        path(A, (x, y - 18), (x + 12, y), (x, y + 18), (x - 12, y))
                        medallion(x, y, 6)
                    line((0, y + 24), (72, y + 24), 2, G)
                for x in [2, 60, 67]:
                    line((x, 0), (x, 642), 2, A)
                rect(-72, -20, 144, 680, "65341012")
                for j in [5, 135, 156, 510, 544, 596, 626, 643]:
                    rect(-77, j, 154, 10, I)
                    rect(-77, j, 154, 2, G)
                for j in range(7):
                    with at(10 * j, 556, 0.63):
                        path(G, (-7, 0), (0, 34), (7, 0))
                g.C.restore()
        if 25 < t < 36.45:
            glow(0, 316, 70 + step(32, 36) * 390, "ffcc65", "cc")
            pts = [
                (sin(j * 3) * 9, 653 - j * 29)
                for j in range(2 + int(21 * step(25, 35)))
            ]
            for w, col in [(15, "65ef6025"), (6, G), (2, L)]:
                path(col, *pts, w=w)


def bits(age):
    if age < 0 or age > 2.4:
        return
    for n in range(78):
        x = 270 + sin(n * 1.33) * age * (60 + 13 * (n % 21))
        y = 380 + cos(n * 13) * 118 - age * (130 + n % 11 * 34) + 280 * age**2
        with at(x, y, 1, n * 77 + age * 270):
            a = n % 8 + 2
            path(I, (0, -a), (a * 1.45, 2), (-1, a), (-a, 0))
            line((-a, 0), (0, -a), 1, G)


def shot():
    backdrop()
    w = sin(3 * t)
    if t < 2.09:
        with at(185, 310, 1.92):
            body()
            face(False, -9 + 24 * step(0.1, 1.3), True)
            limb((-19, 64), (103, 84 - 61 * step(0.2, 0.9)), 1, 62, 21, "point", -26)
    elif t < 6.42:
        human(
            133,
            278,
            1.15,
            1,
            nod=17 + 6 * w,
            arm=(100, 90 + 32 * w),
            hand="point",
            angle=18,
            lean=5 * step(2, 4),
        )
        human(389, 434, 0.67, -1, "child", -9 - 20 * step(3, 6), hand="pray")
    elif t < 9.97:
        aureole(271, 321, 154)
        for d in [-1, 1]:
            for n in range(4):
                with at(270 + d * (130 + n * 51), 419 + n * 23, 0.72, 0, -d):
                    human(
                        0,
                        0,
                        1,
                        nod=40,
                        hand="pray",
                        lean=20 + 28 * step(6.5 + n * 0.28, 8.5 + n * 0.28),
                    )
        human(252, 317, 1, nod=-7, arm=(92, 103 - 160 * step(6.4, 8.8)), angle=-87)
    elif t < 13.7 or 15.5 <= t < 19.94 or t >= 79.1:
        a = step(10, 12) if t < 14 else step(15.5, 18.7) if t < 20 else step(79, 82.4)
        aureole(225, 347, 159)
        human(
            187,
            333,
            2.09,
            1,
            "child",
            13 - 36 * a + 3 * w,
            hand="pray",
            talk=t < 20 or t > 81,
        )
    elif t < 15.5:
        human(
            186,
            337,
            2.5,
            nod=12 + 4 * w,
            arm=(98, 88 - 34 * w),
            hand="point",
            angle=-10,
            talk=True,
        )
    elif t < 26.1:
        a = step(23.15, 24.78)
        b = step(24.78, 25.12)
        q = step(25.25, 25.98)
        pillar(385)
        human(
            147 - 37 * a + 78 * b - 41 * q,
            258,
            1.26,
            nod=7 - 13 * a + 7 * b,
            arm=blend(blend((103, 74 + 6 * w), (-88, 17), a), (109 - 38 * q, 66), b),
            hand="point" if t < 23.15 else "fist",
            angle=-3,
            lean=-10 * a + 20 * b - 14 * q,
            talk=t < 22.4,
        )
        bits(t - 25.12)
    elif t < 29.8:
        pillar(270)
        for d in [-1, 1]:
            human(
                270 + d * (124 + 67 * step(26, 28)),
                410,
                0.8,
                -d,
                nod=-26,
                arm=(36, 11 + 13 * w),
                lean=-16 * step(26, 27),
            )
        bits(t - 26.1)
    elif t < 34.44:
        with at(240, 398, 2.4, 0, 1 if t < 32 else -1):
            body()
            face(False, -5 + 17 * sin(t * 3))
            limb((-22, 63), (43 + 9 * w, 34 + 14 * cos(t * 4)), 1, 63, 24, "open", -72)
    elif t < 41.67:
        a = step(34.55, 36.8)
        b = step(36.3, 39.8)
        if t >= 35.04:
            with at(270, 343, 1 + 1.2 * step(38.6, 40.9)):
                deity(
                    0,
                    0,
                    0.47 + 0.54 * a,
                    b,
                    step(37, 39) * (1 - step(40, 41.6)),
                    walk=sin(9 * t),
                )
        if t < 36.8:
            pillar(270, a)
        bits(t - 34.88)
    elif t < 47.74:
        aureole(349, 278, 119)
        g.lotus(352, 610, 3.2)
        for d in [-1, 1]:
            with at(349 + d * 53, 277, 0.92, 0, d):
                face(False, 2 * w, sage=True)
        human(
            349,
            278,
            1,
            -1,
            nod=6 * w,
            arm=(103, 152 - 127 * step(42, 45)),
            angle=-70,
            sage=True,
        )
        human(
            118,
            375,
            0.91,
            1,
            nod=-20,
            hand="pray",
            kneel=1,
            lean=24 - 18 * step(42, 46),
        )
    elif t < 50.05:
        deity(270, 368, 2.12, 0.77, 0.6 + 0.38 * w)
    elif t < 54.93:
        for d in [-1, 1]:
            with at(270, 0, 1, 0, d):
                path(I, (99, 659), (174, 587), (227, 550), (278, 417), (310, 666))
                for j in range(9):
                    rect(180 + j * 5, 545 - 13 * j, 103 - 10 * j, 129, I)
        if t > 52:
            for k in range(18):
                dot(30 + k * 29, 170 + (k * 37) % 139, 1 + sin(t * 4 + k) * 0.6, L)
    elif t < 59.42:
        a = step(55, 59.28)
        with at(-95 + 150 * a, 0):
            human(
                170,
                332,
                1,
                nod=-19,
                arm=(91, 73 + 15 * w),
                angle=-38,
                lean=-13,
                travel=150 * a,
            )
            deity(365, 293, 1.12, 0.18, 0.25, walk=sin(pi * a * 4))
    elif t < 64.1:
        a = step(59.42, 61.76)
        rect(94, 429, 352, 224, D, 9)
        deity(270, 290, 1.07, 0.66, 0.45, slay=a, lap=True)
        with at(147 + 20 * a, 319 + 112 * a, 0.77, -88 * a):
            human(0, 0, 1, 1, nod=-12, arm=(66, 22 + 40 * a), angle=-66, lean=0)
        with at(270, 290, 1.07):
            limb((-43, 65), (-98 + 49 * a, 163 - 23 * a), -1, 81, 32, "open", 55)
            limb((43, 65), (121 - 61 * a, 152 - 10 * a), 1, 81, 32, "claw", 135)

        # The king is carried across the knees at the threshold.
    elif t < 66.58:
        u = step(64.28, 65.12)
        with at(274, 367, 2.9, -90 + 106 * u):
            limb((-104, 0), (28, 0), 1, 72, 35, "claw", 0)
        if t >= 65.18:
            rect(0, 0, 540, 960, ("5b1820", I, 0, 710))
            k = step(65.18, 66.45)
            with at(229 + 84 * k, 129 + 460 * k * k, 1.72, 155 * k):
                crown()
    elif t < 71:
        deity(270, 302, 1.04, 0.92 - 0.56 * step(67, 71), 0.7 - 0.5 * step(67, 71))
        for d in (-1, 1):
            human(
                270 + 207 * d,
                508,
                0.81,
                -d,
                nod=-15,
                hand="pray",
                lean=10 + 16 * step(67, 70),
                sage=True,
            )
    elif t < 74.82:
        a = step(71, 73.1)
        b = step(73, 74.55)
        deity(365, 293, 1.1, 0.22, 0, 1)
        human(
            42 + a * 152,
            431,
            0.67,
            1,
            "child",
            -11 + 25 * b,
            hand="pray",
            lean=70 * b,
            travel=227 * a,
            kneel=b,
        )
    else:
        a = step(74.8, 76.73)
        b = step(76.64, 77.94)
        human(
            164,
            414,
            0.83,
            1,
            "child",
            21 - 30 * a,
            hand="pray",
            lean=37 * (1 - a),
            kneel=1 - a,
        )
        deity(339, 251, 1.05, 0.15, 0, 1, b)


def frame(sec, width=720):
    global t
    t = sec
    sf = sk.Surface(width, width * 16 // 9)
    g.C = sf.getCanvas()
    g.T = t
    g.C.scale(width / 540, width / 540)
    kick = sum(exp(-abs(t - k) * 7) for k in [25.12, 26.18, 34.93, 38.04, 65.15])
    with (
        at(270 + kick * 11 * sin(70 * t), 419 + kick * 10 * cos(79 * t), 1.06),
        at(-270, -419),
    ):
        shot()
    for j in range(111):
        x = (j * 141.51 + 24 * sin(1.7 * t + j)) % 540
        y = (j * 133.6 - t * (11 + j % 9 * 5)) % 960
        dot(x, y, 0.35 + (j % 4) * 0.37, "a6ffd58c" if j % 3 else "69ee963a")
    if t > 74:
        for j in range(36):
            with at(
                (j * 167 + 24 * sin(2 * t + j)) % 540,
                ((t - 74) * (128 + j % 11) + 22 * j) % 1100 - 60,
                1,
                t * 78 + j,
            ):
                oval(0, 0, 3, 7, "ffad95" if j % 3 else "ef5e63")
    if kick > 0.05:
        rect(0, 0, 540, 960, f"{min(234, int(157 * kick)):02x}fff0a0")
    field(0, 580, 540, 390, ("00100e1b", "ee0a0913", 5, 198))
    return sf.makeImageSnapshot()


# Original choreography keyframes. The cloud editor scales each interval to
# the new voice take, without replaying a beat for an extra narration line.
BEATS = (0, 9.97, 19.94, 23.15, 26.1, 34.44, 35.25, 41.67, 66.58, 74.82, 83.71)


def render_beat(i, u, width):
    return frame(BEATS[i] + (BEATS[i + 1] - BEATS[i]) * min(0.99999, u), width)
