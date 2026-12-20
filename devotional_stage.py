"""CPU animation for the devotional catalogue. Coordinates use the Rama 540x960 stage."""

from math import pi, sin, cos
import sudama_motion as g
import surasa_motion as sea
import mithila_motion as court
from sudama_motion import sk, at, path, line, rect, dot, oval, sun, gem, ease, GOLD, LIGHT, actor

BLUE = "48ddd9"
INK = "281836"
PRAY = ((-9, 126), (9, 126))


def eye(x, y, r):
    dot(x, y, r + 2, INK)
    dot(x, y, r, "fff3d0")
    dot(x + r * 0.22, y, 0.76 * r, INK)
    dot(x + r * 0.45, y - 0.4 * r, 0.24 * r, "ffffff")


def water(x, y, amount):
    for j in range(24):
        q = (g.T * 0.97 + j * 0.137) % 1
        dot(
            x + (j % 2 * 2 - 1) * q * (40 + j * 4),
            y - amount * q * (1 - q) * (190 + j * 13),
            2 + j % 5,
            "b6bdffff",
        )


def hill(x, y, s, angle=0):
    with at(x, y, s, angle):
        path(
            ("ffc579", "863644", -180, 0),
            (-255, 0),
            (-185, -123),
            (-99, -85),
            (-10, -212),
            (91, -95),
            (135, -128),
            (255, 0),
        )
        for k in range(11):
            a = k * 41 - 202
            h = -70 - 96 * (1 - abs(a) / 202) ** 3
            path("ac542e", (a - 18, 0), (a, h), (a + 17, 0))
            oval(a, h, 32, 20, ("8fc851", "145544", h - 22, h + 22))
        rect(-256, -13, 512, 16, "226042", 8)


def grove():
    if g.set_scene:
        g.set_scene()
    else:
        sea.ocean(1)
    rect(0, 551, 540, 410, ("70a958", "063547", 551, 866))
    for side in [-1, 1]:
        with at(270, 0, 1, 0, side):
            path(
                ("522037", "b0703b", 0, 500),
                (-315, 620),
                (-220, 290),
                (-270, 0),
                (-212, 0),
                (-130, 275, -251, 510, -180, 597),
            )
            for j in range(25):
                x = -260 + 7 * j
                y = 80 + 85 * sin(j * 7) + 5 * sin(g.T + j)
                oval(x, y, 61, 44, ("73aa44", "0b4740", y - 39, y + 45))
                g.rosette(x, y + 29, 8, True)
    for j in range(35):
        g.lotus(j * 79 % 540, 595 + 89 * sin(j * 7), 0.5)


def fish(x, y, s, horn=True):
    with at(x, y, s, 5 * sin(3 * g.T)):
        flap = sin(g.T * 5)
        with at(-100, 0, 1, 22 * flap):
            path(("ffca3e", "c33c34", -65, 65), (8, 0), (-85, -71), (-62, 0), (-85, 71))
        path(GOLD, (-70, -28), (-42, -107), (50, -33))
        oval(0, 0, 119, 58, ("0b6492", "3be4e2", "fff5ba", 0, -29, 88))
        for j in range(7):
            for k in range(4):
                oval(-78 + 18 * j, -28 + k * 18 + 5 * (j % 2), 11, 10, "8affdd72", 2)
        path(GOLD, (0, 14), (-53, 67 + 19 * flap), (39, 23))
        if horn:
            path(LIGHT, (70, -44), (102, -110), (93, -33))
            gem(82, -45, 10)
        eye(75, -9, 14)
        path(INK, (90, 15), (104, 24, 115, 12), w=3)


def matsya(i, u, v, w):
    sea.ocean(i if i < 9 else 8)
    if i <= 2:
        actor("s", 224, 255, 1.22, hands=((43, 158), (125, 158)), nod=14 + 6 * w)
        if i == 2:
            oval(324, 482, 102, 80, ("f3ab3d", "802035", 399, 545))
            oval(324, 420, 102, 29, BLUE)
            oval(324, 420, 102, 29, GOLD, 6)
        fish(324, 419 - 22 * sin(pi * u), (0.19 + 0.14 * v if i < 2 else 0.34 + 0.65 * v), False)
    elif i <= 4:
        actor("s", 96, 285, 0.68, hands=PRAY, nod=5 * w)
        fish(276 + 72 * v, 517 - 143 * sin(pi * u), 1.03 + 0.2 * (i - 3) + 0.2 * v, i == 4)
        water(279, 579, 1)
    else:
        # Keep the waterline attached to the keel, even as the boat rocks.
        y = 404 + 18 * w
        rect(0, y + 76, 540, 490, ("219aa8", "13224c", y + 76, 856))
        with at(193, y, 0.78, 4 * w):
            for k in range(7):
                actor("s", -151 + 49 * k, -91 + 23 * (k % 2), 0.34, hands=PRAY, nod=7 * sin(k + g.T))
            for j in range(3):
                g.bundle(-66 + 60 * j, 37)
            path(("ffbf47", "682536", 0, 128), (-217, -2), (210, -2), (145, 162, -135, 162, -217, -2))
            line((-214, 1), (203, 1), 9, LIGHT)
            for j in range(8):
                gem(-144 + j * 41, 40, 10)
        for k in range(6):
            oval(179, y + 94 + k * 7, 167 - 13 * k, 8, "71dbffff", 3)
        if i >= 6:
            x = 229 + 93 * (v if i == 6 else 1) + 18 * w
            fy = 593 + 14 * sin(g.T * 3)
            if i >= 7:
                path(GOLD, (350, y), (393, 420 + 26 * w, x + 83, fy - 66), w=5)
            fish(x, fy, 0.96)
            water(x - 34, 602, 0.65)
        if i < 9:
            rain()


def rain():
    for j in range(99):
        x = (j * 79 - 79 * g.T) % 560
        y = (83 * j + 453 * g.T) % 780
        line((x, y), (x - 6, y + 30), 2, "99ceffff")


def cosmos(x, y, s):
    with at(x, y, s):
        dot(0, 0, 202, ("692576", "352053", "100e34", 0, 0, 202))
        oval(0, 0, 202, 202, GOLD, 4)
        for k in range(94):
            a = k * 2.4 + 0.12 * g.T
            r = 23 + (k * 41) % 172
            dot(r * cos(a), r * sin(a), 1.7 + 0.8 * sin(k + g.T * 3), LIGHT)
        sun(0, 0, 25)
        for k, c in enumerate(["58b9ef", "ed9b52", "f09999", "e3bc4e"]):
            r = 63 + 33 * k
            a = k * 3 + g.T / (k + 1)
            oval(0, 0, r, r, "66ffddbb", 1)
            dot(r * cos(a), r * sin(a), 13 + 3 * k, c)


def yashoda(i, u, v, w):
    grove()
    if i in (5, 6, 7):
        cosmos(270, 372, 0.42 + 0.8 * v if i == 5 else 1.18)
        if i == 7:
            actor("w", 225, 310, 0.44, hands=PRAY, nod=12 * w)
            actor("k", 311, 367, 0.31, face=-1, nod=10 * w)
    elif i == 4:
        actor("k", 255, 331, 1.95, hands=PRAY, nod=0)
        cosmos(273, 415, 0.01 + 0.38 * v**3)
    else:
        hug = v if i == 9 else 0
        actor(
            "w",
            134 + 54 * hug,
            237,
            1.01,
            hands=((-54, 165), None if i == 9 else (121, 124 + 46 * w)),
            talk=i in (1, 2),
            nod=10 + 8 * w,
        )
        if i < 2:
            actor("s", 412, 397, 0.49, face=-1, hands=((-51, 158), (114, 205)), nod=12 * w, role="boy")
        actor(
            "k",
            323 - 54 * hug,
            395 - 69 * hug,
            0.64,
            face=-1,
            hands=((-67, 184), (95, 91 + 45 * w)),
            talk=i == 3,
            nod=-12 + 9 * w,
        )
        if i == 8:
            cosmos(302, 402, 0.85 * (1 - v) + 0.001)
        if i == 9:
            with at(134 + 54 * hug, 237, 1.01):
                g.limb("w", 1, (120, 163 - 51 * v))
            court.flowers(g.T)


def mountain(i, u, v, w):
    grove()
    lift = 0 if i < 7 else v if i == 7 else 1 if i == 8 else 1 - v
    if i < 6:
        rect(0, 558 - 62 * v, 540, 400, ("53b6b7", "123956", 538, 775))
    for j in range(3):
        x = 99 + 151 * j + (28 * sin(g.T) if i < 4 else 0)
        if j != 1:
            actor(
                "w" if j == 0 else "s",
                x,
                340,
                0.67,
                face=1 if j == 0 else -1,
                walk=(1 if j == 0 else -1)*28*sin(g.T)/0.67 if i < 4 else None,
                hands=PRAY if i >= 3 else ((-80, 128), (70, 94)),
            )
        with at(x, 615 + 6 * sin(g.T + j), 0.48, 0, 1 if j != 2 else -1):
            for d in [-41, 38]:
                line((d, 9), (d + 12 * w, 75), 11, LIGHT)
            oval(0, 0, 71, 44, "fff4d1")
            for d in [36, 79]:
                line((d, -46), (d - 6, -86), 7, "b17543")
            oval(62, -27, 34, 42, LIGHT)
            eye(72, -39, 6)
            oval(80, -5, 23, 14, "db9484")
    if i >= 4:
        actor("k", 251, 303, 0.89, hands=((-71, 168), (79, 95 - 140 * lift)), nod=-9 * lift + 4 * w)
    if i >= 6:
        hill(316 - 45 * lift, 388 - 135 * lift, 0.83 + 0.16 * lift)
    if i < 9:
        rain()
    else:
        court.flowers(g.T)


def shiva(i, u, v, w, river):
    sea.ocean(2)
    if not river and i < 4:
        hill(260, 536, 0.86, 8 * w)
    if river or i >= 4:
        actor("s", 71, 372, 0.66, hands=PRAY, nod=12 + 10 * w)
    if i >= 3:
        drink = v if i == 7 else 0
        actor(
            "k",
            302,
            247,
            1.03,
            hands=((-60, 182), (117 - 97 * drink, 138 - 99 * drink + 8 * w)),
            role="shiva",
            nod=3 * w - (12 * drink if not river else 0),
            eyes=river and i < 8,
        )
        for n in range(15):
            dot(253 + 7 * n, 331 + 51 * sin(n * pi / 14), 6, "783523")
        if i >= 8 and not river:
            oval(306, 324, 28, 13, ("56ebfa", "0939ad", 311, 336))
    if river:
        for j in range(14):
            x = 291 + j * 3
            y = 151 if i >= 5 else 81 + 64 * v
            path("8838dcff", (x, -5), (x + 62 * w, 54, x - 55 * w, 108, x, y), w=6)
            if i >= 5:
                oval(300, 148, 51 + 4 * sin(j + g.T), 12 + j * 0.6, "91a8faff", 2)
            if i >= 8:
                path("91afffff", (x, 142), (502, 194, 376 + 25 * w, 478, 508, 625), w=3)
        water(321, 165, 0.53)
    elif i < 8:
        for j in range(58):
            q = (j * 0.19 + g.T * 0.32) % 1
            x, y = (271, 550) if i < 6 else (422, 388)
            if i == 7:
                x -= 99 * v
                y -= 102 * v
            dot(
                x + (130 if i < 6 else 18) * sin(j + g.T + q),
                y - q * (320 if i < 6 else 67),
                5 + 13 * q,
                "a9bd59e7",
            )


def kurma(i, u, v, w):
    sea.ocean(i % 5)
    h = 0 if i < 3 else v if i == 3 else 1 if i < 6 else 1 - v if i == 6 else 0
    y = 423 + 82 * h
    # Bring the waterline up to the action and keep the summit on the shell.
    rect(0,406,540,555,("117d98","081735",406,730))
    for k in range(42):
        oval((k*139+g.T*19)%630-45,414+k*7,49+18*sin(k),1,"836de7dc")
    if i == 0:
        # Establish the vortex before revealing the mountain.
        for j in range(19):
            a=g.T*3+j*.37
            oval(270+26*sin(a),510+j*8,200-j*8,33-j,BLUE,3)
        water(270,540,1.45)
        return
    if i == 5:
        rect(0,0,540,960,("0d355c","077a92",0,642))
        for j in range(54):
            oval(j*73%540,745-(j*97+g.T*59)%750,5,7,"75ceffff",1.5)
        y=335
    else:
        hill(270, y, (.82,.9,.65,.78,.88,.62,.69,.78,.68,.86)[i],
             (16*w if i==1 else 7*w if i in (2,3,8,9) else 0))
    if i >= 5:
        with at(188+90*v if i==5 else 270,y+72+10*w*(i==5),.82+.18*v if i==5 else .91):
            for side in [-1, 1]:
                with at(80 * side, 26, 1, 28 * w, side):
                    oval(22, 23, 33, 60, "329e78")
            oval(0, 0, 158, 85, ("89c65c", "105354", -78, 50))
            for j in range(7):
                oval((j - 3) * 39, -37 + 5 * (j - 3) ** 2, 23, 28, "efbd51", 3)
            oval(162, 6 + 6 * w, 56, 38, "68be8a")
            eye(180, -4 + 6 * w, 10)
            gem(161, -28 + 6 * w, 13)
    if i==7:
        for j in range(3):
            oval(270,y+8*j,189+10*j,12+3*j,"7ed3fdff",2)
    if i in (1,3,5,6,7,9):
        if i!=5:
            water(270,y,.5+1.05*h)
        return
    for side in [-1, 1]:
        with at(270, 0, 1, 0, side):
            oval(-174,535,82,13,"87c7fff9",3)
            actor("s", -174 + 14 * w, 264, 0.64, walk=14*w/0.64, hands=((76, 107), (129, 108)))
            for j in range(14):
                dot(
                    -151 + 12 * j,
                    333 + j * h * 9 + 8 * sin(j * 0.24 + g.T),
                    10,
                    "1e7052" if j % 2 else GOLD,
                )
    water(266, 570, 0.4 + 0.5 * h)


def ocean_flight(i, u, v, w):
    sea.ocean(9 if i >= 8 else i)
    if i <= 3:
        hill(139, 557, 0.75)
    if 5 <= i <= 7:
        hill(414, 612 - 140 * (v if i == 5 else 1), 0.83)
        water(388, 578, 0.83)
    fly = i in (3, 4, 7, 8, 9)
    x = 170 + 157 * v if fly else 166
    sea.hero(
        x,
        365 + 15 * w - 105 * (v if i == 3 else 0),
        0.97 * (1 - 0.74 * v if i == 9 else 1),
        58 * v if i == 3 else 54 if fly else 9 * w,
        "fly" if fly else "bow" if i in (2, 6) else "stop",
    )


def ring(i, u, v, w):
    grove()
    sea.hero(151, 432 + 12 * w, 0.71, 11 * w, "bow" if i in [2, 7] else "stop")
    p = 0 if i < 5 else v if i == 5 else 1
    x = 231 + 124 * p
    y = 423 - 62 * (v if i == 4 else 1 if i > 4 else 0) + 6 * w
    actor(
        "r",
        393,
        268,
        0.97,
        face=-1,
        hands=((-52, 211), (max(38, min(133, 393 - x)), y - 251)),
        nod=12 + 7 * w,
    )
    if i not in (1, 2, 3):
        sun(x, y, 20 + 3 * w)
        oval(x, y, 20, 22, GOLD, 7)
        gem(x, y - 20, 9)
    if i >= 7:
        court.flowers(g.T)


def varaha(i, u, v, w):
    sea.ocean(2 if i < 8 else 1)
    s = 0.33 if i < 4 else 0.33 + 0.82 * v if i == 4 else 1.15
    y = (
        375
        + 11 * w
        + (137 * v if i == 5 else 137 if i == 6 else 137 - 210 * v if i == 7 else -73 if i > 7 else 0)
    )
    x = 219 + 21 * w
    if i >= 2:
        with at(x, y, s):
            for j in range(4):
                a = -100 + 42 * (j % 2) + 133 * (j // 2)
                line((a, 45), (a + 29 * sin(g.T * 3 + j * 3), 126), 28, "30224d")
            oval(-14, 0, 154, 89, ("6976aa", "1c1743", -98, 75))
            oval(100, -35, 83, 80, ("6976aa", "302154", -109, 43))
            path(INK, (52, -84), (16, -160), (106, -90))
            oval(165, -5, 54, 37, "604677")
            oval(207, -10, 19, 29, "ba7e91")
            eye(133, -49, 11)
            for j in range(2):
                a = 143 + j * 39
                path(LIGHT, (a, 19), (a + 51, -9, a + 48, -91), (a + 32, -26, a - 4, -5))
            with at(91, -51, 0.75):
                g.crown(False)
    ex, ey = (x + 176 * s, y - 139 * s) if i >= 7 else (346, 561 + 55 * v)
    if i not in (2, 3, 4):
        dot(ex, ey, 76, ("61f6fd", "2a6ac9", "132b68", ex - 14, ey - 23, 84))
        path(
            "7ccf62",
            (ex - 58, ey - 18),
            (ex - 28, ey - 58),
            (ex + 41, ey - 28),
            (ex + 14, ey + 26),
            (ex - 16, ey + 57),
        )
    water(280, 583, 0.7)


def kaliya(i, u, v, w):
    sea.ocean(2 if i < 7 else 1)
    for j in [-1, 1, 0]:
        snake_y = 490 + abs(j) * 42 + 9 * w
        sea.snake(295 + j * 112 + (340 * v if i == 9 else 0), snake_y, 0.64, 12 + 7 * w)
    if i < 3:
        for j in range(36):
            dot((91 * j + 22 * g.T) % 540, 536 - (67 * j + 18 * g.T) % 222, 24, "608f32be")
    if i >= 2:
        y = 363 - 143 * (v if i == 5 else 1 if i >= 6 else 0) - 133 * sin(pi * u) * (i == 2)
        actor(
            "k",
            248,
            y + 9 * w,
            0.57,
            walk=g.T * 86 if i in (6, 7) else None,
            hands=((-143, 65 + 41 * w), (145, 63 - 42 * w)),
            nod=8 * w,
        )
        if i in (3, 4):
            for j in range(3):
                oval(245, 426 + j * 41, 87 + 11 * w, 26, "24526b", 23)
        if i == 8:
            for x in [71, 461]:
                actor("w", x, 416, 0.5, hands=PRAY, nod=12 * w)
        water(251, 579, 0.75)


def gajendra(i, u, v, w):
    sea.ocean(1)
    with at(192, 447, 0.86):
        for x in (-76, 72):
            line((x, 44), (x + 16 * w, 179), 48, "65739b")
        oval(-24, 0, 140, 104, ("b3bace", "49557f", -87, 111))
        dot(89, -33, 84, "8791af")
        oval(28, -29, 58, 84, "576583")
        eye(119, -45, 10)
        path(LIGHT, (112, 3), (109, 86, 192, 42), (141, 37))
        h = 61 - 211 * (v if i == 5 else 1 if i > 5 else 0) + 19 * w
        path("909db9", (144, -10), (178, 151, 226, 77, 228 + w * 22, h), w=32)
        if i >= 5:
            g.lotus(228 + w * 22, h, 1.63)
        for j in range(10):
            gem(41 + j * 12, -96 + 10 * sin(j * 0.3), 9)
    if i < 9:
        with at(275 + 339 * (v if i == 8 else 0), 591 + 4 * w):
            oval(57, 14, 130, 32, "225535")
            oval(5, -3, 61, 14, "709d44")
            eye(43, -18, 8)
    if i >= 6:
        with at(281, 211 + 16 * w):
            for d in [-1, 1]:
                with at(0, 0, 1, w * 25, d):
                    for j in range(7):
                        oval(114, 24 + j * 10, 97 - j * 7, 16, "e09528" if j % 2 else LIGHT)
            actor("k", 0, -74, 0.45, peacock=False, sit=True)
            oval(0, 53, 44, 32, "be5929")
            path(GOLD, (-21, 49), (0, 92), (20, 49))
        oval(316, 230 + 296 * (v if i == 7 else 1 if i >= 8 else 0), 42, 13, GOLD, 6)
    water(195, 600, 0.43)


def narasimha(i, u, v, w):
    g.background("hall")
    g.courtyard()
    rise = 0 if i < 6 else v if i == 6 else 1
    for d in [-1, 1]:
        with at(265 + 151 * d * rise, 355, 1, 15 * d * rise, d):
            rect(0, -251, 77, 539, ("ffcc85", "98422b", -220, 190))
            rect(48, -250, 16, 534, GOLD)
            if i >= 4:
                path(LIGHT, (0, -215), (27, -65), (0, 10), (47, 150), (0, 234), w=6)
    if i < 8:
        fall = v if i == 7 else 0
        with at(422, 280 + 220 * fall, 0.84, -55 * fall, -1):
            actor("s", 0, 0, 1, hands=((-68, 167), (77, 161)), nod=7 * w, talk=True, role="boy")
            g.crown(False)
            if i in (2, 3):
                with at(77, 161, 1, 87 - 81 * (v if i == 3 else 0)):
                    line((0, 0), (0, -198), 12, GOLD)
                    dot(0, -198, 38, GOLD)
    if i >= 5:
        sun(265, 310, 73 + 23 * w)
    if i >= 6:
        with at(274, 252, 0.64 + 0.36 * rise):
            actor("k", 0, 0, 1, hands=((-146, 117 + 36 * w), (140, 103 - 44 * w)), peacock=False)
            with at(0, 0, 1, 4 * w):
                for j in range(26):
                    with at(0, 0, 1, j * 360 / 26):
                        oval(0, 72, 22, 46, ("efb34b", "722618", 36, 118))
                dot(0, 3, 72, "e69338")
                g.crown(False)
                for d in [-1, 1]:
                    eye(26 * d, 4, 11)
                    oval(17 * d, 37, 24, 18, "ffdb9d")
                path(INK, (-14, 23), (14, 23), (0, 37))
                line((0, -28), (0, -8), 4, LIGHT)
    actor("s", 94, 413, 0.5, hands=PRAY, nod=15 * w, role="boy")
    if i == 9:
        court.flowers(g.T)


def vamana(i, u, v, w):
    g.background("hall")
    g.courtyard()
    size = 0.56 + 0.65 * (v if i == 4 else 1 if i > 4 else 0)
    step = (v-1)*min(94,65/size) if i in (0,5,6) else 0
    if i <= 3:
        with at(165+step*size, 323):
            line((41, 101), (41, -121), 6, GOLD)
            path("ee7825", (-84, -85), (41, -200, 159, -85))
    actor(
        "k",
        158+step*size,
        340 - 91 * (i >= 5),
        size,
        role="vamana" if i < 4 else None,
        hands=((-68, 176), (121, 101 + 24 * w)),
        peacock=False,
        walk=step if i in (0,5,6) else None,
    )
    court.elder(399, 281 + 156 * (i >= 7), 0.76, 14 * w + 19 * (i >= 7), True, 1 if i >= 7 else v)
    if i in [5, 6]:
        cosmos(347, 163, 0.61)
    if i == 9:
        with at(395, 185 + 143 * v):
            oval(0, 0, 40, 75, GOLD)
            for k in range(5):
                dot(k * 17 - 34, -71 + k * 3, 10, LIGHT)


def frame(title, i, u, t, width=720):
    surface = sk.Surface(width, width * 16 // 9)
    g.C = surface.getCanvas()
    g.T = t
    g.C.scale(width / 540, width / 540)
    v, w = ease(u), sin(t * 2.8)
    if not isinstance(title,str):
        from live_stage import draw
        draw(title,i,u,v,w)
    elif title == "Rama lifts the bow at Mithila":
        court.shot(i, u)
    elif title == "Hanuman meets Surasa":
        sea.shot(i, u)
    elif title == "Krishna welcomes Sudama":
        g.shot("hungry request rice gift arrive embrace wash taste return palace".split()[i], u)
    else:
        zoom = 1 + 0.09 * (v if i % 2 else 1 - v) + (0.15 if i in (1, 4, 8) else 0)
        # Cut to the moving focal point in the middle of long shots. The
        # pose clock continues across the cut, and captions remain screen-fixed.
        x, y = 270, 367
        if i >= 2 and 0.33 <= u < 0.66 and title in DETAILS:
            x, y, scale = DETAILS[title].get(i, (270, 367, 1))
            zoom *= scale
        if g.set_scene:
            zoom=1+.025*(v if i%2 else 1-v)
            x,y=270,367
        dx = max(540 * (1 - zoom), min(0, 270 - x * zoom))
        dy = max(960 * (1 - zoom), min(0, 367 - y * zoom))
        with at(dx, dy, zoom):
            DRAW[title](i, u, v, w)
        g.finish()
    return surface.makeImageSnapshot()


DRAW = {
    "Krishna lifts Govardhana": mountain,
    "Shiva drinks the poison": lambda *a: shiva(*a, False),
    "Vishnu frees Gajendra": gajendra,
    "Hanuman crosses the ocean": ocean_flight,
    "Varaha raises the earth": varaha,
    "Krishna subdues Kaliya": kaliya,
    "Narasimha appears from the pillar": narasimha,
    "Vamana asks for three steps": vamana,
    "Matsya guides the boat": matsya,
    "Hanuman gives Sita the ring": ring,
    "Krishna shows Yashoda the universe": yashoda,
    "Shiva receives the Ganga": lambda *a: shiva(*a, True),
    "Kurma supports Mount Mandara": kurma,
}

DETAILS = {
    "Matsya guides the boat": {
        2: (319, 426, 1.43),
        3: (304, 453, 1.26),
        5: (192, 394, 1.26),
        6: (295, 540, 1.22),
        7: (367, 494, 1.45),
        8: (313, 568, 1.35),
    },
    "Krishna shows Yashoda the universe": {
        2: (152, 268, 1.39),
        3: (319, 382, 1.42),
        5: (270, 372, 1.42),
        7: (270, 381, 1.68),
        9: (234, 307, 1.32),
    },
    "Hanuman gives Sita the ring": {
        3: (379, 287, 1.41),
        4: (243, 387, 1.6),
        5: (304, 357, 1.62),
        7: (371, 292, 1.46),
    },
    "Krishna lifts Govardhana": {
        2: (274, 545, 1.42),
        4: (260, 304, 1.38),
        7: (316, 291, 1.24),
        8: (271, 357, 1.18),
    },
    "Shiva receives the Ganga": {
        2: (88, 360, 1.43),
        5: (300, 211, 1.35),
        6: (301, 161, 1.49),
        8: (364, 283, 1.28),
    },
    "Shiva drinks the poison": {
        2: (270, 422, 1.48),
        5: (300, 241, 1.3),
        7: (351, 273, 1.39),
        8: (300, 308, 1.45),
    },
    "Narasimha appears from the pillar": {
        3: (298, 316, 1.3),
        4: (268, 317, 1.45),
        6: (274, 285, 1.26),
        8: (130, 373, 1.28),
    },
    "Vishnu frees Gajendra": {
        2: (264, 531, 1.4),
        4: (295, 420, 1.3),
        5: (357, 362, 1.33),
        7: (324, 433, 1.26),
    },
    "Kurma supports Mount Mandara": {3: (261, 442, 1.28), 5: (237, 605, 1.33), 6: (252, 557, 1.18)},
    "Varaha raises the earth": {2: (243, 365, 1.56), 5: (298, 435, 1.24), 7: (337, 320, 1.18)},
    "Krishna subdues Kaliya": {3: (242, 412, 1.33), 6: (255, 326, 1.23), 8: (165, 407, 1.28)},
    "Vamana asks for three steps": {2: (164, 337, 1.32), 3: (379, 296, 1.39), 7: (393, 387, 1.34)},
    "Hanuman crosses the ocean": {2: (176, 346, 1.24), 5: (359, 477, 1.21), 8: (301, 378, 1.21)},
}
