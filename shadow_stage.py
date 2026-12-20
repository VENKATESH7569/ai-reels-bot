"""Shadow theatre for the hand-blocked catalogue and newly composed episodes."""

from typing import NamedTuple
from zlib import crc32

import skia as sk
import devotional_stage
import sudama_motion as g
from cinematic_shadow import backdrop
from math import sin


class Portion(NamedTuple):
    title: str
    offset: float
    span: float


def portion(title, index, timings, beat):
    """When narration splits a beat, play the movement once across both lines."""
    group = [
        j for j in range(len(timings)) if round(j * 9 / (len(timings) - 1)) == beat
    ]
    total = sum(timings[j] for j in group)
    return Portion(
        title,
        sum(timings[j] for j in group if j < index) / total,
        timings[index] / total,
    )


def scenery(subject, beat, width, t):
    # Stable across runners. Vary mountain contours, light and sun position even
    # for successive shots in the same location or a 12-line script.
    seed = crc32(repr((subject, beat)).encode())
    place = getattr(subject, "location", "")
    if not place:
        from storyboards import BOARDS
        from live_stage import compose

        text = BOARDS[subject].split("|")[beat]
        place = compose(text, "Krishna").location
        if place == "grove":
            if subject.startswith(
                (
                    "Hanuman crosses",
                    "Hanuman meets",
                    "Varaha",
                    "Matsya",
                    "Kurma",
                    "Vishnu frees",
                    "Krishna subdues",
                )
            ):
                place = "sea"
            elif subject.startswith(
                ("Rama lifts", "Vamana", "Narasimha", "Krishna welcomes")
            ):
                place = "palace"
            elif subject.startswith(("Shiva", "Krishna lifts")):
                place = "mountain"
    colors = {
        "sea": (5, 0, 8, 4),
        "sky": (4, 3, 8, 0),
        "palace": (2, 3, 7, 9),
        "grove": (9, 7, 2, 8),
    }.get(place, (0, 2, 3, 4, 5, 7, 8, 9))
    index = colors[
        (beat + crc32(repr(getattr(subject, "cast", subject)).encode())) % len(colors)
    ]
    image = backdrop(index, width, seed, place)

    def draw():
        with g.at(270, 370, 1.075):
            g.C.translate(-270 + 13 * sin(0.39 * t), -370 + 6 * sin(0.6 * t))
            g.C.drawImageRect(image, sk.Rect.MakeWH(540, 960))
        for j in range(18):
            x = (j * 93 + t * (6 + j % 4)) % 760 - 110
            g.oval(x, 90 + (seed + j * 67) % 345, 36 + 9 * (j % 6), 2, "32fff3ce")

    return draw


def frame(subject, beat, u, t, width=720):
    if isinstance(subject, Portion):
        u = subject.offset + subject.span * u
        subject = subject.title
    if subject == "Shiva receives the Ganga":
        from cinematic_shadow import render_beat

        return render_beat(beat, u, t, width)
    prior = g.SHADOW_MODE, g.set_scene
    try:
        g.SHADOW_MODE = True
        g.set_scene = scenery(subject, beat, width, t)
        if subject == "Narasimha appears from the pillar":
            from narasimha_theatre import render_beat

            return render_beat(beat, u, width)
        return devotional_stage.frame(subject, beat, u, t, width)
    finally:
        g.SHADOW_MODE, g.set_scene = prior
