"""Private comparison render. Uses the archived project mix and no network."""

import json
import subprocess
import sys
from bisect import bisect_right
from pathlib import Path

import imageio_ffmpeg
import skia

import shadow_stage


def stamp(ms):
    n = round(ms / 10)
    return f"0:{n // 6000:02}:{n // 100 % 60:02}.{n % 100:02}"


def subtitles(scenes):
    text = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Main,Nirmala UI,48,&H00F5FBFF,&H0086CDFF,&H200A0605,&H80000000,-1,0,0,0,100,100,0,0,1,2.7,1,2,32,32,222,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    for scene in scenes:
        for cue in scene["captions"]:
            line = cue["text"]
            if len(line) > 19 and " " in line:
                j = min(
                    (k for k, c in enumerate(line) if c == " "),
                    key=lambda k: abs(k - len(line) / 2),
                )
                line = line[:j] + r"\N" + line[j + 1 :]
            text += (
                f"Dialogue: 0,{stamp(cue['startMs'])},{stamp(cue['endMs'])},Main,,0,0,0,,"
                + r"{\fad(45,25)}"
                + line
                + "\n"
            )
    return text


def render(root, out):
    data = json.loads((root / "script.json").read_text(encoding="utf8"))
    scenes = data["scenes"]
    assert (
        data["narrator"] == "Achird"
        and data["topic_title"] == "Shiva receives the Ganga"
        and len(scenes) == 10
    )
    out.mkdir(exist_ok=True)
    (out / "shadow.ass").write_text(subtitles(scenes), encoding="utf8")
    end = data["duration_seconds"]
    cuts = [s["captions"][0]["startMs"] / 1000 for s in scenes] + [end]
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgra",
        "-s",
        "720x1280",
        "-r",
        "30",
        "-i",
        "-",
        "-i",
        str((root / "reel.mp4").resolve()),
        "-map",
        "0:v",
        "-map",
        "1:a:0",
        "-vf",
        "ass=shadow.ass,format=yuv420p",
        "-c:a",
        "copy",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-movflags",
        "+faststart",
        "Shiva-Ganga.mp4",
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=out) as p:
        for frame in range(round(end * 30)):
            t = frame / 30
            beat = bisect_right(cuts, t) - 1
            u = (t - cuts[beat]) / (cuts[beat + 1] - cuts[beat])
            if frame % 300 == 0:
                print(frame, beat, flush=True)
            img = shadow_stage.frame(data["topic_title"], beat, u, t, 720)
            p.stdin.write(img.toarray(colorType=skia.kBGRA_8888_ColorType).tobytes())
        p.stdin.close()
        if p.wait():
            raise RuntimeError("Video encode failed")


if __name__ == "__main__":
    render(*map(Path, sys.argv[1:]))
