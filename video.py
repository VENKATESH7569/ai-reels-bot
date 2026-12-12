"""Editor: voice + AI images + camera moves + grade + captions + part badges + music/SFX => 1080x1920 mp4."""
import base64, glob, os, random, shutil, subprocess, time, urllib.parse
import requests
from config import *
import voice

W, H = 1080, 1920
WORK = "work"
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-maxrate", "6M", "-bufsize", "12M"]

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f"{cmd[0]} failed:\n{p.stderr[-1500:]}")

def duration(path):
    return voice.duration(path)

# ------------------------------------------------------------------ images
def build_prompt(script, scene):
    chars = script.get("characters") or {}
    names = scene.get("characters") or list(chars)[:1]
    cdesc = "; ".join(f"{n}: {chars[n]}" for n in names if n in chars)
    p = (f"{script.get('style', 'cinematic illustration, highly detailed')}. {scene['image_prompt']}. "
         f"Characters: {cdesc}. Masterpiece, sharp focus, rich detail, professional composition, "
         f"vertical 9:16, no text, no letters, no watermark, no logo")
    return p[:1500]

def _save(data, path):
    open(path, "wb").write(data)
    return True

def img_cloudflare(prompt, path):
    if not (CF_ACCOUNT_ID and CF_API_TOKEN):
        return False
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    hdr = {"Authorization": f"Bearer {CF_API_TOKEN}"}
    for body in ({"prompt": prompt, "steps": 6, "width": 768, "height": 1344}, {"prompt": prompt, "steps": 6}):
        try:
            r = requests.post(url, headers=hdr, json=body, timeout=120)
            if r.ok and r.json().get("result", {}).get("image"):
                return _save(base64.b64decode(r.json()["result"]["image"]), path)
        except Exception as e:
            print("[img] cloudflare error:", e)
    return False

def img_pollinations(prompt, path, seed):
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt)
    for attempt, model in enumerate(("flux", "flux", "turbo")):
        try:
            r = requests.get(url, params={"width": 864, "height": 1536, "nologo": "true", "seed": seed,
                                          "model": model, "enhance": "false"}, timeout=150)
            if r.ok and r.headers.get("content-type", "").startswith("image") and len(r.content) > 5000:
                return _save(r.content, path)
        except requests.RequestException as e:
            print("[img] pollinations error:", e)
        time.sleep(6 * (attempt + 1))
    return False

def img_pexels(scene, path):
    if not PEXELS_API_KEY:
        return False
    try:
        r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": PEXELS_API_KEY},
                         params={"query": scene.get("keywords", "temple" ), "orientation": "portrait", "per_page": 5}, timeout=30)
        photos = r.json().get("photos", [])
        if photos:
            return _save(requests.get(random.choice(photos)["src"]["portrait"], timeout=60).content, path)
    except Exception as e:
        print("[img] pexels error:", e)
    return False

def fetch_image(script, scene, path, seed):
    prompt = build_prompt(script, scene)
    return img_cloudflare(prompt, path) or img_pollinations(prompt, path, seed) or img_pexels(scene, path)

# ------------------------------------------------------------------ look
def camera(move, n, mood):
    pre = ("crop=iw:ih*0.92:0:0,"            # trims the free generator's corner watermark
           "scale=1620:2880:force_original_aspect_ratio=increase,crop=1620:2880,")
    sway = "+14*sin(on/9)" if mood == "horror" else ""
    cy = "'ih/2-(ih/zoom/2)'"
    if move == "zoom_out":
        z, x, y = f"'1.2-0.2*on/{n}'", f"'iw/2-(iw/zoom/2){sway}'", cy
    elif move == "pan_left":
        z, x, y = "'1.16'", f"'(iw-iw/zoom)*(1-on/{n}){sway}'", cy
    elif move == "pan_right":
        z, x, y = "'1.16'", f"'(iw-iw/zoom)*on/{n}{sway}'", cy
    else:
        z, x, y = f"'1+0.19*on/{n}'", f"'iw/2-(iw/zoom/2){sway}'", cy
    return pre + f"zoompan=z={z}:x={x}:y={y}:d={n}:s={W}x{H}:fps={FPS}"

def grade(mood):
    if mood == "horror":
        return "eq=contrast=1.16:saturation=0.8:brightness=-0.03:gamma=0.97,vignette=PI/3.4"
    if mood == "devotional":   # warm golden glow
        return ("eq=contrast=1.10:saturation=1.22:gamma=1.02,"
                "colorbalance=rs=.05:gs=.02:bs=-.05:rm=.05:gm=.02:bm=-.05,vignette=PI/5")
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

def caption_plan(i, text, dur, mood):
    words = text.split()
    chunks = [" ".join(words[j:j + 5]) for j in range(0, len(words), 5)] or [text]
    total, t, plan = sum(len(c) for c in chunks), 0.0, []
    fill = (255, 236, 170, 255) if mood == "devotional" else (245, 245, 245, 255)
    for k, c in enumerate(chunks):
        d = dur * len(c) / total
        p = f"{WORK}/cap_{i}_{k}.png"
        text_png(c, p, fill=fill)
        plan.append((p, t, t + d, "(W-w)/2", 1110))
        t += d
    return plan

END_TEXT = {"te": ("తరువాయి భాగం కోసం ఫాలో అవ్వండి", "ఇలాంటి కథల కోసం ఫాలో అవ్వండి"),
            "hi": ("अगले भाग के लिए फॉलो करें", "ऐसी कहानियों के लिए फॉलो करें"),
            "en": ("Follow for the next part", "Follow for more stories")}

def make_clip(i, n_scenes, script, scene, img, audio):
    mood = script.get("mood", "warm")
    dur = duration(audio) + 0.05
    frames = max(int(dur * FPS), 2)
    plan = caption_plan(i, scene["narration"], dur, mood)
    badge = script.get("badge")
    if badge and i == 0:                       # series title + part number at the start
        p = f"{WORK}/badge.png"
        text_png(f"{badge['title']} | {PART_WORD} {badge['part']}/{badge['total']}", p, size=56, maxw=900,
                 fill=(255, 255, 255, 255), bg=(150, 20, 20, 200) if mood == "horror" else (120, 70, 10, 200), stroke=3)
        plan.append((p, 0.0, min(dur, 3.6), "(W-w)/2", 150))
    if i == n_scenes - 1:                      # end card
        series_open = badge and badge["part"] < badge["total"]
        p = f"{WORK}/endcard.png"
        te = END_TEXT.get(LANGUAGE, END_TEXT["en"])
        text_png(te[0] if series_open else te[1], p, size=60, maxw=900, bg=(0, 0, 0, 170), stroke=4)
        plan.append((p, max(dur - 2.4, 0.0), dur, "(W-w)/2", 330))
    if img:
        inp, n_pic = ["-i", img], 2
        base = camera(scene.get("camera") or random.choice(["zoom_in", "zoom_out", "pan_left", "pan_right"]),
                      frames, mood) + "," + grade(mood)
    else:
        inp, n_pic = ["-f", "lavfi", "-i", f"color=c=0x0b1020:s={W}x{H}:r={FPS}"], 4
        base = grade(mood)
    for p, *_ in plan:
        inp += ["-i", p]
    chain = [f"[0:v]{base}[v0]"]
    for k, (_, t0, t1, xx, yy) in enumerate(plan):
        chain.append(f"[v{k}][{k + 2}:v]overlay=x={xx}:y={yy}:enable='between(t,{t0:.2f},{t1:.2f})'[v{k + 1}]")
    tail = []
    if i == 0:
        tail.append("fade=t=in:st=0:d=0.4")
    if i == n_scenes - 1:
        tail.append(f"fade=t=out:st={max(dur - 0.7, 0):.2f}:d=0.7")
    tail.append("format=yuv420p")
    chain.append(f"[v{len(plan)}]{','.join(tail)}[vout]")
    out = f"{WORK}/clip_{i}.mp4"
    run(["ffmpeg", "-y", *inp[:n_pic], "-i", audio, *inp[n_pic:], "-t", f"{dur:.2f}",
         "-filter_complex", ";".join(chain), "-map", "[vout]", "-map", "1:a", *ENC, "-r", str(FPS),
         "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-pix_fmt", "yuv420p", out])
    return out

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
    elif mood == "devotional":   # tanpura-like drone, soft and sacred
        ins = [f"sine=f=130.8:d={T}", f"sine=f=196:d={T}", f"sine=f=261.6:d={T}", f"sine=f=392:d={T}", f"sine=f=65.4:d={T}"]
        fc = ("[0]volume=0.40,tremolo=f=0.28:d=0.35[a];[1]volume=0.34,tremolo=f=0.2:d=0.4[b];[2]volume=0.22,tremolo=f=0.35:d=0.4[c];"
              "[3]volume=0.10,vibrato=f=4.5:d=0.15[d];[4]volume=0.30,tremolo=f=0.15:d=0.3[e];"
              "[a][b][c][d][e]amix=inputs=5:normalize=0,aecho=0.8:0.88:300|700:0.3|0.2,lowpass=f=2600,volume=1.3[m]")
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
    _gen(["-f", "lavfi", "-i", "aevalsrc='0.55*sin(2*PI*660*t)*exp(-1.6*t)+0.35*sin(2*PI*1820*t)*exp(-2.4*t)+"
          "0.2*sin(2*PI*3560*t)*exp(-3.5*t)':s=44100:d=4"], f"{d}/bell.wav")
    _gen(["-f", "lavfi", "-i", "aevalsrc='0.5*sin(2*PI*(180*t+90*t*t))*min(t/1.4\\,1)*exp(-0.8*max(t-1.4\\,0)*6)':s=44100:d=2.2",
          "-af", "lowpass=f=2500,aecho=0.8:0.7:120:0.3"], f"{d}/sting.wav")

def make_sfx_track(mood, starts, total, path):
    """Place hits at scene starts: horror = boom/whoosh/sting, devotional = temple bell, warm = very soft whoosh."""
    make_sfx_units()
    hits = []   # (file, time_s, volume)
    if mood == "horror":
        hits.append(("boom", 0.0, 0.85))
        hits += [("whoosh", t - 0.18, 0.22) for t in starts[1:-1]]
        if len(starts) > 2:
            hits.append(("sting", max(starts[-1] - 0.3, 0), 0.6))
    elif mood == "devotional":
        hits += [("bell", 0.0, 0.55), ("whoosh", starts[len(starts) // 2] - 0.2, 0.12)]
        hits.append(("bell", max(total - 3.5, 1.0), 0.45))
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

def pick_bed(mood, secs):
    folder = {"horror": "horror", "devotional": "devotional"}.get(mood, "warm")
    mine = glob.glob(f"assets/music/{folder}/*.mp3") or glob.glob("assets/music/*.mp3")
    if mine:                                     # your own royalty-free tracks win
        return random.choice(mine)
    p = f"{WORK}/bed.wav"
    make_bed(mood, secs, p)
    return p

# ------------------------------------------------------------------ build
def build_video(script, out_path="output/reel.mp4"):
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK); os.makedirs(os.path.dirname(out_path), exist_ok=True)
    mood = script.get("mood", "warm")
    seed = script.get("seed") or random.randint(1, 10**6)   # one seed per series keeps characters alike
    scenes = script["scenes"]
    n = len(scenes)
    print(f"[video] mood={mood} scenes={n} seed={seed}")
    audios = voice.make_voice(script, WORK)
    clips, starts, t = [], [], 0.0
    for i, sc in enumerate(scenes):
        p = f"{WORK}/i_{i}.jpg"
        ok = fetch_image(script, sc, p, seed)
        print(f"[video] scene {i + 1}/{n} image={'ok' if ok else 'FALLBACK'}")
        clips.append(make_clip(i, n, script, sc, p if ok else None, audios[i]))
        starts.append(t); t += duration(clips[-1])
    lst = f"{WORK}/list.txt"
    open(lst, "w").write("".join(f"file '{os.path.abspath(c)}'\n" for c in clips))
    joined = f"{WORK}/joined.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    total = duration(joined)
    bed = pick_bed(mood, total)
    sfx = f"{WORK}/sfx.wav"
    make_sfx_track(mood, starts, total, sfx)
    mv = {"horror": 0.5, "devotional": 0.42}.get(mood, 0.38)
    fc = (f"[1:a]volume={mv},afade=t=out:st={max(total - 2, 0):.2f}:d=2[m];"
          "[0:a]asplit=2[v][sc];[m][sc]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=600[duck];"
          "[v][duck][2:a]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=11[a]")
    run(["ffmpeg", "-y", "-i", joined, "-stream_loop", "-1", "-i", bed, "-i", sfx, "-filter_complex", fc,
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out_path])
    mb = os.path.getsize(out_path) / 1e6
    print(f"[video] done: {out_path} ({duration(out_path):.1f}s, {mb:.1f} MB)")
    return out_path
