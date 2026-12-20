"""Turn story beats into data for the offline Three.js stage."""

import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
CAST = set(
    "krishna rama vishnu shiva hanuman lion boy infant vamana king sita mother sage balarama varaha guard guardess father prince monkey matsya kurma elephant crocodile serpent".split()
)

# Pronouns in the catalogue refer to the preceding beat. Resolve those roles
# explicitly. Newly selected stories use the existing English scene planner.
ROLES = {
    "Krishna lifts Govardhana": "krishna boy mother boy mother+krishna krishna krishna krishna krishna+boy krishna",
    "Shiva drinks the poison": "shiva shiva shiva sage sage+shiva shiva shiva shiva shiva shiva",
    "Vishnu frees Gajendra": "elephant+crocodile elephant elephant elephant elephant elephant vishnu vishnu elephant elephant+vishnu",
    "Hanuman crosses the ocean": "hanuman " * 10,
    "Varaha raises the earth": "varaha " * 10,
    "Krishna subdues Kaliya": "krishna serpent krishna+serpent serpent+krishna krishna krishna krishna+serpent serpent mother+krishna krishna+serpent",
    "Narasimha appears from the pillar": "king+boy boy king king king king lion lion+king boy+lion lion+boy",
    "Vamana asks for three steps": "vamana king+vamana vamana king vamana vamana vamana king king vamana+king",
    "Hanuman meets Surasa": "serpent hanuman serpent+hanuman hanuman serpent hanuman hanuman+serpent hanuman serpent+hanuman hanuman",
    "Krishna welcomes Sudama": "sage mother+sage mother sage sage krishna+sage krishna+sage krishna sage sage+mother",
    "Rama lifts the bow at Mithila": "guard rama guard king rama rama rama king king rama+sita",
    "Matsya guides the boat": "matsya king+matsya matsya matsya matsya+king sage matsya matsya matsya matsya+king",
    "Hanuman gives Sita the ring": "hanuman sita hanuman+sita sita hanuman+sita sita sita sita hanuman+sita sita",
    "Krishna shows Yashoda the universe": "boy mother mother+krishna krishna krishna mother+krishna krishna mother+krishna mother mother+krishna",
    "Shiva receives the Ganga": "shiva sage sage shiva shiva shiva shiva sage shiva shiva",
    "Kurma supports Mount Mandara": "kurma " * 10,
}


def plan(title, beat, prompt, deity, portion=None):
    from live_stage import compose

    text = prompt.lower()
    shot = compose(
        re.sub(
            r"\b(prahlada|prahlad|hiranyakashipu|narasimha|varaha|vamana|kurma|matsya|kaliya|gajendra)\b",
            "",
            text,
        ),
        deity,
    )
    if title in ROLES:
        cast = ROLES[title].split()[beat].split("+")
    else:
        cast = list(shot.cast)
        for name, role in [
            ("narasimha", "lion"),
            ("prahlada", "boy"),
            ("hiranyakashipu", "king"),
            ("gajendra", "elephant"),
            ("kaliya", "serpent"),
            ("varaha", "varaha"),
            ("vamana", "vamana"),
            ("kurma", "kurma"),
            ("matsya", "matsya"),
        ]:
            if name in text and role not in cast:
                cast.insert(0, role)
        cast = cast[:2]
        if "lankini" in text:
            cast = ["guardess" if k == "guard" else k for k in cast]
    if not cast or not set(cast) <= CAST:
        raise ValueError("Unsupported cast")
    loc, g, prop = shot.location, shot.gesture, shot.prop
    if title in ROLES:
        if title.startswith(("Narasimha", "Rama", "Vamana")):
            loc = "palace"
        if title.startswith(
            (
                "Kurma",
                "Varaha",
                "Matsya",
                "Vishnu frees",
                "Shiva drinks",
                "Hanuman crosses",
                "Hanuman meets",
                "Krishna subdues",
            )
        ):
            loc = "sea"
        if title.startswith("Narasimha"):
            g = "speak pray give strike reveal reveal grow lift pray bless".split()[
                beat
            ]
            if 2 <= beat <= 5:
                prop = "pillar"
        if title.startswith("Rama") and beat < 7:
            prop = "bow"
        if title.startswith("Hanuman gives") and beat in (0, 4, 5, 6, 9):
            prop = "ring"
        if title.startswith("Krishna lifts") and beat >= 6:
            prop = "mountain"
        if title.startswith("Kurma"):
            prop = "mountain"
        if title.startswith("Varaha") and beat >= 6:
            prop = "earth"
        if title.startswith("Shiva receives"):
            loc = "sea"
        if title.startswith("Matsya") and beat >= 5:
            prop = "boat"
        if title.startswith("Shiva drinks") and beat < 9:
            prop = "poison"
        if title.startswith("Shiva receives") and beat >= 4:
            prop = "ganga"
        if title.startswith("Krishna subdues") and beat == 6:
            g = "dance"
    if prop != "pillar":
        for action, pattern in [
            ("pray", r"prays?|bows\b|meditat|namaste"),
            ("bless", "bless"),
            ("grow", "grow|expand"),
            ("shrink", "shrink"),
            ("dance", "dance"),
            ("fly", r"flies|fly|flight"),
            ("strike", "strike|breaks"),
            ("lift", "raises|lifts"),
            ("give", "offer|hands over|takes it"),
        ]:
            if re.search(pattern, text):
                g = action
                break
    return dict(
        cast=cast,
        location=loc,
        gesture=g,
        prop=prop,
        beat=beat,
        offset=getattr(portion, "offset", 0),
        span=getattr(portion, "span", 1),
    )


def encode(shot, start, seconds, target, deadline, width=720, fps=24):
    frames = math.ceil(seconds * fps)
    job = dict(shot, start=start, frames=frames, fps=fps)

    def remaining():
        left = deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError("3D time budget exhausted")
        return left

    ff = shutil.which("ffmpeg")
    if not ff:
        import imageio_ffmpeg

        ff = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory() as work:
        with open(Path(work) / "data.bin", "wb") as out:
            subprocess.run(
                ["node", str(ROOT / "stage.mjs"), json.dumps(job)],
                cwd=work,
                stdout=out,
                timeout=min(60, remaining()),
                check=True,
            )
        cmd = [
            ff,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgba",
            "-s",
            f"{width}x{width*16//9}",
            "-r",
            str(fps),
            "-i",
            "-",
            "-vf",
            "vflip",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            str(Path(target).resolve()),
        ]
        with subprocess.Popen(
            [sys.executable, str(ROOT / "raster.py"), str(width)],
            cwd=work,
            stdout=subprocess.PIPE,
        ) as renderer:
            try:
                subprocess.run(
                    cmd, stdin=renderer.stdout, timeout=remaining(), check=True
                )
                if renderer.wait(timeout=remaining()):
                    raise RuntimeError("3D renderer failed")
            finally:
                if renderer.poll() is None:
                    renderer.kill()
    return frames
