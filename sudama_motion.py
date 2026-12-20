"""Original Skia vector animation. No source pictures, image generation or image warping."""

from math import sin, cos, pi, hypot, atan2, degrees, ceil
from functools import lru_cache
from pathlib import Path
import json, sys, subprocess
import skia as sk
from joints import hinge, stride, rise, arm_swing
from contextlib import contextmanager

GOLD = "edaa36"
HONEY = "ffdf86"
LIGHT = "fff1bd"
INK = "301734"
RUBY = "b22549"


@lru_cache(None)
def color(h):
    return int(h, 16) | 0xFF000000 if len(h) == 6 else int(h, 16)


@lru_cache(600)
def paint(c, w=0):
    p = sk.Paint(AntiAlias=True)
    if isinstance(c, tuple) and len(c) == 6:
        bright, mid, dark, x, y, r = c
        p.setShader(
            sk.GradientShader.MakeRadial(
                (x, y), r, [color(bright), color(mid), color(dark)], [0, 0.60, 1]
            )
        )
    elif isinstance(c, tuple):
        a, b, y, z = c
        p.setShader(
            sk.GradientShader.MakeLinear([(0, y), (0, z)], [color(a), color(b)])
        )
    else:
        p.setColor(color(c))
    if w:
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeWidth(w)
        p.setStrokeCap(sk.Paint.kRound_Cap)
        p.setStrokeJoin(sk.Paint.kRound_Join)
    return p


def rect(x, y, w, h, c, r=0):
    C.drawRoundRect(sk.Rect.MakeXYWH(x, y, w, h), r, r, paint(c))


def oval(x, y, a, b, c, w=0):
    C.drawOval(sk.Rect.MakeXYWH(x - a, y - b, a * 2, b * 2), paint(c, w))


def dot(x, y, r, c):
    oval(x, y, r, r, c)


def path(c, *pts, w=0):
    p = sk.Path()
    p.moveTo(*pts[0])
    for v in pts[1:]:
        if len(v) == 2:
            p.lineTo(*v)
        elif len(v) == 4:
            p.quadTo(*v)
        else:
            p.cubicTo(*v)
    if not w:
        p.close()
    C.drawPath(p, paint(c, w))


def line(a, b, w, c):
    C.drawLine(*a, *b, paint(c, w))


@contextmanager
def at(x, y, s=1, angle=0, flip=1):
    C.save()
    C.translate(x, y)
    C.scale(s * flip, s)
    C.rotate(angle)
    try:
        yield
    finally:
        C.restore()


def fit_cast(left,top,right,bottom):
    """Constrain a puppet's full projected envelope, including mirrored parents."""
    if not set_scene:
        return
    unit=C.getBaseLayerSize().width()/540
    matrix=C.getTotalMatrix()
    box=matrix.mapRect(sk.Rect.MakeLTRB(left,top,right,bottom))
    scale=min(1,504*unit/box.width(),636*unit/box.height())
    matrix.postScale(scale,scale)
    dx=max(18*unit-box.left()*scale,min(0,522*unit-box.right()*scale))
    dy=max(32*unit-box.top()*scale,min(0,668*unit-box.bottom()*scale))
    matrix.postTranslate(dx,dy)
    C.setMatrix(matrix)


def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def blend(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def sun(x, y, r):
    for q in range(7, 1, -1):
        dot(x, y, r * (q * 0.32), "10ffb448")
    dot(x, y, r, "fff1b6")
    oval(x, y, r + 8, r + 8, "99ffedb6", 1)


def lotus(x, y, s):
    with at(x, y, s):
        for a in [-62, 62, -34, 34, 0]:
            with at(0, 0, 1, a):
                path(
                    ("ffb89c", "bd2459", -23, 0),
                    (0, 0),
                    (-12, -6, -7, -18, 0, -26),
                    (9, -15, 10, -6, 0, 0),
                )
                line((0, -4), (0, -17), 1, "fff1b2")
        oval(0, 0, 11, 3, GOLD)


def gem(x, y, r):
    dot(x, y, r + 2, "9f4d21")
    dot(x, y, r + 1, HONEY)
    dot(x, y, r, "c71c46")
    dot(x - r * 0.25, y - r * 0.4, r * 0.38, "fff3b5")


def arch(x, y, s):
    with at(x, y, s):
        for w, c in [
            (32, "522241"),
            (24, "b4563c"),
            (16, "f6b352"),
            (9, "802d35"),
            (2, HONEY),
        ]:
            path(
                c,
                (-185, 467),
                (-185, 150),
                (-192, 90, -135, 77, -118, 79),
                (-91, 30, -34, 49, 0, -6),
                (34, 49, 91, 30, 118, 79),
                (135, 77, 192, 90, 185, 150),
                (185, 467),
                w=w,
            )
        for k in [-1, 1]:
            with at(k * 186, 138):
                rect(-23, -18, 46, 353, ("ffc567", "863440", -18, 330), 5)
                rect(-13, 1, 26, 307, "80323e", 6)
                for i in range(10):
                    y = 18 + 29 * i
                    path(GOLD, (0, y - 11), (-6, y), (0, y + 11), (6, y))
                for j in [-22, -8, 305, 321]:
                    rect(-34, j, 68, 10, ("ffda79", "b65332", j, j + 10), 4)


def palace(x, y, s):
    with at(x, y, s):
        for k in [-2, -1, 1, 2, 0]:
            with at(k * 74, abs(k) * 36, 1 if not k else 0.62):
                rect(-77, 0, 154, 290, ("ffd478", "bd663b", 0, 222))
                path(
                    ("ffdb7c", "c65434", -101, 0),
                    (-78, 0),
                    (-100, -72, -16, -61, 0, -122),
                    (18, -61, 100, -72, 78, 0),
                )
                line((0, -141), (0, -108), 4, HONEY)
                path(RUBY, (0, -141), (40, -133), (0, -123))
                for j in [-1, 1, 0]:
                    a = j * 43
                    rect(a - 14, 30, 28, 111, "542039", 14)
                    rect(a - 9, 36, 9, 67, "a34339", 5)
                for j in [1, 14, 123, 134]:
                    rect(-84, j, 168, 6, HONEY)
        arch(0, 103, 0.47)


def background(kind):
    royal = kind in ["hall", "garden", "return", "throne"]
    if set_scene:
        set_scene()
    else:
        rect(
            0,
            0,
            540,
            960,
            ("10213e", "f9a447", 0, 560) if royal else ("20385c", "f5b064", 0, 490),
        )
        sun(271, 229, 78)
        for k in range(17):
            x = (k * 97 + T * 4) % 720 - 100
            oval(x, 119 + k % 5 * 47, 32 + k % 4 * 21, 2 + k % 5, "32fff3ce")
        for j in range(18):
            with at(271, 229, 1, 20 * j + 0.6 * sin(T)):
                path("16ffebad", (-3, 64), (-16, 290), (13, 290), (4, 64))
        for j, c in enumerate(["b26b58", "79516a", "433559"]):
            for k in range(8):
                oval(k * 90 - 20, 530 + j * 48, 115, 126 + 65 * sin(k * 5 + j), c)
    rect(0, 544, 540, 416, ("fdb967", "57203c", 544, 855))
    if royal:
        for i in range(11):
            line((270, 540), (-790 + i * 218, 960), 1.2, "55fff7db")
        for y in (563, 593, 635, 700, 810):
            rect(0, y, 540, 2, "55fff7db")
        if kind == "return":
            palace(270, 310, 1.12)
        else:
            for x in [32, 508]:
                palace(x, 400, 0.58)
            arch(270, 45, 1.18)
            for side in [-1, 1]:
                with at(270, 0, 1, 0, side):
                    path(
                        ("591338", "a62249", 0, 470),
                        (0, 0),
                        (210, 111, 145, 244, 262, 332),
                        (231, 460, 220, 555, 295, 676),
                        (306, 0),
                    )
                    path(
                        GOLD,
                        (0, 0),
                        (180, 92, 142, 240, 258, 326),
                        (232, 445, 216, 512, 282, 650),
                        w=5,
                    )
                    for i in range(5):
                        line((245, 322 + i * 5), (280, 317 + i * 4), 3, HONEY)
            courtyard()
            for i in range(31):
                x = 18 * i
                y = 36 + 36 * sin(pi * (i % 10) / 10)
                dot(x, y, 10, "bf4634")
                dot(x, y - 4, 8, GOLD)
                dot(x, y - 9, 4, "f6e4aa")
    else:
        for x, y in [(30, 493), (465, 487)]:
            rect(x - 79, y, 158, 136, "dfa061")
            rect(x - 26, y + 22, 52, 114, "592936", 7)
            path("874239", (x - 123, y), (x - 11, y - 97), (x + 127, y))
            for n in range(-12, 13):
                line((x - 10, y - 90), (x + 9 * n, y), 3, "c8793c")
        path(
            ("602633", "1a2338", 245, 640),
            (0, 640),
            (51, 480, 30, 320, 0, 241),
            (0, 128),
            (118, 395, 33, 559, 85, 639),
        )
        for j in range(65):
            x = (j * 97) % 600 - 34
            y = 98 + 90 * cos(x / 116) + 50 * sin(j * 31)
            dot(x, y, 49, ["19444b", "245856", "0b303f"][j % 3])
            with at(x, y + 36, 1, 11 * sin(T + j)):
                oval(0, 0, 7, 16, "518359")
        for i in range(110):
            x = (i * 119) % 560 - 10
            y = 118 + 90 * cos(x / 116) + 48 * sin(i * 13)
            with at(x, y, 1, 50 * sin(i) + sin(T + i) * 6):
                path(
                    ("9cb948", "206354", -12, 10),
                    (0, 13),
                    (-10, 3, -9, -5, 0, -16),
                    (10, -5, 9, 4, 0, 13),
                )
                line((0, -10), (0, 10), 0.9, "8df1e997")
            if i % 13 == 0:
                rosette(x, y + 14, 8)
        for side in (-1, 1):
            with at(270, 0, 1, 0, side):
                for j in range(29):
                    x = 145 + (j * 13) % 134
                    y = 618 + 12 * sin(j)
                    dot(x, y, 17, ("758b3c", "193c40", 592, 638))
                    if j % 4 == 0:
                        rosette(x, y - 11, 6, j % 8 == 0)
    rect(0, 720, 540, 240, ("00311632", "ef180f28", 720, 914))


def finish():
    if set_scene:
        from cinematic_shadow import glow
        rect(0, 640, 540, 320, ("00100d20", "f4080519", 640, 805))
        rect(0, 0, 540, 134, ("9007061b", "0007061b", 0, 134))
        for j in range(12):
            x = 270 + (-1)**j * (133 + j*11)
            y = 820 + 23*sin(T+j)
            glow(x,y,29,"80ffad32")
            dot(x,y,2,LIGHT)

    for j in range(38):
        x = (67 * j + 14 * sin(T + j)) % 540
        y = (943 - j * 103 - T * (7 + j % 4 * 4)) % 900
        dot(x, y, 1.4 + sin(j + T * 1.8), "9cffe898")
    for side in [-1, 1]:
        with at(270, 0, 1, 0, side):
            for j in range(7):
                x = 270 - 25 * j
                y = 891 + 7 * j
                with at(x, y, 1, -42 + sin(T + j) * 6):
                    oval(0, 0, 20, 44, "123e47")
                if j % 2 == 0:
                    lotus(x, y - 13, 1.6 - j * 0.1)
    rect(0, 945, 540, 2, "a1f3cd89")
    rect(0, 952, 540, 1, "8df3cd89")


SKIN = {
    "k": ("94dfff", "3975bf"),
    "s": ("eead73", "9e4c32"),
    "r": ("ffcd87", "d87548"),
    "w": ("f7b778", "b85839"),
}


def rosette(x, y, r, red=False):
    with at(x, y, r / 10):
        dot(0, 1, 10, "80462134")
        for j in range(7):
            a = j * 2 * pi / 7
            dot(5 * cos(a), 5 * sin(a), 4.7, "bd1641" if red else "f9c36a")
            dot(5 * cos(a) - 0.4, 5 * sin(a) - 1, 3.5, "ff5c67" if red else "fff4df")
        dot(0, 0, 3, "ffa52e")
        dot(-1, -1, 1.5, LIGHT)


def features(who):
    # Shading follows the head transform, including the highlights in the eyes.
    old = who == "s"
    for side in (-1, 1):
        with at(8 + side * 23, 10, 1 if side < 0 else 0.84, 0, side):
            oval(0, -4, 21, 12, ("483a1b38", "3025183f", "0025183f", 1, -5, 20))
            oval(1, 13, 14, 9, ("58ffb1a2", "22fc938e", "00e77c80", 1, 13, 13))
            path("75fff1bd", (-7, 10), (0, 14, 9, 10), w=1.1)
            if old:
                for j in range(2):
                    path(
                        "8874342a",
                        (-11, 9 + 3 * j),
                        (-2, 15 + 3 * j, 8, 14 + 3 * j, 16, 6 + 4 * j),
                        w=0.95,
                    )
                path("8c74342a", (13, 2), (22, 5), w=0.9)
    path("56fff6cd", (7, 8), (7, 21, 11, 23), w=2)
    path(
        "4623153e", (-46, -25), (-40, 48, -7, 55, 11, 64), (-19, 63, -44, 33, -46, -25)
    )
    path("78ffdfa3", (48, -18), (52, 10, 42, 35, 30, 48), w=1.5)
    if old:
        for j in range(3):
            path(
                "7376352c",
                (-27, -19 - 4 * j),
                (-20, -17 - 4 * j, -8, -19 - 4 * j),
                w=0.9,
            )
        for j in range(10):
            path("c2fff8e6", (-49 + j, -30), (-48 + j, -54, 0, -39, 13, -63 + j), w=1.2)


def silk(sit):
    hem = 267 if sit else 375
    for j in range(-3, 4):
        top = j * 10
        end = j * 19
        path("4a662043", (top, 218), (end - 8, hem - 24, end - 6, hem), (end + 1, hem))
        path("80fff4bf", (top + 1, 218), (end + 5, hem - 23, end + 4, hem - 6), w=2)
    for dy, width, c in [
        (0, 3, "88392c"),
        (-4, 5, GOLD),
        (-8, 1, LIGHT),
        (-16, 2, HONEY),
    ]:
        path(c, (-74, hem + dy), (0, hem + dy + 5, 74, hem + dy), w=width)
    for j in range(-6, 7):
        x = j * 11
        y = hem - 10
        path(LIGHT, (x - 3, y), (x, y - 3), (x + 3, y), (x, y + 3))


def courtyard():
    # Fine relief in the arch and suspended oil lamps, behind the performers.
    for side in (-1, 1):
        with at(270, 0, 1, 0, side):
            for n in range(1, 12):
                x = 16 * n
                y = 67 + 95 * (x / 193) ** 0.72
                dot(x, y, 3.5, "ba803726")
                dot(x, y - 1, 2.6, LIGHT)
            with at(167, 130, 1, 2 * sin(T * 1.1)):
                for j in (-1, 1):
                    line((0, 0), (j * 23, 98), 1.5, "be702d")
                for j in range(11):
                    dot(0, j * 7, 2.5, GOLD)
                path(("fff5b1", "a34a20", 95, 121), (-31, 96), (0, 142, 31, 96))
                oval(0, 96, 32, 5, "a64e29")
                oval(0, 95, 27, 3, HONEY)
                for j in (-16, 0, 16):
                    dot(j, 85, 24, ("9cffdd59", "38ffb23e", "00ff9a35", j, 85, 24))
                    path(
                        LIGHT,
                        (j - 4, 93),
                        (j - 6, 84, j + 2 * sin(7 * T + j), 75),
                        (j + 8, 88, j + 4, 93),
                    )
                dot(0, 119, 4, GOLD)
                gem(0, 126, 3)


def crown(krishna):
    if krishna:
        with at(-28, -84, 1, -28 + 4 * sin(3 * T)):
            path(
                "087775",
                (0, 24),
                (-53, -27, -17, -57, 0, -72),
                (21, -58, 47, -16, 0, 24),
            )
            for i in range(11):
                for j in [-1, 1]:
                    line(
                        (0, 20 - i * 5),
                        (j * (15 + 11 * sin(i * 0.31)), 6 - i * 5),
                        1.7,
                        "70c65a",
                    )
            for r, c in [(19, GOLD), (15, "0babc1"), (11, "19266c"), (6, "33203d")]:
                oval(0, -38, r, r * 1.3, c)
            line((0, 46), (0, -14), 2, HONEY)
    for side in [-1, 1]:
        for i in range(4):
            with at(side * i * 13, -42, 0.98 - i * 0.12, side * i * 9):
                path(
                    ("fff3ad", "c35b17", -42, 5),
                    (-15, 4),
                    (-25, -23, -6, -32, 0, -56),
                    (9, -30, 25, -18, 15, 4),
                )
                oval(0, -21, 7, 13, "b0591e")
                for j in (-1, 1):
                    path(LIGHT, (j * 11, -5), (j * 21, -20, j * 5, -34, 0, -49), w=1.35)
                    for m in range(4):
                        dot(j * (10 - m), -9 - 6 * m, 1.5, LIGHT)
                gem(0, -24, 4)
                dot(0, -38, 2.6, "157a77")
                dot(0, -55, 4, HONEY)
    for y, w, c in [
        (-39, 17, "943516"),
        (-39, 13, GOLD),
        (-42, 3, LIGHT),
        (-32, 3, HONEY),
    ]:
        path(c, (-53, y - 2), (0, y + 10, 53, y - 2), w=w)
    for i in range(-5, 6):
        dot(i * 10, -39 + 4 * cos(i * 0.3), 3, LIGHT)
    gem(4, -38, 9)


def actor_palette(who):
    if SHADOW_MODE:
        return ("482131", "140f1e")
    return SKIN[who]


SHADOW_MODE = False
set_scene = None


def head(who, nod, talk, closed, peacock=True, role=None):
    k = who == "k"
    old = who == "s" and role != "boy"
    woman = who in "rw"
    hi, lo = actor_palette(who)
    hair = "e8dfce" if old else "21152e"
    with at(0, 0, 1, nod + 2 * sin(2 * T)):
        if k:
            dot(0, -5, 132, ("60fff9b2", "47ffd45e", "00ffd45e", 0, -5, 132))
            oval(0, -5, 97, 97, "8fffe89b", 1.5)
            oval(0, -5, 101, 101, "4fffe89b", 1)
        oval(-4, -9, 58, 67, hair)
        if old:
            oval(-28, -66, 21, 18, "c9c0b8")
            for i in range(9):
                oval(-52 + 10 * i, -34 - 18 * sin(i * 0.37), 12, 14, "f3ead9")
        if k:
            for i in range(17):
                a = i * pi / 16
                x = -59 * cos(a)
                y = -18 + 91 * sin(a)
                if abs(x) < 45:
                    continue
                dot(x, y, 17, INK)
                oval(x - 2, y - 3, 11, 11, "150f24")
                oval(x - 3, y - 6, 7, 6, "483054", 2)
        for i in [-1, 1]:
            oval(i * 49, 12, 11, 18, lo)
            oval(i * 49, 11, 9, 16, hi)
            if not old:
                with at(i * 51, 20, 1, sin(T * 4) * 10):
                    oval(0, 13, 9, 14, GOLD, 4)
                    gem(0, 3, 4)
                    dot(0, 29, 5, LIGHT)
        path(
            ("633140" if SHADOW_MODE else ("d5f3ff" if k else "ffe2ac"), hi, lo, 14, -7, 65),
            (-47, -28),
            (-33, -55, 41, -60, 49, -21),
            (56, 24, 36, 58, 13, 65),
            (-21, 65, -45, 34, -47, -28),
        )
        features("w" if role=="boy" else who)
        if woman:
            for side in [-1, 1]:
                with at(5, -43, 1, 0, side):
                    path(
                        hair,
                        (0, -14),
                        (-3, 12, 34, 12, 46, 46),
                        (52, -22, 23, -36, 0, -14),
                    )
            dot(7, -15, 4, RUBY)
        else:
            path(LIGHT, (-2, -24), (2, -1, 12, 0, 16, -24), w=3)
            line((7, -24), (7, -11), 3, RUBY)
        if role == "shiva":
            dot(0,-80,37,hair)
            for n in range(4):
                oval(0,-68-n*9,42-n*3,9,"513542",3)
            dot(29,-88,17,LIGHT)
            dot(36,-94,16,hair)
            for n in range(3):
                line((-14,-14-6*n),(24,-14-6*n),3,LIGHT)
            oval(6,-21,3,10,RUBY)
        elif role in ("boy","vamana"):
            dot(-17,-66,21,hair)
        elif who in "kr":
            crown(k and peacock)
        blink = (
            0
            if closed
            else ease((abs((T + (0.7 if woman else 0)) % 3.17 - 1.53) - 0.025) * 11)
        )
        for i in [-1, 1]:
            with at(8 + i * 23, 9, 1 if i < 0 else 0.89, 0, i):
                path(INK, (-14, -13), (-2, -21, 8, -19, 18, -13), w=3)
                if blink > 0.08:
                    C.save()
                    C.scale(1, blink)
                    path(
                        "fff6dc",
                        (-15, 4),
                        (-5, -11, 8, -9, 17, -3),
                        (8, 9, -8, 11, -15, 4),
                    )
                    iris = i * (3 + 1.3 * sin(T))
                    dot(iris, 0, 7.4, "1e1326")
                    dot(iris, 0, 6.5, ("2f172b", "b96228", -4, 6))
                    dot(iris, 0, 4.7, "140f24")
                    dot(iris - 2, -2, 2, "ffffff")
                    dot(iris + 3, 2, 1, LIGHT)
                    path(INK, (-15, 4), (-5, -10, 7, -9, 19, -5), w=3)
                    C.restore()
                else:
                    path(INK, (-14, 0), (-3, 8, 8, 6, 18, -2), w=2.6)
        path(lo, (11, 11), (16, 24), (10, 26), w=2)
        if old:
            path(
                ("ebe6d9", "a79da1", 40, 86),
                (-43, 13),
                (-17, 59, 38, 59, 47, 21),
                (44, 56, 20, 84, 6, 85),
                (-28, 70, -42, 48, -43, 13),
            )
            for i in [-1, 1]:
                with at(9, 29, 1, 0, i):
                    for j in range(6):
                        path(
                            "c9fff4da",
                            (j * 4, 27 - j * 1.4),
                            (j * 4 + 2, 36, j * 2 - 4, 48 - j * 2),
                            w=1.1,
                        )
                    path("fff5de", (0, 0), (14, -4, 15, 9, 30, 8), (20, 20, 7, 9, 0, 4))
        y = 42 if old else 37
        path("7d2433", (-6, y), (8, y + 8 + talk * 10, 24, y - 2), (7, y + 3, -6, y))
        path("792134", (-6, y), (8, y + 7, 24, y - 2), w=2)
        if talk > 0.25:
            oval(9, y + 4, 9, talk * 4, "682031")


def limb(who, side, target, reach_out=False, palm=None):
    hi, lo = actor_palette(who)
    a = (side * 52, 96)
    b, target = hinge(a, target, 78, 1 if reach_out else -side)
    x, y = target
    for p, q in [(a, b), (b, target)]:
        line(p, q, 31 if who != "s" else 25, lo)
        line((p[0], p[1] - 4), (q[0], q[1] - 4), 22 if who != "s" else 16, hi)
        line((p[0] - 2, p[1] - 8), (q[0] - 2, q[1] - 8), 4, "5afff2c2")
    if who in "krw":
        line(a, blend(a, b, 0.46), 34, RUBY if who != "k" else GOLD)
        for j in [0.42, 0.49, 0.73, 0.81, 0.88]:
            p, q = (a, b) if j < 0.6 else (b, target)
            line(
                blend(p, q, j),
                blend(p, q, j + 0.03),
                32 if j < 0.6 else 29,
                HONEY if j != 0.81 else GOLD,
            )
        gem(*blend(a, b, 0.35), 5)
        for f in (0.74, 0.87):
            dot(*blend(b, target, f), 3, LIGHT)
    angle = degrees(atan2(y - b[1], x - b[0])) if palm is None else palm
    with at(x, y, 0.88, angle):
        oval(2, 0, 17, 13, lo)
        oval(2, -1, 16, 11, hi)
        for i in range(4):
            line((9, -9 + 5 * i), (21 + 5 * sin(i), -10 + 6 * i), 4.5, hi)
        line((0, -7), (13, -18), 7, hi)


def actor(
    who,
    x,
    y,
    s,
    face=1,
    hands=((-82, 225), (83, 225)),
    nod=0,
    talk=False,
    eyes=False,
    walk=None,
    sit=False,
    wash=False,
    reach_out=False,
    palm=None,
    peacock=True,
    role=None,
    airborne=0,
    prayer=0,
):
    hi, lo = actor_palette(who)
    k = who == "k"
    old = who == "s"
    woman = who in "wr"
    cloth = (
        ("fff29c", "e57814")
        if k
        else (
            ("fff3d1", "bb927f")
            if old
            else ("ed5a39", "89133d") if who == "r" else ("13abab", "115065")
        )
    )
    with at(x, y, s, 0, face):
        xs=[p[0] for p in hands if p is not None]
        margin=58 if walk is not None else 32
        fit_cast(min([-121]+[x-margin for x in xs]),-173,
                 max([121]+[x+margin for x in xs]),322 if sit else 416)
        moving = walk is not None
        bounce = rise(walk) if moving else 0
        oval(0, 286 if sit else 410, 113, 14, "5335182b")
        for i in [-1, 1]:
            if wash and i == 1:
                continue
            if sit:
                foot = (i * 105, 271)
                line((i * 24, 228), foot, 36, lo)
                oval(foot[0] + 9, foot[1], 30, 13, hi)
                line((i * 23, 231), foot, 72, cloth[1])
                line((i * 23, 224), (foot[0] + 2, foot[1]), 55, cloth[0])
                continue
            hip = (i * 23, 224 + bounce)
            if moving:
                foot, pitch, _ = stride(walk, i)
                knee, foot = hinge(hip, foot, 90, -1)
            elif airborne:
                target=(i*(34+47*airborne),396-(48-19*i)*airborne)
                knee,foot=hinge(hip,target,90,-1)
                pitch=airborne*(26-16*i)
            else:
                foot, pitch = (i * 34, 396), 0
                knee = blend(hip, foot, 0.51)
            line(knee, foot, 31, lo)
            line(knee, (foot[0] - 2, foot[1]), 22, hi)
            with at(*foot, 1, pitch):
                oval(7, 1, 26, 11, lo)
                oval(7, -2, 25, 10, hi)
                oval(25, 4, 12, 6, hi)
            hem = blend(knee, foot, 0.60)
            for shade, width in [(cloth[1], 66), (cloth[0], 55)]:
                path(shade, hip, knee, hem, w=width)
            path(
                "66b66236",
                (hip[0] - 9, hip[1]),
                (knee[0] - 9, knee[1]),
                (hem[0] - 9, hem[1]),
                w=3,
            )
            line((hem[0] - 21, hem[1]), (hem[0] + 21, hem[1]), 4, GOLD if k else HONEY)
        if wash:
            line((34, 253), (111, 316), 32, hi)
            oval(126, 318, 29, 14, hi)
        with at(0, bounce if moving else 2 * sin(T * 2)):
            if woman:
                path(
                    (cloth[0], cloth[1], -40, 301),
                    (-90, 269),
                    (-71, 24, -99, -77, 0, -77),
                    (86, -74, 60, 117, 91, 265),
                )
            line((0, 38), (0, 93), 49, lo)
            path(
                (hi, lo, 82, 233),
                (-65, 90),
                (-42, 67, 31, 65, 62, 88),
                (42, 208),
                (49, 238),
                (-49, 238),
            )
            if old:
                path("fff6da", (45, 82), (8, 200, -49, 212), w=4)
            if woman or k:
                path(
                    (cloth[0], cloth[1], 95, 340),
                    (-56, 92),
                    (54, 90),
                    (50, 200),
                    (78, 269 if sit else 377),
                    (-76, 269 if sit else 377),
                    (-48, 201),
                )
                silk(sit)
                if k:
                    path(
                        (hi, lo, 85, 213),
                        (-56, 84),
                        (17, 67, 55, 87),
                        (47, 202),
                        (-48, 201),
                    )
                for w, c in [(39, HONEY), (33, RUBY), (3, GOLD)]:
                    path(
                        c,
                        (-43, 80),
                        (-31, 135, 50, 171, 57, 212),
                        (74, 242, 68 + sin(T * 3) * 16, 293),
                        w=w,
                    )
                for i in range(-9, 10):
                    a = i * pi / 19
                    rosette(46 * sin(a), 86 + 94 * cos(a), 9, i % 4 == 0)
                path(GOLD, (-29, 74), (0, 165, 30, 74), w=6)
                gem(0, 122, 8)
            rect(-53, 202, 106, 20, GOLD if not old else "eee0bf", 8)
            if not old:
                for i in range(-5, 6):
                    gem(i * 9, 212, 2.6)
                line((-48, 205), (48, 205), 1.7, LIGHT)
                line((-48, 219), (48, 219), 1.7, HONEY)
                gem(0, 213, 10)
            head(who, nod, (0.5 + 0.5 * sin(T * 17)) if talk else 0, eyes, peacock, role)
            for i, p in zip([-1, 1], hands):
                if p is not None:
                    if moving and p[1] > 180:
                        swing = arm_swing(walk, i)
                        p = (p[0] + swing, p[1] - abs(swing) * 0.22)
                    angle = palm if i == 1 else None
                    if prayer:
                        angle = -90 + i*22*(1-prayer)
                    if moving and p[1] > 180:
                        angle = 90 - swing * 0.55
                    limb(who, i, p, reach_out and i == 1, angle)


def bundle(x, y, opened=False):
    with at(x, y):
        path(
            ("ffdab0", "bb5749", -24, 37),
            (-13, -16),
            (-70, 31, -6, 45, 27, 30),
            (51, 15, 15, -10, 14, -16),
        )
        if not opened:
            path("ffb986", (0, -13), (-26, -39), (1, -32), (23, -45), (10, -12))
            line((-14, -16), (14, -16), 6, "7b3640")
        else:
            oval(0, -6, 36, 14, "eec790")
            for i in range(40):
                oval(29 * sin(i * 11), -6 - 10 * cos(i * 2), 5, 2, LIGHT)


def shot(a, u):
    home = a in ["hungry", "request", "rice", "gift", "return"]
    background("road" if home else "return" if a in ["palace", "welcome"] else "hall")
    q = ease(2 * u)
    v = ease(2 * u - 1)
    wave = sin(T * 3)
    pray = ((-10, 126), (10, 126))
    if a in ["question", "taste", "stop"]:
        reach = ease((u - 0.12) * 3)
        if a == "taste":
            reach *= 1 - ease((u - 0.7) * 4)
        p = blend((63, 157), (17, 58) if a == "taste" else (82, 116), reach)
        p = (p[0] - (22 if a == "taste" else -8) * sin(pi * reach), p[1])
        actor(
            "k",
            136,
            337,
            1.57,
            1,
            ((37, 181), p),
            11 - 14 * reach,
            False,
            a == "taste" and reach > 0.9,
            reach_out=a != "taste",
            palm=-106 if a == "taste" else -78,
        )
        bundle(223, 593, True)
        if a != "taste":
            hand = blend((54, 185), (86, 122), ease((u - 0.25) * 4))
            actor(
                "r",
                410,
                330,
                1.53,
                -1,
                ((-40, 166), hand),
                -8 + 14 * v,
                a == "stop" and u > 0.46,
                reach_out=True,
                palm=-8,
            )
        else:
            actor("s", 435, 377, 1.21, -1, pray, 14 * sin(pi * u))
        if reach > 0.1 and (a != "taste" or u < 0.56):
            for i in range(10):
                oval(
                    136 + 1.57 * p[0] + 10 * sin(i),
                    313 + 1.57 * p[1] + 5 * cos(i * 5),
                    6,
                    3,
                    LIGHT,
                )
    elif a in ["hungry", "request", "gift"]:
        give = ease((u - 0.22) * 1.55)
        actor(
            "s",
            128,
            323,
            1.38,
            1,
            tuple(
                blend(p, b, ease(5 * u - 2.4) if a == "request" else 0)
                for p, b in zip(((-31, 205), (61 + 33 * give, 176 + 7 * wave)), pray)
            ),
            5 + 18 * (q if a == "hungry" else sin(3 * pi * u)),
            sit=True,
            reach_out=a != "request",
        )
        actor(
            "w",
            411,
            336,
            1.32,
            -1,
            (
                (-17, 157),
                (52 + 46 * give, 157 - 50 * sin(pi * u) if a == "request" else 160),
            ),
            12 - 11 * q,
            a == "request" and u < 0.57,
            reach_out=True,
            sit=True,
        )
        if a == "hungry":
            oval(269, 638, 79, 37, "a25030")
            oval(269, 619, 84, 26, "f3bc77")
            oval(269, 619, 74, 21, "552a35")
        if a == "gift":
            bundle(348 - 115 * give, 531 - 18 * sin(pi * u))
    elif a == "rice":
        actor(
            "w",
            234,
            312,
            1.53,
            1,
            ((2, 175), (89 - 45 * q, 148 + 13 * wave)),
            7 + 9 * q,
        )
        oval(264, 633, 113, 56, "9f4736")
        oval(264, 606, 116, 39, GOLD)
        oval(264, 605, 105, 32, "723433")
        for i in range(int(u * 160)):
            oval(260 + 93 * sin(i * 29), 604 + 21 * cos(i * 8) - u * 18, 7, 3, LIGHT)
        for i in range(21):
            oval(317 + 18 * sin(i), 495 + ((T * 164 + i * 12) % 91), 6, 3, LIGHT)
    elif a in ["arrive", "embrace"]:
        hug = a == "embrace"
        m = ease(1.6 * u) if hug else ease((u - 0.23) * 1.3)
        scale = 1.76 if hug else 0.94
        d = 150 - 58 * m if hug else 165 - 64 * m
        y = 324 if hug else 326
        actor(
            "s",
            270 - d,
            y,
            scale,
            1,
            (
                blend((-57, 183), (92, 151), m) if hug else (-52, 242),
                None if hug else (108, 137 - 47 * m),
            ),
            14 * m,
            False,
            hug and m > 0.75,
            None if hug else (165 - d) / scale,
            reach_out=not hug,
        )
        actor(
            "k",
            270 + d,
            y - 7,
            scale,
            -1,
            (
                blend((21, 155), (90, 114), m) if hug else (-54, 241),
                None if hug else (90, 150 - 28 * m),
            ),
            10 * m,
            False,
            hug and m > 0.75,
            None if hug else (165 - d) / scale,
            reach_out=not hug,
        )
        if hug:
            with at(270 + d, y - 7, scale, 0, -1):
                # Joyful tear after the embrace
                if u > 0.47:
                    oval(29, 18 + (u - 0.47) * 68, 3, 6, "a5ffff")
    elif a == "wash":
        oval(263, 686, 105, 26, GOLD)
        oval(263, 677, 99, 22, "6aabb9")
        actor("s", 104, 289, 1.16, 1, pray, 19, sit=True, wash=True)
        actor(
            "k",
            392,
            416,
            0.98,
            -1,
            ((39, 193), (132 - 118 * v - 48 * sin(pi * v), 211 - 243 * v)),
            27 - 17 * v,
            sit=True,
        )
        for i in range(18):
            dot(
                260 + 63 * sin(i),
                664 - 44 * abs(sin(T * 5 + i)) * sin(u * pi),
                3,
                "b8faff",
            )
    elif a == "shy":
        actor(
            "k",
            143,
            348,
            1.38,
            1,
            ((-37, 183), (59 + 56 * q, 148 - 35 * sin(pi * u) + 7 * wave)),
            6 + 7 * wave,
            0.29 < u < 0.7,
            reach_out=True,
            sit=True,
        )
        actor(
            "s",
            405,
            359,
            1.3,
            -1,
            ((-36, 201), (40 - 25 * v, 169)),
            6 + 23 * v,
            False,
            v > 0.63,
            sit=True,
        )
        bundle(355 + 33 * v, 558)
    elif a in ["return", "palace", "welcome"]:
        x = 94 + 324 * u if a == "return" else 115 + 39 * q
        if a == "palace":
            for i in range(45):
                dot(
                    260 + 205 * sin(i),
                    164 + (i * 29 + T * 48) % 321,
                    2 + sin(T * 4 + i),
                    LIGHT,
                )
        if a == "welcome":
            actor(
                "w",
                443 - 53 * q,
                504 - 176 * q,
                0.53 + 0.43 * q,
                -1,
                ((-46, 172), (82 + 24 * q, 167 - 62 * q)),
                7 * wave,
                False,
                False,
                108 * q,
                reach_out=True,
            )
        actor(
            "s",
            x,
            327,
            1,
            1,
            (
                ((-59, 245), (60, 245))
                if a == "return"
                else ((-55, 240), blend((74, 177), (18, 118), q))
            ),
            (-19 if a == "palace" else 9) * q,
            False,
            False,
            324 * u if a == "return" else 39 * q,
        )
    elif a == "prayer":
        sun(356, 249, 111)
        actor(
            "k",
            371,
            278,
            0.95,
            -1,
            ((-73, 201), (97, 65 + 7 * wave)),
            8,
            reach_out=True,
            palm=-90,
        )
        actor(
            "s",
            151,
            424,
            1.54,
            1,
            (blend((-63, 199), (-8, 129), q), blend((75, 196), (8, 129), q)),
            25 * q - 9,
            False,
            q > 0.74,
            sit=True,
        )
        for i in range(32):
            with at(
                (i * 73 + sin(T + i) * 29) % 540, (i * 59 + T * 70) % 864, 1, T * 78 + i
            ):
                oval(0, 0, 4, 9, "ee7885")
    else:
        raise ValueError(a)
    finish()


def draw(s, t, w):
    global C, T
    T = t
    surface = sk.Surface(w, w * 16 // 9)
    C = surface.getCanvas()
    C.scale(w / 540, w / 540)
    row = next(r for r in reversed(s["scenes"]) if r["start"] <= t)
    dt = t - row["start"]
    shot(row["action"], dt / row["duration"])
    cue = next(c for c in reversed(row["captions"]) if c["startMs"] <= dt * 1000 + 0.01)
    img = cue["image"]
    iw, ih = img.width() / 2, img.height() / 2
    C.drawImageRect(
        img,
        sk.Rect.MakeXYWH(270 - iw / 2, 817 - ih, iw, ih),
        sk.SamplingOptions(sk.FilterMode.kLinear),
    )
    return surface.makeImageSnapshot()


def align_take(root, s):
    # The initial duration-weighted split missed several sentence breaks.
    # Use measured speech pauses only for the recording we inspected.
    import hashlib

    if (
        hashlib.sha256((root / "story.m4a").read_bytes()).hexdigest()
        != "ad4be582d88a486204f5d800cc85a1f2bf9bf895c21852d838eee19c0b70ed60"
    ):
        return
    marks = [
        [0, 2.41],
        [4.29, 6.79, 8.82, 10.65],
        [11.83, 14.14, 15.48, 17.73],
        [19.2, 21.33, 23.21],
        [25.05, 27.54],
        [29.01, 30.95, 33.46],
        [35.2, 37.46],
        [40.28, 42.9],
        [44.99, 47.39, 50.62],
        [53.58, 55.5],
        [57.89, 60.15, 61.99, 64.79],
        [67.01, 69.12, 71.35],
        [73.88, 75.97, 78.09],
        [79.72, 82.06, 84.87],
        [87.85, 91.12, 94.71],
    ]
    for row, points, after in zip(
        s["scenes"], marks, marks[1:] + [[s["length"]]], strict=True
    ):
        row.update(start=points[0], duration=after[0] - points[0])
        for cue, x, y in zip(
            row["captions"], points, points[1:] + [after[0]], strict=True
        ):
            cue.update(
                startMs=round((x - points[0]) * 1000),
                endMs=round((y - points[0]) * 1000),
            )


def render(root, out, sample=False):
    s = json.loads((root / "script.json").read_text(encoding="utf8"))
    align_take(root, s)
    for row in s["scenes"]:
        for cue in row["captions"]:
            cue["image"] = sk.Image.open(str(root / cue["file"]))
    out.parent.mkdir(exist_ok=True, parents=True)
    if sample:
        grid = sk.Surface(1080, 1152)
        for i, r in enumerate(s["scenes"]):
            grid.getCanvas().drawImage(
                draw(s, r["start"] + 0.63 * r["duration"], 216),
                i % 5 * 216,
                i // 5 * 384,
            )
        grid.makeImageSnapshot().save(str(out), sk.kJPEG, 94)
        return
    import shutil

    exe = shutil.which("ffmpeg")
    if not exe:
        import imageio_ffmpeg

        exe = imageio_ffmpeg.get_ffmpeg_exe()
    fps = 24
    cmd = [
        exe,
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgra",
        "-s",
        "1080x1920",
        "-r",
        str(fps),
        "-i",
        "-",
        "-i",
        str(root / "story.m4a"),
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-c:a",
        "copy",
        str(out),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i in range(ceil(fps * s["length"])):
            im = draw(s, i / fps, 1080)
            if im.colorType() != sk.ColorType.kBGRA_8888_ColorType:
                raise ValueError(im.colorType())
            proc.stdin.write(im.tobytes())
            if i % 240 == 0:
                print(i // fps, "seconds", flush=True)
    if proc.returncode:
        raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    render(Path(sys.argv[1]), Path(sys.argv[2]), "--sample" in sys.argv)
