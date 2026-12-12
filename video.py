"""TTS (edge-tts) + AI images (Pollinations, Pexels fallback) + ffmpeg => 1080x1920 mp4."""
import asyncio, glob, os, random, shutil, subprocess, textwrap, time, urllib.parse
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

def tts(text, path):
    asyncio.run(edge_tts.Communicate(text, VOICE, rate=VOICE_RATE).save(path))

def fetch_image(scene, path):
    prompt = scene["image_prompt"] + ", vertical 9:16, cinematic lighting, highly detailed, no text, no watermark"
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt)
    for attempt in range(3):
        try:
            r = requests.get(url, params={"width": W, "height": H, "nologo": "true",
                                          "seed": random.randint(1, 10**6), "model": "flux"}, timeout=120)
            if r.ok and r.headers.get("content-type", "").startswith("image") and len(r.content) > 5000:
                open(path, "wb").write(r.content); return True
        except requests.RequestException as e:
            print("[img] pollinations error:", e)
        time.sleep(5 * (attempt + 1))
    if PEXELS_API_KEY:  # royalty-free stock photo fallback
        try:
            r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": PEXELS_API_KEY},
                             params={"query": scene.get("keywords", "technology"), "orientation": "portrait",
                                     "per_page": 5}, timeout=30)
            photos = r.json().get("photos", [])
            if photos:
                img = requests.get(random.choice(photos)["src"]["portrait"], timeout=60).content
                open(path, "wb").write(img); return True
        except Exception as e:
            print("[img] pexels error:", e)
    return False

def make_clip(i, scene, img, audio):
    dur = duration(audio) + 0.3
    frames = int(dur * FPS)
    words = scene["narration"].split()
    chunks = [" ".join(words[j:j + 6]) for j in range(0, len(words), 6)]
    total, t, draws = sum(len(c) for c in chunks), 0.0, []
    for k, c in enumerate(chunks):
        d = dur * len(c) / total
        tf = f"{WORK}/cap_{i}_{k}.txt"
        open(tf, "w", encoding="utf-8").write(textwrap.fill(c, 20))
        draws.append(f"drawtext=fontfile={FONT}:textfile={tf}:fontsize=72:fontcolor=white:borderw=6:"
                     f"bordercolor=black:line_spacing=12:x=(w-text_w)/2:y=h*0.62:"
                     f"enable='between(t,{t:.2f},{t + d:.2f})'")
        t += d
    if img:
        inp = ["-i", img]
        vf = (f"scale=1620:2880:force_original_aspect_ratio=increase,crop=1620:2880,"
              f"zoompan=z='1+0.12*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
              f"d={frames}:s={W}x{H}:fps={FPS}," + ",".join(draws) + ",format=yuv420p")
    else:  # fallback background
        inp = ["-f", "lavfi", "-i", f"color=c=0x0b1530:s={W}x{H}:r={FPS}"]
        vf = ",".join(draws) + ",format=yuv420p"
    out = f"{WORK}/clip_{i}.mp4"
    run(["ffmpeg", "-y", *inp, "-i", audio, "-t", f"{dur:.2f}", "-vf", vf, "-af", "apad",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2", "-pix_fmt", "yuv420p", out])
    return out

def build_video(script, out_path="output/reel.mp4"):
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK); os.makedirs(os.path.dirname(out_path), exist_ok=True)
    clips = []
    for i, sc in enumerate(script["scenes"]):
        a = f"{WORK}/a_{i}.mp3"; tts(sc["narration"], a)
        p = f"{WORK}/i_{i}.jpg"; ok = fetch_image(sc, p)
        print(f"[video] scene {i + 1}/{len(script['scenes'])} image={'ok' if ok else 'fallback'}")
        clips.append(make_clip(i, sc, p if ok else None, a))
    lst = f"{WORK}/list.txt"
    open(lst, "w").write("".join(f"file '{os.path.abspath(c)}'\n" for c in clips))
    joined = f"{WORK}/joined.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    music = glob.glob("assets/music/*.mp3")   # optional: ONLY royalty-free / CC0 tracks you added
    if music:
        run(["ffmpeg", "-y", "-i", joined, "-stream_loop", "-1", "-i", random.choice(music),
             "-filter_complex", "[1:a]volume=0.07[m];[0:a][m]amix=inputs=2:duration=first[a]",
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-shortest", out_path])
    else:
        shutil.copy(joined, out_path)
    print(f"[video] done: {out_path} ({duration(out_path):.1f}s)")
    return out_path
