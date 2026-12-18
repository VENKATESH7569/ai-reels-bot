"""Generate a narration take and timed Telugu lettering. No artwork or publication."""

from pathlib import Path
import json, subprocess, os
import audio_mix, voice, music, video
from PIL import features


def build():
    assert features.check("raqm")
    s = json.loads(Path("saved/story.json").read_text(encoding="utf8"))["story"]
    s["display_title"]=s["title"]
    s["language"]="te"
    s["review_slot"]="reels-slots/2026-12-18-morning"
    Path("work").mkdir(exist_ok=True)
    Path("take").mkdir(exist_ok=True)
    video.WORK = "take"
    audio = video.paced_voice(s)
    assert len(audio) == len(s["scenes"])
    marks = []
    t = 0
    for i, (scene, file) in enumerate(zip(s["scenes"], audio)):
        d = voice.duration(file)
        if audio_mix.measure(file)[0] < -50:
            raise ValueError("Silent scene")
        marks.append(t)
        scene.update(start=t, duration=d, captions=[])
        plan = video.caption_plan(
            i, scene["narration"], d, "devotional", scene["captions"]
        )
        for cue, item in zip(scene["captions"], plan):
            cue["file"] = Path(item[0]).name
        t += d
        print(i, scene["image_prompt"], round(d, 2), flush=True)
    Path("work/list.txt").write_text(
        "".join("file '" + str(Path(a).resolve()) + "'\n" for a in audio)
    )
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            "work/list.txt",
            "-c:a",
            "pcm_s16le",
            "work/narration.wav",
        ],
        check=True,
    )
    music.compose(s, marks, t, "work/bed.wav", gentle=False)
    s["audio_mix"] = audio_mix.mix(
        "work/narration.wav", "work/bed.wav", "take/story.m4a"
    )
    level, peak = audio_mix.measure("take/story.m4a")
    print("Measured:", level, peak)
    assert -21 <= level <= -12 and peak < 0
    s.update(
        length=t, music_selection=dict(track="original"), loudness=level, peak=peak
    )
    Path("take/script.json").write_text(
        json.dumps(s, ensure_ascii=False, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    build()
