"""Shadow theatre for the hand-blocked catalogue and newly composed episodes."""

from functools import lru_cache
from typing import NamedTuple

import cv2
import numpy as np
import skia as sk

import devotional_stage
import sudama_motion as g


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


@lru_cache(maxsize=1)
def inks():
    stops = [0, 44, 76, 115, 151, 188, 218, 246, 255]
    palette = np.array(
        [
            [10, 8, 20],
            [19, 13, 27],
            [44, 20, 29],
            [99, 34, 35],
            [163, 59, 30],
            [220, 113, 43],
            [249, 168, 68],
            [255, 221, 141],
            [255, 247, 203],
        ]
    )
    return (
        np.stack(
            [np.interp(np.arange(256), stops, col) for col in palette.T[::-1]], axis=-1
        )
        .astype(np.uint8)
        .reshape(256, 1, 3)
    )


def frame(subject, beat, u, t, width=720):
    if isinstance(subject, Portion):
        u = subject.offset + subject.span * u
        subject = subject.title
    if subject == "Shiva receives the Ganga":
        from cinematic_shadow import render_beat
        return render_beat(beat, u, t, width)
    if subject == "Narasimha appears from the pillar":
        from narasimha_theatre import render_beat

        return render_beat(beat, u, width)
    # Keep the native character joints, props and camera blocking in every story.
    prior = g.SHADOW_MODE
    try:
        g.SHADOW_MODE = True
        source = devotional_stage.frame(subject, beat, u, t, width)
    finally:
        g.SHADOW_MODE = prior
    grey = cv2.cvtColor(
        source.toarray(colorType=sk.kBGRA_8888_ColorType), cv2.COLOR_BGRA2GRAY
    )
    image = cv2.applyColorMap(grey, inks())
    return sk.Image.fromarray(
        cv2.cvtColor(image, cv2.COLOR_BGR2BGRA), colorType=sk.kBGRA_8888_ColorType
    )
