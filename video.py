"""Voice (edge-tts + FX) + AI images + camera moves + colour grade + generated music => 1080x1920 mp4."""
import asyncio, base64, glob, os, random, shutil, subprocess, textwrap, time, urllib.parse
import requests, edge_tts
from config import *

W, H = 1080, 1920
WORK = "work"

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f"{cmd[0]} failed:\n{p.stderr[-1500:]}")

def duration(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).strip())

# ------------------------------------------------------------------ voice
def pick_voice(script):
    """Horror = deep, slow, male. Other moods = warm voice."""
    v = L["voices"]
    if script.get("mood") == "horror":
        return VOICE_OVERRIDE or v["male"], "-14%", "-24Hz"
    g = script.get("voice_gender") if script.get("voice_gender") in v else random.choice(list(v))
    return VOICE_OVERRIDE or v[g], VOICE_RATE, "+0Hz"

def tts(text, path, voice, rate, pitch):
    async def go(p):
        await edge_tts.Communicate(text, voice, rate=rate, pitch=p).save(path)
    try:
        asyncio.run(go(pitch))
    except Exception as e:
        print("[tts] retry without pitch:", e)
        asyncio.run(go("+0Hz"))

def voice_fx(src, dst, mood):
    if mood == "horror":   # padding first so the echo tail is not cut off
        af = "apad=pad_dur=0.9,aecho=0.8:0.8:90|180:0.30|0.18,bass=g=6,treble=g=-3"
    else:
        af = "apad=pad_dur=0.3"
    run(["ffmpeg", "-y", "-i", src, "-af", af, "-ar", "44100", "-ac", "2", dst])

# ------------------------------------------------------------------ images
def build_prompt(script, scene):
    chars = script.get("characters", {})
    names = scene.get("characters") or list(chars)[:1]
    cdesc = "; ".join(f"{n}: {chars[n]}" for n in names if n in chars)
    p = (f"{script.get('style', 'cinematic illustration, highly detailed')}. {scene['image_prompt']}. "
         f"{cdesc}. vertical 9:16 composition, no text, no watermark, no logo")
    return p[:1400]

def _save_bytes(data, path):
    open(path, "wb").write(data)
    return True

def img_cloudflare(prompt, path):
    if not (CF_ACCOUNT_ID and CF_API_TOKEN):
        return False
    url = (f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/"
           "@cf/black-forest-labs/flux-1-schnell")
    hdr = {"Authorization": f"Bearer {CF_API_TOKEN}"}
    for body in ({"prompt": prompt, "steps": 6, "width": 768, "height": 1344}, {"prompt": prompt, "steps": 6}):
        try:
            r = requests.post(url, headers=hdr, json=body, timeout=120)
            if r.ok and r.json().get("result", {}).get("image"):
                return _save_bytes(base64.b64decode(r.json()["result"]["image"]), path)
        except Exception as e:
            print("[img] cloudflare error:", e)
    return False

def img_pollinations(prompt, path, seed):
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt)
    for attempt, model in enumerate(("flux", "flux", "turbo")):
        try:
            r = requests.get(url, params={"width": W, "height": H, "nologo": "true", "seed": seed,
                                          "model": model, "enhance": "false"}, timeout=150)
            if r.ok and r.headers.get("content-type", "").startswith("image") and len(r.content) > 5000:
                return _save_bytes(r.content, path)
        except requests.RequestException as e:
            print("[img] pollinations error:", e)
        time.sleep(6 * (attempt + 1))
    return False

def img_pexels(scene, path):
    if not PEXELS_API_KEY:
        return False
    try:
        r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": PEXELS_API_KEY},
                         params={"query": scene.get("keywords", "dark night"), "orientation": "portrait",
                                 "per_page": 5}, timeout=30)
        photos = r.json().get("photos", [])
        if photos:
            return _save_bytes(requests.get(random.choice(photos)["src"]["portrait"], timeout=60).content, path)
    except Exception as e:
        print("[img] pexels error:", e)
    return False

def fetch_image(script, scene, path, seed):
    prompt = build_prompt(script, scene)
    return img_cloudflare(prompt, path) or img_pollinations(prompt, path, seed) or img_pexels(scene, path)

# ------------------------------------------------------------------ clip
def camera(move, n):
    pre = ("crop=iw:ih*0.90:0:0,"   # trims the free generator's corner watermark
           "scale=1620:2880:force_original_aspect_ratio=increase,crop=1620:2880,")
    cy = "'ih/2-(ih/zoom/2)'"
    if move == "zoom_out":
        z, x, y = f"'1.18-0.18*on/{n}'", "'iw/2-(iw/zoom/2)'", cy
    elif move == "pan_left":
        z, x, y = "'1.15'", f"'(iw-iw/zoom)*(1-on/{n})'", cy
    elif move == "pan_right":
        z, x, y = "'1.15'", f"'(iw-iw/zoom)*on/{n}'", cy
    else:
        z, x, y = f"'1+0.17*on/{n}'", "'iw/2-(iw/zoom/2)'", cy
    return pre + f"zoompan=z={z}:x={x}:y={y}:d={n}:s={W}x{H}:fps={FPS}"

def grade(mood):
    if mood == "horror":
        return "eq=contrast=1.18:saturation=0.78:brightness=-0.05:gamma=0.95,vignette=PI/3.2,noise=alls=10:allf=t"
    return "eq=contrast=1.08:saturation=1.18,vignette=PI/5"

_font = None
def _get_font():
    global _font
    if _font is None:
        from PIL import ImageFont, features
        eng = ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
        if eng == ImageFont.Layout.BASIC and LANGUAGE != "en":
            print("[warn] libraqm missing: Indian-script captions may look wrong")
        _font = ImageFont.truetype(FONT, 78, layout_engine=eng)
    return _font

def caption_png(text, path, mood):
    """Render a caption with proper complex-script shaping (Telugu/Hindi) as a transparent PNG."""
    from PIL import Image, ImageDraw
    font = _get_font()
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    lines, cur = [], ""
    for wd in text.split():
        t = (cur + " " + wd).strip()
        if cur and d0.textlength(t, font=font) > 860:
            lines.append(cur); cur = wd
        else:
            cur = t
    lines.append(cur)
    pad, lh = 22, 122
    w = int(max(d0.textlength(l, font=font) for l in lines)) + 2 * pad + 16
    h = lh * len(lines) + 2 * pad - 10
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 26, fill=(0, 0, 0, 105))
    fill = (240, 240, 240, 255) if mood == "horror" else (255, 255, 255, 255)
    for i, l in enumerate(lines):
        d.text((w / 2, pad + i * lh), l, font=font, fill=fill, stroke_width=6, stroke_fill=(0, 0, 0, 255), anchor="ma")
    img.save(path)

def caption_plan(i, text, dur, mood):
    words = text.split()
    chunks = [" ".join(words[j:j + 5]) for j in range(0, len(words), 5)] or [text]
    total, t, plan = sum(len(c) for c in chunks), 0.0, []
    for k, c in enumerate(chunks):
        d = dur * len(c) / total
        p = f"{WORK}/cap_{i}_{k}.png"
        caption_png(c, p, mood)
        plan.append((p, t, t + d))
        t += d
    return plan

def make_clip(i, n_scenes, script, scene, img, audio):
    mood = script.get("mood", "warm")
    dur = duration(audio) + 0.15
    frames = int(dur * FPS)
    plan = caption_plan(i, scene["narration"], dur, mood)
    if img:
        inp = ["-i", img]
        n_pic = 2
        base = camera(scene.get("camera") or random.choice(["zoom_in", "zoom_out", "pan_left", "pan_right"]),
                      frames) + "," + grade(mood)
    else:
        inp = ["-f", "lavfi", "-i", f"color=c=0x0b1020:s={W}x{H}:r={FPS}"]
        n_pic = 4
        base = grade(mood)
    for p, _, _ in plan:
        inp += ["-i", p]
    chain = [f"[0:v]{base}[v0]"]
    for k, (_, t0, t1) in enumerate(plan):
        chain.append(f"[v{k}][{k + 2}:v]overlay=x=(W-w)/2:y=1110:enable='between(t,{t0:.2f},{t1:.2f})'[v{k + 1}]")
    last = f"v{len(plan)}"
    tail = []
    if i == 0:
        tail.append("fade=t=in:st=0:d=0.5")
    if i == n_scenes - 1:
        tail.append(f"fade=t=out:st={max(dur - 0.8, 0):.2f}:d=0.8")
    tail.append("format=yuv420p")
    chain.append(f"[{last}]{','.join(tail)}[vout]")
    out = f"{WORK}/clip_{i}.mp4"
    # audio input is index 1, so it is given after the picture input; reorder the inputs for that
    cmd = ["ffmpeg", "-y", *inp[:n_pic], "-i", audio, *inp[n_pic:], "-t", f"{dur:.2f}",
           "-filter_complex", ";".join(chain), "-map", "[vout]", "-map", "1:a",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-r", str(FPS),
           "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-pix_fmt", "yuv420p", out]
    run(cmd)
    return out

# ------------------------------------------------------------------ music (generated = no copyright)
def make_music(mood, secs, path):
    T = f"{secs + 3:.1f}"
    if mood == "horror":
        ins = ["sine=f=55", "sine=f=77.8", "sine=f=116.5", "sine=f=1480", "anoisesrc=c=pink:a=0.5"]
        fc = ("[0]volume=0.55,tremolo=f=0.13:d=0.7[a];[1]volume=0.38,tremolo=f=0.1:d=0.8[b];"
              "[2]volume=0.18,vibrato=f=5:d=0.35[c];[3]volume=0.015,tremolo=f=0.21:d=0.95,vibrato=f=6:d=0.5[d];"
              "[4]lowpass=f=420,highpass=f=70,volume=0.35,tremolo=f=0.1:d=0.9[n];"
              "[a][b][c][d][n]amix=inputs=5:normalize=0,aecho=0.8:0.9:600|1100:0.35|0.25,lowpass=f=1800,volume=1.6[m]")
    else:
        ins = ["sine=f=130.8", "sine=f=164.8", "sine=f=196", "sine=f=261.6"]
        fc = ("[0]volume=0.4,tremolo=f=0.2:d=0.4[a];[1]volume=0.3,tremolo=f=0.15:d=0.5[b];"
              "[2]volume=0.3,tremolo=f=0.25:d=0.4[c];[3]volume=0.12,vibrato=f=4:d=0.2[d];"
              "[a][b][c][d]amix=inputs=4:normalize=0,aecho=0.8:0.88:400|800:0.3|0.2,lowpass=f=2400,volume=1.3[m]")
    cmd = ["ffmpeg", "-y"]
    for s in ins:
        cmd += ["-f", "lavfi", "-i", f"{s}:d={T}"]
    run(cmd + ["-filter_complex", fc, "-map", "[m]", "-ar", "44100", "-ac", "2", path])

def pick_music(mood, secs):
    mine = glob.glob(f"assets/music/{'horror' if mood == 'horror' else 'warm'}/*.mp3") or glob.glob("assets/music/*.mp3")
    if mine:                                  # your own royalty-free tracks win
        return random.choice(mine)
    p = f"{WORK}/music.wav"
    make_music(mood, secs, p)
    return p

# ------------------------------------------------------------------ build
def build_video(script, out_path="output/reel.mp4"):
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK); os.makedirs(os.path.dirname(out_path), exist_ok=True)
    mood = script.get("mood", "warm")
    voice, rate, pitch = pick_voice(script)
    seed = random.randint(1, 10**6)           # same seed for all scenes keeps characters looking alike
    print(f"[video] mood={mood} voice={voice} rate={rate} pitch={pitch}")
    clips, n = [], len(script["scenes"])
    for i, sc in enumerate(script["scenes"]):
        raw, a = f"{WORK}/raw_{i}.mp3", f"{WORK}/a_{i}.wav"
        tts(sc["narration"], raw, voice, rate, pitch)
        voice_fx(raw, a, mood)
        p = f"{WORK}/i_{i}.jpg"
        ok = fetch_image(script, sc, p, seed)
        print(f"[video] scene {i + 1}/{n} image={'ok' if ok else 'FALLBACK'}")
        clips.append(make_clip(i, n, script, sc, p if ok else None, a))
    lst = f"{WORK}/list.txt"
    open(lst, "w").write("".join(f"file '{os.path.abspath(c)}'\n" for c in clips))
    joined = f"{WORK}/joined.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    total = duration(joined)
    music = pick_music(mood, total)
    mv = 0.55 if mood == "horror" else 0.40
    fc = (f"[1:a]volume={mv},afade=t=out:st={max(total - 2, 0):.2f}:d=2[m];"
          "[0:a]asplit=2[v][sc];[m][sc]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=600[duck];"
          "[v][duck]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=11[a]")
    run(["ffmpeg", "-y", "-i", joined, "-stream_loop", "-1", "-i", music, "-filter_complex", fc,
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out_path])
    print(f"[video] done: {out_path} ({duration(out_path):.1f}s)")
    return out_path
