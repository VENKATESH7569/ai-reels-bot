"""Keep a titled poster for previews and select a live frame for Instagram."""
import os
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

from config import LANGUAGE
from devotional import ART_DIRS, EPISODES

COVER_MS = 600
FEATURED_ART = {"govardhana": 8, "neelakantha": 11, "gajendra": 9, "hanuman": 4, "varaha": 1}


def cover_scene(script):
    deity = next((row[1] for row in EPISODES if row[0] == script.get("topic_title")), None)
    return next((i for i, scene in enumerate(script["scenes"]) if deity in scene.get("characters", [])), 0)


def thumbnail_ms(script):
    # Captions are on the finished timeline. Pick a frame inside the first
    # deity shot, without overwriting any narration or animation with a slate.
    if script.get("scenes"):
        cues = script["scenes"][cover_scene(script)].get("captions") or []
        if cues:
            start, end = cues[0]["startMs"], cues[0]["endMs"]
            if end > start >= 0:
                return start + min(COVER_MS, (end - start) // 2)
    return COVER_MS


def add_cover(video, script, artwork=None, ffmpeg="ffmpeg"):
    video = Path(video).resolve()
    cover = video.with_name("cover.jpg")
    if script.get("cover_frame_ms") is not None and cover.is_file():
        return
    art_dir = ART_DIRS.get(script.get("topic_title"))
    if artwork is None and art_dir in FEATURED_ART:
        artwork = Path(__file__).parent / "assets" / art_dir / f"{FEATURED_ART[art_dir]:02}.jpg"
    with tempfile.TemporaryDirectory(dir=video.parent) as temp:
        work = Path(temp)
        def run(*args):
            subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", *map(str, args)],
                           cwd=work, check=True)

        if artwork is None:
            artwork = work / "source.jpg"
            run("-i", video, "-frames:v", 1, artwork)
        with Image.open(artwork) as src:
            rgb = ImageOps.exif_transpose(src).convert("RGB")
            bg = ImageOps.fit(rgb, (270, 480)).filter(ImageFilter.GaussianBlur(15)).resize((1080, 1920))
            art = ImageOps.contain(rgb, (1080, 1300), method=Image.Resampling.LANCZOS)
            bg.paste(art, ((1080-art.width)//2, max(0, 690-art.height//2)))
            if abs(rgb.width / rgb.height - 9/16) < .04:
                bg = ImageOps.fit(rgb, (1080, 1920), method=Image.Resampling.LANCZOS)
            # Fade continuously into a dark title area while keeping the subject prominent.
            mask = Image.new("L", (1, 1920))
            mask.putdata([round(225 * min(1, max(0, (y-920)/480))) for y in range(1920)])
            bg.paste((23, 19, 30), (0, 0, 1080, 1920), mask.resize(bg.size))
            bg.save(work / "art.png")

        title = " ".join((script.get("cover_title") or script["title"]).split())
        title = title.replace("{", "").replace("}", "").replace(chr(92), "")
        font = ("Nirmala UI" if os.name == "nt" else
                {"te": "Noto Sans Telugu", "hi": "Noto Sans Devanagari"}.get(LANGUAGE, "DejaVu Sans"))
        size = 84 if len(title) <= 50 else 64 if len(title) <= 85 else 50
        header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Title,{font},{size},&H00EFF8FF,&H00FFFFFF,&H00302317,&H90000000,-1,0,0,0,100,100,0,0,1,2,1,2,80,80,575,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
        (work / "title.ass").write_text(header + "Dialogue: 0,0:00:00.00,0:00:03.00,Title,,0,0,0,," + title,
                                        encoding="utf-8-sig")
        run("-i", "art.png", "-vf", "ass=title.ass", "-frames:v", 1, "-q:v", 2, "cover.jpg")
        os.replace(work / "cover.jpg", cover)
    script["cover_frame_ms"] = thumbnail_ms(script)
