"""Editor: voice + AI images + camera moves + grade + captions + part badges + music/SFX => 1080x1920 mp4."""
import base64, os, random, shutil, subprocess, time, urllib.parse
import requests
from config import *
import voice, images, music, soundtrack, audio_mix, publication
from reel_cover import add_cover, cover_scene
from textutil import clean_text

W, H = 1080, 1920
WORK = "work"
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-maxrate", "8M", "-bufsize", "16M"]

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f"{cmd[0]} failed:\n{p.stderr[-1500:]}")

def duration(path):
    return voice.duration(path)

# ------------------------------------------------------------------ look
def camera(move, n, mood):
    pre = "scale=1440:2560,"
    sway = ""
    cy = "'ih/2-(ih/zoom/2)'"
    if move == "zoom_out":
        z, x, y = f"'1.06-0.06*on/{n}'", f"'iw/2-(iw/zoom/2){sway}'", cy
    elif move == "pan_left":
        z, x, y = "'1.06'", f"'(iw-iw/zoom)*(1-on/{n}){sway}'", cy
    elif move == "pan_right":
        z, x, y = "'1.06'", f"'(iw-iw/zoom)*on/{n}{sway}'", cy
    else:
        z, x, y = f"'1+0.06*on/{n}'", f"'iw/2-(iw/zoom/2){sway}'", cy
    return pre + f"zoompan=z={z}:x={x}:y={y}:d={n}:s={W}x{H}:fps={FPS}"

def grade(mood):
    if mood == "horror":
        return "eq=contrast=1.06:saturation=0.8:brightness=-0.01:gamma=1.02,vignette=PI/6"
    if mood == "devotional":   # warm golden glow
        return ("eq=contrast=1.035:saturation=1.07:gamma=1.025,"
                "colorbalance=rs=.015:gs=.008:bs=-.012:rm=.014:gm=.006:bm=-.012,unsharp=5:5:0.20:3:3:0,vignette=PI/6.5")
    return "eq=contrast=1.08:saturation=1.15,vignette=PI/5"

# ------------------------------------------------------------------ text overlays (shaped with Pillow/Raqm)
_font = {}
def _get_font(size):
    if size not in _font:
        from PIL import ImageFont, features
        eng = ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
        if eng == ImageFont.Layout.BASIC and LANGUAGE != "en":
            print("[warn] libraqm missing: Indian-script text may look wrong")
        _font[size] = ImageFont.truetype(FONT, size, layout_engine=eng)
    return _font[size]

def text_png(text, path, size=78, maxw=860, fill=(255, 255, 255, 255), bg=(0, 0, 0, 105), stroke=6):
    from PIL import Image, ImageDraw
    font = _get_font(size)
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    lines, cur = [], ""
    for wd in text.split():
        t = (cur + " " + wd).strip()
        if cur and d0.textlength(t, font=font) > maxw:
            lines.append(cur); cur = wd
        else:
            cur = t
    lines.append(cur)
    pad, lh = int(size * 0.28), int(size * 1.56)
    w = int(max(d0.textlength(l, font=font) for l in lines)) + 2 * pad + 16
    h = lh * len(lines) + 2 * pad - int(size * 0.12)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), int(size * 0.33), fill=bg)
    for i, l in enumerate(lines):
        d.text((w / 2, pad + i * lh), l, font=font, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0, 255), anchor="ma")
    img.save(path)

def caption_lines(words, font, width):
    text = " ".join(words)
    if font.getlength(text) <= width:
        return [text]
    best = None
    for split in range(1, len(words)):
        lines = [" ".join(words[:split]), " ".join(words[split:])]
        widths = [font.getlength(line) for line in lines]
        if max(widths) <= width:
            score = abs(widths[0] - widths[1])
            if best is None or score < best[0]:
                best = (score, lines)
    return best[1] if best else None


def caption_bottom(faces):
    # One stable band per shot. Leave space for camera motion and heads
    # close to the lower edge of a second character's body.
    for bottom in (1470, 1170, 900, 620):
        if all(y + h + 90 < bottom - 230 or y - 90 > bottom
               for _, y, _, h in faces):
            return bottom
    return 1470


def portrait_caption_bottom(path):
    import cv2
    detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    grey = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if grey is None or detector.empty():
        return 1470
    return caption_bottom(detector.detectMultiScale(grey, 1.1, 4, minSize=(60, 60)))


def caption_plan(i, text, dur, mood, timing=None, bottom=1470):
    from PIL import Image, ImageDraw
    words = clean_text(text).split()
    if not words:
        return []
    cues = []
    while words:
        size = 69 if i < 2 else 64
        font = _get_font(size)
        count = min(4 if i < 2 else 5, len(words))
        # Keep a short spoken clause together when punctuation gives a natural pause.
        for stop in range(2, count + 1):
            if words[stop - 1].endswith((",", ".", "?", "!", "।", "…")):
                count = stop
                break
        lines = caption_lines(words[:count], font, 768)
        while lines is None:
            if count > 1:
                count -= 1
            else:
                size -= 1
                font = _get_font(size)
            lines = caption_lines(words[:count], font, 768)
        if len(words)==count+1 and count>=3:
            count-=1
            lines=caption_lines(words[:count],font,768)
        cues.append((lines, font))
        words = words[count:]
    weights = [sum(map(len, lines)) for lines, _ in cues]
    total = sum(weights)
    # Speech and picture start together, including on the first shot.
    minimum = min(0.85,dur/len(cues))
    variable = max(0,dur-minimum*len(cues))
    elapsed = 0
    plan = []
    for k, (lines, font) in enumerate(cues):
        boxes = [font.getbbox(line, stroke_width=2) for line in lines]
        width = max(r-l for l, _, r, _ in boxes) + 44
        heights = [b-t for _, t, _, b in boxes]
        height = sum(heights) + 12 * (len(lines)-1) + 30
        img = Image.new("RGBA", (width, height))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle((0, 0, width-1, height-1), 18, fill=(12, 14, 19, 176))
        y = 15
        for line, (l, t, r, b) in zip(lines, boxes):
            draw.text(((width-r-l)/2, y-t), line, font=font, fill="#FFE49A" if i < 2 and line == lines[-1] else "white",
                      stroke_width=2, stroke_fill=(15, 17, 20))
            y += b-t+12
        path = f"{WORK}/cap_{i}_{k}.png"
        img.save(path)
        start = k*minimum + variable*elapsed/total
        elapsed += weights[k]
        end = (k+1)*minimum + variable*elapsed/total
        if timing is not None:
            timing.append(dict(text=" ".join(lines),startMs=round(start*1000),endMs=round(end*1000),
                               timestampMs=None,confidence=None))
        plan.append((path, start, end, "(W-w)/2", f"{bottom}-h"))
    return plan


def portrait_frame(source, target):
    from PIL import Image, ImageFilter, ImageOps, ImageEnhance
    with Image.open(source) as original:
        rgb = ImageOps.exif_transpose(original).convert("RGB")
        size = (W, H)
        if abs(rgb.width / rgb.height - W / H) < 0.04:
            frame = ImageOps.fit(rgb, size, method=Image.Resampling.LANCZOS)
        else:
            # Preserve the full illustration and extend its colours into the portrait margins.
            frame = ImageOps.fit(rgb, (270, 480)).filter(ImageFilter.GaussianBlur(22))
            frame = ImageEnhance.Brightness(frame).enhance(0.53).resize(size)
            art = ImageOps.contain(rgb, size, method=Image.Resampling.LANCZOS)
            frame.paste(art, ((W-art.width)//2, (H-art.height)//2))
        frame.save(target, quality=95)


END_TEXT = {"te": ("తరువాయి భాగం కోసం ఫాలో అవ్వండి", "ఇలాంటి కథల కోసం ఫాలో అవ్వండి"),
            "hi": ("अगले भाग के लिए फॉलो करें", "ऐसी कहानियों के लिए फॉलो करें"),
            "en": ("Follow for the next part", "Follow for more stories")}

def make_clip(i, n_scenes, script, scene, img, audio):
    mood = script.get("mood", "warm")
    dur = duration(audio) + 0.05
    frames = max(int(dur * FPS), 2)
    if not img:
        raise ValueError(f"Missing artwork in scene {i+1}")
    portrait = f"{WORK}/frame_{i}.jpg"
    portrait_frame(img, portrait)
    if os.getenv("EPIC_CUT") == "1" and script.get("animation_engine") == "project-painted":
        scene["caption_bottom"] = 1536
    else:
        scene["caption_bottom"] = 1634 if script.get("animation_engine")=="project-2d" else portrait_caption_bottom(portrait)
    scene["captions"]=[]
    plan = caption_plan(i, scene["narration"], dur, mood, scene["captions"], scene["caption_bottom"])
    if os.getenv("EPIC_CUT") == "1":
        from epic_edit import align_pages
        plan = align_pages(plan, scene["captions"], audio)
    badge = script.get("badge")
    if badge and i == 0:                       # series title + part number at the start
        p = f"{WORK}/badge.png"
        text_png(f"{badge['title']} | {PART_WORD} {badge['part']}/{badge['total']}", p, size=56, maxw=900,
                 fill=(255, 255, 255, 255), bg=(150, 20, 20, 200) if mood == "horror" else (120, 70, 10, 200), stroke=3)
        plan.append((p, 0.0, min(dur, 3.6), "(W-w)/2", 150))
    if i == n_scenes - 1 and badge and badge["part"] < badge["total"]:  # next-part cue
        series_open = badge and badge["part"] < badge["total"]
        p = f"{WORK}/endcard.png"
        te = END_TEXT.get(LANGUAGE, END_TEXT["en"])
        text_png(te[0] if series_open else te[1], p, size=60, maxw=900, bg=(0, 0, 0, 170), stroke=4)
        plan.append((p, max(dur - 2.4, 0.0), dur, "(W-w)/2", 330))
    import depth_camera
    move=scene.get("camera") or random.choice(["zoom_in","zoom_out","pan_left","pan_right"])
    moving=f"{WORK}/depth_{i}.mp4"
    if os.getenv("REQUIRE_MOTION_CLIPS")=="1":
        import hashlib
        from pathlib import Path
        src=Path(WORK)/f"source-{i}.mp4"
        receipt=scene["clip_source"]
        if hashlib.sha256(src.read_bytes()).hexdigest()!=receipt["sha256"]:
            raise RuntimeError("Clip checksum mismatch")
        scene["camera_renderer"]="verified-motion"
        inp,n_pic=["-i",str(src)],2
        base=(f"trim=duration={receipt['seconds']:.5f},setpts=(PTS-STARTPTS)*{dur/receipt['seconds']:.7f},"
              f"fps={FPS},tpad=stop_mode=clone:stop_duration=0.08,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1")
    elif os.path.normpath(img)==os.path.normpath(f"{WORK}/pose-{i}.png"):
        import kaliya_pipeline
        kaliya_pipeline.animate(script,i,moving,frames,FPS)
        scene["camera_renderer"]="articulated"
        inp, n_pic=["-i",moving],2
        base="scale=1080:1920:flags=lanczos,setsar=1"
    elif os.getenv("AUTO_CHARACTER_MOTION")=="1" and render_character(portrait,moving,scene,frames):
        scene["camera_renderer"]="auto-articulated"
        inp,n_pic=["-i",moving],2
        base="scale=1080:1920:flags=lanczos,setsar=1,"+grade(mood)
    else:
        depth=depth_camera.render(portrait,moving,move,frames,FPS)
        scene["camera_renderer"]="depth" if depth else "standard"
        inp, n_pic = ["-i", moving if depth else portrait], 2
        base = grade(mood) if depth else camera(move,frames,mood)+","+grade(mood)
    if script.get("treatment")=="cinema_light":
        base+=",format=yuv420p,noise=alls=2:allf=t+u"
    for p, *_ in plan:
        inp += ["-i", p]
    chain = [f"[0:v]{base}[v0]"]
    for k, (_, t0, t1, xx, yy) in enumerate(plan):
        chain.append(f"[v{k}][{k + 2}:v]overlay=x={xx}:y={yy}:enable='gte(t,{t0:.4f})*lt(t,{t1:.4f})'[v{k + 1}]")
    chain.append(f"[v{len(plan)}]format=yuv420p[vout]")
    out = f"{WORK}/clip_{i}.mp4"
    run(["ffmpeg", "-y", *inp[:n_pic], "-i", audio, *inp[n_pic:], "-t", f"{dur:.2f}",
         "-filter_complex", ";".join(chain), "-map", "[vout]", "-map", "1:a", *ENC, "-r", str(FPS),
         "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-pix_fmt", "yuv420p", out])
    return out

def render_character(portrait,moving,scene,frames):
    import story_motion
    return story_motion.render(portrait,moving,scene,frames,FPS)

# ------------------------------------------------------------------ music bed + sound effects (generated, no copyright)
def _gen(args, path):
    run(["ffmpeg", "-y", *args, "-ar", "44100", "-ac", "2", path])

def make_bed(mood, secs, path):
    T = f"{secs + 3:.1f}"
    if mood == "horror":
        ins = [f"sine=f=55:d={T}", f"sine=f=77.8:d={T}", f"sine=f=116.5:d={T}", f"sine=f=1480:d={T}",
               f"anoisesrc=c=pink:a=0.5:d={T}",
               f"aevalsrc='0.8*sin(2*PI*50*t)*exp(-14*mod(t,0.95))+0.5*sin(2*PI*46*t)*exp(-16*mod(t+0.7,0.95))':s=44100:d={T}"]
        fc = ("[0]volume=0.5,tremolo=f=0.13:d=0.7[a];[1]volume=0.34,tremolo=f=0.1:d=0.8[b];[2]volume=0.16,vibrato=f=5:d=0.35[c];"
              "[3]volume=0.014,tremolo=f=0.21:d=0.95,vibrato=f=6:d=0.5[d];[4]lowpass=f=420,highpass=f=70,volume=0.3,tremolo=f=0.1:d=0.9[n];"
              "[5]volume=0.55[hb];[a][b][c][d][n][hb]amix=inputs=6:normalize=0,aecho=0.8:0.9:600|1100:0.35|0.25,lowpass=f=1800,volume=1.5[m]")
    else:
        ins = [f"sine=f=130.8:d={T}", f"sine=f=164.8:d={T}", f"sine=f=196:d={T}", f"sine=f=261.6:d={T}"]
        fc = ("[0]volume=0.4,tremolo=f=0.2:d=0.4[a];[1]volume=0.3,tremolo=f=0.15:d=0.5[b];[2]volume=0.3,tremolo=f=0.25:d=0.4[c];"
              "[3]volume=0.12,vibrato=f=4:d=0.2[d];[a][b][c][d]amix=inputs=4:normalize=0,aecho=0.8:0.88:400|800:0.3|0.2,lowpass=f=2400,volume=1.3[m]")
    cmd = []
    for s in ins:
        cmd += ["-f", "lavfi", "-i", s]
    _gen([*cmd, "-filter_complex", fc, "-map", "[m]"], path)

def make_sfx_units():
    d = WORK
    _gen(["-f", "lavfi", "-i", "aevalsrc='0.9*sin(2*PI*45*t)*exp(-2.6*t)+0.4*sin(2*PI*90*t)*exp(-4*t)':s=44100:d=2.6"], f"{d}/boom.wav")
    _gen(["-f", "lavfi", "-i", "anoisesrc=d=0.9:c=pink:a=0.6", "-af",
          "highpass=f=250,lowpass=f=3500,afade=t=in:d=0.45,afade=t=out:st=0.45:d=0.45"], f"{d}/whoosh.wav")
    _gen(["-f", "lavfi", "-i", "aevalsrc='0.5*sin(2*PI*(180*t+90*t*t))*min(t/1.4\\,1)*exp(-0.8*max(t-1.4\\,0)*6)':s=44100:d=2.2",
          "-af", "lowpass=f=2500,aecho=0.8:0.7:120:0.3"], f"{d}/sting.wav")

def make_sfx_track(mood, starts, total, path):
    """Place hits at scene starts: horror = boom/whoosh/sting, devotional = soft midpoint transition, warm = very soft whoosh."""
    make_sfx_units()
    hits = []   # (file, time_s, volume)
    if mood == "horror":
        hits.append(("boom", 0.0, 0.85))
        hits += [("whoosh", t - 0.18, 0.22) for t in starts[1:-1]]
        if len(starts) > 2:
            hits.append(("sting", max(starts[-1] - 0.3, 0), 0.6))
    elif mood == "devotional":
        hits.append(("whoosh", starts[len(starts) // 2] - 0.2, 0.12))
    else:
        hits += [("whoosh", t - 0.18, 0.10) for t in starts[1:-1:2]]
    if not hits:
        hits = [("whoosh", 0.0, 0.0)]
    cmd, fc, labels = [], [], []
    for k, (name, t, vol) in enumerate(hits):
        cmd += ["-i", f"{WORK}/{name}.wav"]
        fc.append(f"[{k}:a]volume={vol},adelay={int(max(t, 0) * 1000)}|{int(max(t, 0) * 1000)}[h{k}]")
        labels.append(f"[h{k}]")
    fc.append("".join(labels) + f"amix=inputs={len(hits)}:normalize=0:duration=longest,apad=whole_dur={total + 1:.2f}[sfx]")
    _gen([*cmd, "-filter_complex", ";".join(fc), "-map", "[sfx]", "-t", f"{total + 1:.2f}"], path)

def pick_bed(script, starts, secs):
    mood = script.get("mood", "warm")
    if mood == "devotional":
        licensed = soundtrack.prepare(script, starts, secs, WORK, GEMINI_API_KEY)
        if licensed:
            return licensed
    p = f"{WORK}/bed.wav"
    if mood == "devotional":
        dramatic = script.get("topic_title") in music.REVEALS
        script["music_selection"] = {"track":"original", "mode":"cinematic" if dramatic else "soft instrumental"}
        script.pop("music_credit", None)
        music.compose(script, starts, secs, p, gentle=not dramatic)
    else:
        make_bed(mood, secs, p)
    return p

# ------------------------------------------------------------------ build
def check_picture(path, ffmpeg="ffmpeg"):
    loudness, peak = audio_mix.measure(path, ffmpeg)
    print(f"[master] {loudness} LUFS, {peak} dBTP")
    if not -21 <= loudness <= -12 or peak >= 0:
        raise RuntimeError("Finished audio outside narration or peak limits")
    # Measure the illustration above the captions, which can hide a blank frame.
    proc = subprocess.run([ffmpeg, "-hide_banner", "-nostats", "-i", str(path), "-an", "-vf",
                           "crop=iw:ih/2:0:ih/8,scale=120:120,blackdetect=d=0.35:pix_th=0.13:pic_th=0.96",
                           "-f", "null", "-"], capture_output=True, text=True, check=True)
    if "black_start:" in proc.stderr:
        raise RuntimeError("Rendered reel contains a dark interval: " + proc.stderr.split("black_start:")[1].splitlines()[0])


def narration_tempo(seconds, count):
    # Allow for clip tails, frame quantization and AAC packet boundaries.
    if 76 <= seconds <= 83:
        return 1.0
    target = 76 if seconds < 76 else 83
    factor = seconds / (target - count * 0.05)
    if not 0.89 <= factor <= 1.12:
        raise ValueError(f"Narration is {seconds:.1f}s, outside natural tempo adjustment")
    return factor


def paced_voice(script):
    for attempt in range(2):
        audios = voice.make_voice(script, WORK)
        seconds = sum(duration(path) for path in audios)
        try:
            tempo = narration_tempo(seconds, len(audios))
        except ValueError:
            if attempt:
                raise
            print(f"[voice] Recording a fresh take after {seconds:.1f}s narration")
            continue
        script["narration_tempo"] = tempo
        if tempo == 1:
            return audios
        # Adjust pitch-preserving tempo before captions, motion and music are timed.
        adjusted = []
        for i, src in enumerate(audios):
            dst = f"{WORK}/paced_{i}.wav"
            run(["ffmpeg", "-y", "-i", src, "-af", f"atempo={tempo:.7f}", dst])
            adjusted.append(dst)
        return adjusted


def check_runtime(seconds):
    if not 75 <= seconds <= 85:
        raise RuntimeError(f"Finished video is {seconds:.2f}s, expected 75 to 85 seconds")
    return seconds


def build_video(script, out_path="output/reel.mp4", reviewed_frames=None):
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK); os.makedirs(os.path.dirname(out_path), exist_ok=True)
    mood = script.get("mood", "warm")
    seed = script.get("seed") or random.randint(1, 10**6)   # one seed per series keeps characters alike
    scenes = script["scenes"]
    n = len(scenes)
    print(f"[video] mood={mood} scenes={n} seed={seed}")
    audios = paced_voice(script)
    if (os.getenv("EPIC_CUT") == "1" or os.getenv("SHADOW_THEATRE") == "1") and LANGUAGE == "te" and script.get("narrator") != "Achird":
        raise RuntimeError("Achird narration required for scheduled Telugu stories")
    import kaliya_pipeline
    import checkpoint
    import art_reference
    script["visual_references"]=sorted({art_reference.sources(ref[1])[0] for sc in scenes
                                      if (ref:=art_reference.match(script,sc))})
    cache=checkpoint.art(script) if reviewed_frames is None else None
    imgs = reviewed_frames
    if os.getenv("REQUIRE_MOTION_CLIPS")=="1":
        import motion_clips
        script["visual_references"]=[]
        timings=[duration(a)+.05 for a in audios]
        if reviewed_frames is not None and os.getenv("EPIC_CUT")=="1":
            import painted
            imgs=painted.render(script,timings,WORK,reviewed_frames=reviewed_frames)
        else:
            imgs=motion_clips.prepare(script,timings,WORK)
    elif imgs is None:
        imgs = kaliya_pipeline.artwork(script,WORK) or images.generate_all(script,seed,WORK)
    if os.getenv("EPIC_CUT") == "1":
        if script.get("treatment")!="cinema_light":
            raise RuntimeError("Missing cinematic lighting")
        if script.get("animation_style") != "painted-epic" or any(
                sc.get("edit") not in ("painted-wan","painted-rig","painted-depth") for sc in scenes):
            raise RuntimeError("Mixed render styles blocked")
    elif os.getenv("SHADOW_THEATRE") == "1" and script.get("animation_style") != "shadow-theatre":
        raise RuntimeError("Missing shadow theatre animation")
    if len(imgs)!=n or not all(images.usable(path) for path in imgs):
        raise ValueError("Expected a usable illustration for each narration line")
    script["frame_hashes"] = publication.frames(imgs)
    clips, starts, t = [], [], 0.0
    moves = ["zoom_in", "zoom_out", "pan_left", "pan_right"]
    for i, sc in enumerate(scenes):
        if i and imgs[i] and imgs[i] == imgs[i - 1]:       # same picture twice in a row: change the camera move
            sc["camera"]=random.choice([m for m in moves if m != scenes[i - 1].get("camera")])
        print(f"[video] scene {i + 1}/{n} image={'ok' if imgs[i] else 'NONE'}")
        if audio_mix.measure(audios[i], "ffmpeg")[0] < -50:
            raise RuntimeError(f"Missing speech in scene {i+1}")
        clips.append(make_clip(i, n, script, sc, imgs[i], audios[i]))
        starts.append(t)
        end = t+duration(clips[-1])
        for cue in sc["captions"]:
            cue["startMs"] += round(t*1000)
            cue["endMs"] = min(round(end*1000),cue["endMs"]+round(t*1000))
        t=end
    if os.getenv("REQUIRE_MOTION_CLIPS")=="1":
        if any(sc.get("camera_renderer")!="verified-motion" for sc in scenes):
            raise RuntimeError("Unverified motion scene")
        script["animated_scene_count"]=len(scenes)
    elif os.getenv("AUTO_CHARACTER_MOTION")=="1":
        import story_motion
        script["animated_scene_count"]=story_motion.require_motion(scenes,cache)
    lst = f"{WORK}/list.txt"
    open(lst, "w").write("".join(f"file '{os.path.abspath(c)}'\n" for c in clips))
    joined = f"{WORK}/joined.mp4"
    if os.getenv("REQUIRE_MOTION_CLIPS")=="1":
        # Rebase decoded video and audio on one clock to remove per-file AAC
        # priming and timestamp gaps. Preserve the short breathing pauses.
        inputs = [v for clip in clips for v in ("-i",clip)]
        graph = []
        for j,clip in enumerate(clips):
            graph.extend([f"[{j}:v]setpts=PTS-STARTPTS[v{j}]",
                          f"[{j}:a]asetpts=PTS-STARTPTS[a{j}]"])
        graph.append("".join(f"[v{j}][a{j}]" for j in range(n))+f"concat=n={n}:v=1:a=1[v][a]")
        run(["ffmpeg","-y",*inputs,"-filter_complex",";".join(graph),
             "-map","[v]","-map","[a]",*ENC,"-r",str(FPS),"-c:a","aac","-b:a","192k",joined])
    else:
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    total = duration(joined)
    bed = pick_bed(script, starts, total)
    script["audio_mix"] = audio_mix.mix(joined, bed, out_path)
    add_cover(out_path, script, artwork=None if all("art_id" in sc for sc in scenes) else imgs[cover_scene(script)])
    check_picture(out_path)
    script["duration_seconds"] = check_runtime(duration(out_path))
    mb = os.path.getsize(out_path) / 1e6
    print(f"[video] done: {out_path} ({duration(out_path):.1f}s, {mb:.1f} MB)")
    return out_path
