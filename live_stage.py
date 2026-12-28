"""Compile narrated scene descriptions into a constrained two-character stage."""

import re
from epic_rotation import HEROES
from typing import NamedTuple
from math import sin, pi
import sudama_motion as g
import surasa_motion as sea
from sudama_motion import at, path, oval, line, dot, GOLD, LIGHT, actor


class Shot(NamedTuple):
    cast: tuple
    location: str
    gesture: str
    prop: str


def choice(text, rules, default):
    return next((name for name, pattern in rules if re.search(pattern, text)), default)


def compose(prompt, deity):
    t = prompt.lower()
    aliases = {
        "yasoda": "mother",
        "yashoda": "mother",
        "devaki": "mother",
        "queen": "mother",
        "woman": "mother",
        "vasudeva": "father",
        "akrura": "sage",
        "durvasa": "sage",
        "dhruva": "boy",
        "lankini": "guard",
        "ambarisha": "king",
        "nanda": "father",
        "brahmin": "sage",
        "guru": "sage",
        "child": "boy",
        "vanaras": "monkey",
        "hanuma": "hanuman",
        "sri rama": "rama",
        "vritra":"guard", "indrajit":"guard", "mohini":"mother", "rahu":"guard", "uttara": "prince", "drona":"sage", "jarasandha":"king", "vali":"monkey", "brihannala":"arjuna",
        "sri krishna": "krishna",
        "demon": "guard",
        "ravana": "king",
        "devotee": "sage",
        "narayana": "vishnu",
    }
    names = "rama hanuman sita shiva vishnu krishna balarama king mother father guard boy sage prince monkey".split()
    names += sorted(HEROES)
    found = re.findall(r"\b(" + "|".join(names + list(aliases)) + r")\b", t)
    cast = list(dict.fromkeys(aliases.get(a, a) for a in found))
    if deity.lower() in cast and cast.index(deity.lower()) >= 2:
        cast[1] = deity.lower()
    location = choice(
        t,
        [
            ("sea", "river|ocean|water|lake|wave|bridge|flood|shore"),
            ("palace", "hall|palace|gate|lanka|prison|city|throne|court"),
            ("sky", "sky|heaven|cloud|flight"),
        ],
        "grove",
    )
    gesture = choice(
        t,
        [
            ("duel", r"duel|wrestl|fight|strikes|attacks|clash|deflect|parries|shoots"),
            ("pray", "pray|bow[s ]+in|kneel|meditat|folded|namaste|worship"),
            ("leap", "leap|jump|fly|flies|soar|spring"),
            ("embrace", "embrac|hug|reunit|cradle"),
            ("walk", "walk|enter|approach|cross|journey|arrive|stride|runs|flee|chase"),
            ("lift", "rais|lift|hold.*high|throw|pull|shake|break|strike|swing"),
            (
                "give",
                "offer|give|present|touch|hand[s ]+over|return|receive|carry|bless|takes",
            ),
            ("look", "look|glance|gaze|see|appear|reveal|turn|shine"),
        ],
        "speak",
    )
    prop = choice(
        t,
        [
            ("wheel", "chariot wheel|cartwheel"),
            ("mace", r"\b(mace|gada)\b"),
            ("spear", "spear|shakti|dart|thunderbolt"),
            ("armour", "armour|armor|kavacha"),
            ("bridge", "bridge|boulder"),
            ("fire", "fire|flame|burn"),
            ("rope", "rope|binding|ties|mortar"),
            ("pot", "pot|curd|butter"),
            ("discus", "discus|chakra"),
            ("conch", "conch"),
            ("flute", "flute"),
            ("trees", "trees|palm|grove"),
            ("bow", r"arrow|bowstring|bow in|a bow\b"),
            ("lotus", "lotus|flower"),
            ("ring", "ring|jewel|gem"),
            ("baby", "infant|baby|newborn"),
            ("vision", "divine|vision|cosmic"),
            ("fruit", "fruit|mango"),
        ],
        "",
    )
    if prop == "baby" and "krishna" in cast:
        cast[cast.index("krishna")] = "infant"
    return Shot(tuple(cast[:2] or (deity.lower(),)), location, gesture, prop)


def draw(shot, i, u, v, w):
    from devotional_stage import grove, cosmos, water
    from mithila_motion import dhanush, flowers

    cast, place, act, prop = shot
    zoom = 1 + 0.06 * (v if i % 2 else 1 - v) + (0.16 if i in (1, 4, 8) else 0)
    if g.set_scene:
        zoom=1+0.028*(v if i%2 else 1-v)
    with at(270 * (1 - zoom), 332 * (1 - zoom), zoom):
        if place == "sky" and g.set_scene:
            g.set_scene()
        elif place in ("sea", "sky"):
            sea.ocean(i % 5)
            if prop == "bridge":
                for j in range(12):
                    oval(
                        16 + 48 * j,
                        583 + 9 * sin(j) + 93 * (1 - g.ease(3 * v - j / 6)),
                        37,
                        24,
                        ("fed68c", "89504b", -24, 24),
                    )
            else:
                water(272, 597, 0.45)
        elif place == "palace":
            g.background("hall")
            g.courtyard()
        else:
            grove()
        if prop == "vision":
            cosmos(266, 244, 0.91)
        if prop == "fire":
            for j in range(21):
                x = (j * 101) % 540
                h = 243 + 62 * sin(j + g.T * 4)
                path(
                    ("ff4621", "fff89f", h, 610),
                    (x - 53, 610),
                    (x + 65, h + 58, x + 36 * w, h),
                    (x + 72, 561),
                    (x + 43, 612),
                )
        for j in (reversed(range(len(cast))) if prop=="armour" else range(len(cast))):
            who=cast[j]
            sign = 1 - 2 * j
            x = 270 - sign * (115 if len(cast) > 1 else 0)
            if g.set_scene and len(cast)==1 and act not in ("walk","leap"):
                x += (-56,48,0,32,-32)[i%5]
                sign = -1 if x>270 else 1
            if act == "walk":
                x -= sign * (1 - v) * 84
            if act == "embrace":
                x += sign * 72 * v
            if act == "leap" and "jatayu" not in cast:
                x += sign * (v - 0.5) * 117
            scale = 0.9 if len(cast) > 1 else 1.03
            if g.set_scene and len(cast)==1 and act not in ("walk","leap"):
                scale=(.94,1.04,.85,1.01,.91)[i%5]
            if who in ("boy", "infant"):
                scale = 0.55 if who == "boy" else 0.34
            y = 632 - 397 * scale - 118 * sin(pi * u) * (act == "leap" and ("jatayu" not in cast or who=="jatayu"))
            if who == "infant":
                y -= 91
            with at(x, y, scale, 0, sign):
                if act != "walk" and who not in ("hanuman","monkey"):
                    g.fit_cast(-135,-175,190 if prop else 140,420)
                if who=="jatayu":
                    with at(0,175,1,-12*w):
                        for side in (-1,1):
                            with at(0,0,1,35*w,side):
                                for k in range(7):
                                    path("823d29",(0,0),(72,-80,152-k*9,-85+k*14),(86,22,0,22))
                                    line((26,0),(145-k*9,-83+k*14),2,GOLD)
                        oval(0,0,40,74,"582833")
                        oval(23,-61,35,32,LIGHT)
                        path(GOLD,(46,-65),(88,-53,63,-33),(57,-46),(39,-49))
                        dot(33,-69,5,"170f21")
                    continue
                if who in ("hanuman", "monkey","sugriva","angada"):
                    fly = act == "leap"
                    sea.hero(
                        0,
                        189 if act == "walk" else 245 if fly else 172,
                        0.82 if fly else 0.98,
                        0 if act == "walk" else 47 if fly else 5 * w,
                        "fly" if fly else "bow" if act == "pray" else "stop",
                        travel=84 * v / (scale * 0.98) if act == "walk" else None,
                    )
                    continue
                role = {
                    "boy": "boy",
                    "guard": "boy",
                    "father": "boy",
                    "shiva": "shiva",
                    "prince": "boy",
                    "king": "boy",
                }.get(who)
                skin = (
                    "w"
                    if who == "mother"
                    else (
                        "r"
                        if who == "sita"
                        else (
                            "s"
                            if who
                            in (
                                "sage",
                                "boy",
                                "father",
                                "king",
                                "guard",
                                "prince",
                                "balarama",
                            )
                            else "k"
                        )
                    )
                )
                if who in HEROES:
                    skin,role=("w",None) if who=="aditi" else ("s","boy")
                emphasis = g.ease(2 * u) if j == 0 else g.ease(2 * u - 0.7)
                a = sin(pi * emphasis)
                left = (-73, 168 + 21 * w)
                right = (93, 131 + 26 * w)
                if act=="duel":
                    phase=sin(pi*(u*2-j*.3))
                    right=(108+41*phase,101-53*phase)
                    left=(-43,111+42*phase)
                if act == "lift":
                    right = (134+8*sin(i), 168 - 158 * emphasis)
                    left = g.blend(left,(-60,93) if i%2 else (4,145),emphasis)
                if act=="speak":
                    left=g.blend(left,(-123,94),a if i%2 else 0)
                    right=g.blend(right,(124,75),a if i%2==0 else 0)
                if act == "give":
                    right = (66 + 74 * emphasis, 161 - 58 * emphasis)
                if act == "look":
                    right = (95, 147 - 82 * v)
                if act == "pray":
                    join = g.ease(u * 3)
                    left, right = (
                        g.blend((side * 80, 182), (side * 10, 125), join)
                        for side in (-1, 1)
                    )
                if act == "embrace":
                    left = g.blend((-84, 175), (62, 112), v)
                    right = (136, 154 - 61 * v)
                if act == "walk":
                    left, right = (-72, 215), (72, 215)
                if act == "leap":
                    lift = sin(pi * u) ** 2
                    left, right = (
                        g.blend((-70, 191), (-132, 68), lift),
                        g.blend((70, 191), (139, 51), lift),
                    )
                if prop == "flute" and not j:
                    left, right = (-19, 35), (83, 50)
                actor(
                    skin,
                    0,
                    0,
                    1,
                    hands=(left, right),
                    role=role,
                    peacock=who in ("krishna", "infant"),
                    walk=84 * v / scale if act == "walk" else None,
                    prayer=join if act == "pray" else 0,
                    airborne=sin(pi * u) ** 2 if act == "leap" else 0,
                    talk=act == "speak" and j == 0,
                    eyes=act == "pray",
                    nod=(14 * a if act == "pray" else 6 * w - 9 * emphasis),
                )
                if who in HEROES and who not in ("aditi","bharata"):
                    g.crown(False)
                    if who=="karna":
                        for side in (-1,1):
                            oval(side*54,26,10,15,GOLD,5)
                        if prop=="armour" and act!="give":
                            path("c8751b",(-53,92),(53,92),(43,178),(0,201),(-43,178))
                            dot(0,135,19,GOLD)
                    else:
                        line((-40,-42),(40,-42),8,"9d2135" if who=="abhimanyu" else GOLD)
                if who in ("king", "guard", "balarama"):
                    g.crown(False)
                if j:
                    continue
                hx, hy = right
                if prop=="wheel":
                    with at(hx,hy,1,g.T*55):
                        oval(0,0,65,65,GOLD,8)
                        for n in range(8):
                            with at(0,0,1,n*45):
                                line((0,0),(0,63),4,GOLD)
                if prop in ("mace","spear"):
                    with at(hx,hy,1,20+24*w):
                        line((0,44),(0,-101),8,GOLD)
                        if prop=="mace":
                            oval(0,-96,28,31,GOLD)
                        else:
                            path(LIGHT,(0,-150),(-16,-94),(16,-94))
                if prop=="armour" and act=="give":
                    path(GOLD,(hx-32,hy),(hx+32,hy),(hx+21,hy+57),(hx,hy+71),(hx-21,hy+57))
                if prop == "lotus":
                    g.lotus(hx, hy, 2.1)
                if prop == "bow":
                    dhanush(hx, hy, 0.62, 10 * w)
                if prop == "ring":
                    oval(hx, hy - 24, 20, 20, GOLD, 7)
                if prop == "flute":
                    line((-43, 31), (131, 57), 10, GOLD)
                if prop == "discus":
                    with at(hx, hy - 51, 1, g.T * 360):
                        oval(0, 0, 42, 42, GOLD, 8)
                        for j2 in range(10):
                            with at(0, 0, 1, 36 * j2):
                                line((0, 0), (0, 48), 4, LIGHT)
                if prop == "conch":
                    for k in range(6):
                        oval(hx + k * 3, hy - 49 + 8 * k, 26 - 4 * k, 11, LIGHT)
                if prop == "pot":
                    oval(hx, hy - 22, 49, 43, "bf592e")
                    oval(hx, hy - 57, 40, 12, LIGHT)
                if prop == "fruit":
                    dot(hx, hy - 21, 24, "ff9937")
                if prop == "rope":
                    for k in range(3):
                        oval(0, 178 + 10 * k, 79 - 20 * v, 12, GOLD, 5)
        if i == 9:
            flowers(g.T)
    g.finish()
