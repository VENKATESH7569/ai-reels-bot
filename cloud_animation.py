"""Render the entire storyboard on CPU when the remote providers cannot finish it."""

import hashlib
import os
import math
import shutil
import subprocess
from pathlib import Path

from storyboards import BOARDS


def encode(title, beat, start, seconds, target, width=720, fps=24):
    from devotional_stage import frame, sk

    theatre = os.getenv("SHADOW_THEATRE") == "1"
    if theatre:
        from shadow_stage import frame
    exe = shutil.which("ffmpeg")
    if not exe:
        import imageio_ffmpeg

        exe = imageio_ffmpeg.get_ffmpeg_exe()
    frames = math.ceil(seconds * fps)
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
        f"{width}x{width*16//9}",
        "-r",
        str(fps),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        str(target),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for j in range(frames):
                image = frame(title, beat, j / (frames - 1), start + j / fps, width)
                if image.colorType() != sk.ColorType.kBGRA_8888_ColorType:
                    raise ValueError("Unexpected pixel format")
                proc.stdin.write(image.tobytes())
        finally:
            proc.stdin.close()
    if proc.returncode:
        raise RuntimeError("Animation encoder failed")
    return frames


def inspect(path, poster, frames):
    import cv2
    import numpy as np

    video = cv2.VideoCapture(str(path))
    last = None
    changes = 0
    try:
        for j in range(frames):
            ok, rgb = video.read()
            if not ok:
                raise ValueError("Incomplete character animation")
            small = cv2.resize(rgb, (90, 160), interpolation=cv2.INTER_AREA)[15:121]
            if small.mean() < 14 or small.std() < 9:
                raise ValueError("Empty character frame")
            if last is not None and np.mean(cv2.absdiff(last, small)) > 0.10:
                changes += 1
            if j == frames // 2 and not cv2.imwrite(str(poster), rgb):
                raise ValueError("Missing animated poster")
            last = small
    finally:
        video.release()
    if changes < frames * 0.45:
        raise ValueError("Insufficient motion in animated scene")


def render(script, timings, folder):
    if os.getenv("STAGE_3D") == "1" and os.getenv("SHADOW_THEATRE") == "1":
        import copy
        trial = copy.deepcopy(script)
        try:
            posters = _render(trial, timings, folder, True)
        except Exception as exc:
            print("[stage] 3D unavailable, rebuilding entire film in shadow theatre:", exc, flush=True)
        else:
            for scene, rendered in zip(script["scenes"], trial["scenes"]):
                scene["clip_source"] = rendered["clip_source"]
            script.update(animation_style="devotional-3d", animation_engine="project-3d")
            return posters
    return _render(script, timings, folder, False)


def _render(script, timings, folder, spatial):
    if spatial:
        import stage3d
        import time
        deadline = time.monotonic() + 12 * 60

    title = script["topic_title"]
    original = title in BOARDS
    if original:
        beats = BOARDS[title].split("|")
    else:
        from live_stage import compose

        shots = [compose(sc["image_prompt"], script["central_deity"]) for sc in script["scenes"]]
        if len(set(shots)) < 4 or not any(
            script["central_deity"].lower() in shot.cast
            or (script["central_deity"] == "Krishna" and "infant" in shot.cast)
            for shot in shots
        ):
            raise ValueError("No distinct supported actions or central figure for new episode")
        beats = [sc["image_prompt"] for sc in script["scenes"]]
    scenes = script["scenes"]
    if len(scenes) != len(timings) or not 10 <= len(scenes) <= 12:
        raise ValueError("Unsupported storyboard length")
    theatre = os.getenv("SHADOW_THEATRE") == "1"
    if theatre:
        script["animation_style"] = "shadow-theatre"
    posters = []
    start = 0.0
    for i, (scene, seconds) in enumerate(zip(scenes, timings)):
        if not 0.4 <= seconds <= 30:
            raise ValueError("Invalid scene duration")
        beat = round(i * 9 / (len(scenes) - 1)) if original else i
        path = Path(folder) / f"source-{i}.mp4"
        poster = Path(folder) / f"clipref-{i}.jpg"
        print("[stage]", title, i + 1, beats[beat], flush=True)
        subject = title if original else shots[i]
        if original and theatre:
            from shadow_stage import portion
            subject = portion(title, i, timings, beat)
        if spatial:
            shot = stage3d.plan(title, beat, beats[beat], script.get("central_deity", ""), subject)
            frames = stage3d.encode(shot, start, seconds, path, deadline)
        else:
            frames = encode(subject, beat, start, seconds, path)
        inspect(path, poster, frames)
        scene["clip_source"] = dict(
            url="project:stage3d/stage.mjs" if spatial else "project:shadow_stage.py" if theatre else "project:devotional_stage.py",
            license="original",
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            seconds=seconds,
            frames=frames,
            action=beats[beat],
        )
        posters.append(str(poster))
        start += seconds
    script["animation_engine"] = "project-3d" if spatial else "project-2d"
    return posters
