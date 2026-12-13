"""Image generation with several FREE sources and a guarantee of no blank screens.
Tiers (a tier that finishes every scene wins immediately, otherwise the tier with the most images is used):
  1. Cloudflare Workers AI FLUX-1-schnell (best quality, free daily allowance, needs a free account)
  2. Pollinations FLUX (free, no account, but often busy)
  3. LOCAL latent consistency model (DreamShaper) running on the GitHub runner itself (no account, always available)
Any scene still missing reuses a neighbouring scene's picture (never a blank screen)."""
import base64, os, random, time, urllib.parse
import requests
from config import *

W, H = 864, 1536

def full_prompt(script, scene):
    chars = script.get("characters") or {}
    names = scene.get("characters") or list(chars)[:1]
    cdesc = "; ".join(f"{n}: {chars[n]}" for n in names if n in chars)
    return (f"{script.get('style', 'cinematic illustration')}. {scene['image_prompt']}. Characters: {cdesc}. "
            "Masterpiece, sharp focus, rich detail, professional composition, vertical 9:16, no text, no letters, no watermark")[:1500]

def short_prompt(script, scene):
    """Place cast, action and art direction inside the model's short prompt budget."""
    chars = script.get("characters") or {}
    shot = scene["image_prompt"]
    for name in scene.get("characters") or []:
        if name in chars and name in shot:
            shot = shot.replace(name, chars[name].split(",")[0], 1)
    style = script.get("style", "cinematic illustration").split(",")[0]
    return f"{style}. Single scene, one viewpoint. {shot}"


def _save(data, path):
    open(path, "wb").write(data)
    return True

# ---------------------------------------------------------------- tier 1: Cloudflare
def cloudflare(script, paths, seed):
    if not (CF_ACCOUNT_ID and CF_API_TOKEN):
        return
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    hdr = {"Authorization": f"Bearer {CF_API_TOKEN}"}
    fails = 0
    for i, sc in enumerate(script["scenes"]):
        got = False
        try:
            body = {"prompt": full_prompt(script, sc), "steps": 6}
            r = requests.post(url, headers=hdr, json=body, timeout=(15, 90))
            if r.ok and r.json().get("result", {}).get("image"):
                got = _save(base64.b64decode(r.json()["result"]["image"]), paths[i])
            elif r.status_code == 429:
                print("[img] Cloudflare rate or quota limit; trying fallback")
                return
            else:
                print(f"[img] cloudflare scene {i + 1}: HTTP {r.status_code}")
        except (requests.RequestException, ValueError, OSError) as e:
            print(f"[img] cloudflare scene {i + 1}: {type(e).__name__}")
        fails = 0 if got else fails + 1
        if not got and fails >= 2:
            print("[img] cloudflare giving up"); return

# ---------------------------------------------------------------- tier 2: Pollinations (paced, with circuit breaker)
def pollinations(script, paths, seed):
    fails = 0
    for i, sc in enumerate(script["scenes"]):
        url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(full_prompt(script, sc))
        got = False
        for attempt in range(2):
            try:
                r = requests.get(url, params={"width": W, "height": H, "nologo": "true", "seed": seed, "model": "flux",
                                              "enhance": "false"}, timeout=(10, 75))
                if r.ok and r.headers.get("content-type", "").startswith("image") and len(r.content) > 5000:
                    got = _save(r.content, paths[i]); break
                print(f"[img] pollinations scene {i + 1}: HTTP {r.status_code}")
            except requests.RequestException as e:
                print(f"[img] pollinations scene {i + 1}: {type(e).__name__}")
            time.sleep(8)
        fails = 0 if got else fails + 1
        if fails >= 2:
            print("[img] pollinations giving up"); return
        time.sleep(3)

# ---------------------------------------------------------------- tier 3: local Stable Diffusion on the runner
_pipe = None
def _local_pipe():
    global _pipe
    if _pipe is None:
        import torch
        from diffusers import DiffusionPipeline
        torch.set_num_threads(os.cpu_count() or 4)
        p = DiffusionPipeline.from_pretrained("SimianLuo/LCM_Dreamshaper_v7", torch_dtype=torch.float32)
        p.set_progress_bar_config(disable=True)
        _pipe = p
    return _pipe

def local_sd(script, paths, seed):
    if env("LOCAL_IMAGES", "1") == "0":
        return
    try:
        import torch
        import cv2
        import numpy as np
        pipe = _local_pipe()
        faces = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    except Exception as e:
        print("[img] local model unavailable:", type(e).__name__, str(e)[:160]); return
    for i, sc in enumerate(script["scenes"]):
        try:
            cast = sc.get("characters", [])
            for attempt in range(3):
                g = torch.Generator("cpu").manual_seed(seed + i + attempt * len(paths))
                img = pipe(prompt=short_prompt(script, sc), num_inference_steps=5, guidance_scale=8.0,
                           width=512, height=640, generator=g).images[0]
                grey = np.asarray(img.convert("L"))
                if cast and len(faces.detectMultiScale(grey, 1.12, 6, minSize=(50, 50))) > len(cast):
                    print(f"[img] scene {i + 1}: extra visible faces, retrying")
                    continue
                img.save(paths[i], quality=95)
                print(f"[img] local scene {i + 1}/{len(paths)} done")
                break
        except Exception as e:
            print(f"[img] local scene {i + 1} failed: {type(e).__name__}: {str(e)[:120]}")

# ---------------------------------------------------------------- orchestration
def generate_all(script, seed, workdir):
    n = len(script["scenes"])
    best, best_count = None, -1
    tiers = []
    for name, fn in (("cloudflare", cloudflare), ("pollinations", pollinations), ("local", local_sd)):
        paths = [f"{workdir}/{name}_{i}.jpg" for i in range(n)]
        fn(script, paths, seed)
        have = [p if os.path.exists(p) and os.path.getsize(p) > 3000 else None for p in paths]
        count = sum(1 for p in have if p)
        print(f"[img] tier {name}: {count}/{n} images")
        tiers.append((count, have))
        if count > best_count:
            best, best_count = have, count
        if count == n:
            break
    out = list(best) if best else [None] * n
    for _, have in sorted(tiers, key=lambda x: -x[0]):    # gaps: take that scene's picture from another source first
        for i in range(n):
            if not out[i] and have[i]:
                out[i] = have[i]
    if best_count <= 0 and PEXELS_API_KEY:                 # nothing AI worked at all: stock photos
        for i, sc in enumerate(script["scenes"]):
            try:
                r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": PEXELS_API_KEY},
                                 params={"query": sc.get("keywords", "temple"), "orientation": "portrait", "per_page": 5}, timeout=30)
                ph = r.json().get("photos", [])
                if ph:
                    p = f"{workdir}/pexels_{i}.jpg"
                    _save(requests.get(random.choice(ph)["src"]["portrait"], timeout=60).content, p); out[i] = p
            except Exception:
                pass
    present = [i for i, p in enumerate(out) if p]
    if not present:
        raise RuntimeError("No usable scene images; stopping before upload")
    for i, p in enumerate(out):                            # never a blank screen: borrow the nearest picture
        if not p and present:
            out[i] = out[min(present, key=lambda j: abs(j - i))]
            print(f"[img] scene {i + 1} reuses the picture of scene {min(present, key=lambda j: abs(j - i)) + 1}")
    return out
