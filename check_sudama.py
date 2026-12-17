"""Read-only checks on the actual encoded preview."""

from pathlib import Path
import json
import re
import shutil
import subprocess
import sys


def check(path, meta):
    exe = shutil.which("ffmpeg")
    if not exe:
        import imageio_ffmpeg

        exe = imageio_ffmpeg.get_ffmpeg_exe()
    expected = json.loads(Path(meta).read_text(encoding="utf8"))["length"]
    r = subprocess.run(
        [
            exe,
            "-hide_banner",
            "-nostats",
            "-xerror",
            "-i",
            path,
            "-map",
            "0:v:0",
            "-map",
            "0:a:0",
            "-vf",
            "scale=270:480,blackdetect=d=0.04:pix_th=0.08,freezedetect=n=-60dB:d=1",
            "-af",
            "silencedetect=noise=-50dB:d=2,ebur128=peak=true:framelog=verbose",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    log = r.stderr
    problems = [
        line
        for line in log.splitlines()
        if any(x in line for x in ("black_start:", "freeze_start:", "silence_start:"))
    ]
    if problems:
        raise ValueError(problems[:10])
    frames = int(re.findall(r"frame=\s*(\d+)", log)[-1])
    loudness = float(re.findall(r"I:\s*(-?[\d.]+) LUFS", log)[-1])
    peak = float(re.findall(r"Peak:\s*(-?[\d.]+) dBFS", log)[-1])
    print(frames, "frames", loudness, "LUFS", peak, "dBTP")
    if not (
        "1080x1920" in log
        and "24 fps" in log
        and "Audio: aac" in log
        and abs(frames / 24 - expected) < 0.06
        and -21 <= loudness <= -12
        and peak < 0
    ):
        raise ValueError("Unexpected stream, duration or levels")
    print("No black frames, long freezes or extended silence detected.")


if __name__ == "__main__":
    check(sys.argv[1], sys.argv[2])
