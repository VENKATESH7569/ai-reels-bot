"""Write ORIGINAL story / remix scripts with Gemini's free API (model auto-detected)."""
import json, os, random, re, time, requests
from config import *

BASE = "https://generativelanguage.googleapis.com/v1beta"
MODEL_OVERRIDE = os.environ.get("GEMINI_MODEL", "").strip()
_AVOID = ("lite", "image", "tts", "live", "audio", "thinking", "exp", "preview",
          "vision", "embedding", "learnlm", "gemma", "robotics", "computer")

GENRES = [("horror", 55), ("mystery_twist", 12), ("emotional_moral", 10),
          ("village_folk_tale", 10), ("funny_surprise", 8), ("thriller_suspense", 5)]

def pick_genre():
    return random.choices([g for g, _ in GENRES], weights=[w for _, w in GENRES])[0]

COMMON = """
LANGUAGE RULES
- Narration, title and description are written in natural SPOKEN {lang} (use {lang} script only; names are fine).
  Short punchy sentences. Use "..." for dramatic pauses. No emojis inside narration.
- image_prompt, style and character descriptions are in ENGLISH.

STORY RULES
- Scene 1 is a hook that creates curiosity or fear in under 3 seconds of speech.
- Build tension, then an unexpected twist, then a memorable last line that makes people want to replay or comment.
- 9 to 11 scenes, each narration 8 to 16 words, total 100 to 130 words (about 60 seconds).
- Fiction only. NEVER say it is a true story. No real people, real places tied to real incidents, brands, or copyrighted characters.
- No gore, no sexual content, no hate, no violence against children. Scary through atmosphere and suspense only.

VISUAL RULES (important, this decides how good the video looks)
- "style": ONE reusable art-direction sentence used for every image, e.g. "cinematic dark fantasy illustration, volumetric fog, moody teal and amber lighting, ultra detailed, 35mm film look".
- "characters": 1 to 3 recurring characters, each with a FIXED detailed visual description (age, clothes, hair, build, colours).
  Never use real people or celebrities. Scenes mention characters by name in "characters".
- "image_prompt": describe exactly what is visible in that scene: subject, action, setting, camera angle, lighting. Vary shots (close-up, wide, over-shoulder, low angle). No text in image.
- "camera": one of zoom_in, zoom_out, pan_left, pan_right. Vary it.

Return ONLY JSON:
{{"topic_title": "<short unique English label for this story>",
 "title": "<catchy {lang} title under 60 chars>",
 "description": "<2 short {lang} lines. End with a line saying this is a fictional story>",
 "hashtags": ["#Shorts", "..."],
 "genre": "<genre>", "mood": "horror" or "warm",
 "voice_gender": "male" or "female",
 "style": "...",
 "characters": {{"Name": "fixed visual description"}},
 "scenes": [{{"narration": "...", "image_prompt": "...", "characters": ["Name"], "camera": "zoom_in", "keywords": "2-3 word stock photo search"}}]}}"""

STORY_PROMPT = """You are a viral {lang} storyteller who writes 60 second vertical Shorts/Reels.
Write ONE brand-new original story. Genre: {genre}.
{genre_note}
Avoid repeating these recent stories: {recent}

Optional idea sparks (use loosely or ignore):
{cands}
""" + COMMON

REMIX_PROMPT = """You are a viral {lang} Shorts creator. Below are currently TRENDING Shorts/ideas (inspiration only).
Pick the one with the strongest hook, work out its underlying concept and format, then create a BRAND-NEW video with
the same kind of appeal: completely new characters, new setting, new events and your own words. Never copy or
paraphrase the original narration. Choose the genre that fits best (horror, mystery, emotional, funny, curiosity).
Avoid repeating these recent videos: {recent}

Trending inspiration:
{cands}
""" + COMMON

GENRE_NOTES = {
    "horror": "Make it genuinely creepy: slow dread, an eerie setting (night, old house, village, hostel, road), a chilling twist. The voice will be deep and slow, so write ominous, whispery lines.",
    "mystery_twist": "A puzzling situation with a clever twist ending.",
    "emotional_moral": "A touching story with a warm, uplifting message.",
    "village_folk_tale": "A Telugu-village flavoured folk tale with a clever or moral ending.",
    "funny_surprise": "A light, funny story with a surprise punchline.",
    "thriller_suspense": "Fast, tense and suspenseful with a shocking final reveal.",
}

def discover_models():
    try:
        r = requests.get(f"{BASE}/models", params={"key": GEMINI_API_KEY, "pageSize": 200}, timeout=30)
        r.raise_for_status()
    except requests.exceptions.RequestException as e:
        print("[gemini] model list failed, using defaults:", type(e).__name__)
        return ["gemini-2.5-flash", "gemini-flash-latest"]
    names = [m["name"].split("/")[-1] for m in r.json().get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", []) and "flash" in m["name"]]
    def rank(n):
        v = re.search(r"gemini-(\d+(?:\.\d+)?)", n)
        return (not any(b in n for b in _AVOID), float(v.group(1)) if v else 0.0, -len(n))
    ranked = sorted(names, key=rank, reverse=True)
    # always keep one long-established model as a safety net at the end
    for safe in ("gemini-2.5-flash", "gemini-flash-latest"):
        if safe not in ranked[:5]:
            ranked = ranked[:4] + [safe]
            break
    return ranked

def _call(model, body):
    """One model, short timeouts. Never raises: returns a response or None."""
    url = f"{BASE}/models/{model}:generateContent"
    r = None
    for attempt in range(3):
        try:
            r = requests.post(url, params={"key": GEMINI_API_KEY}, json=body, timeout=(15, 80))
        except requests.exceptions.RequestException as e:
            print(f"[gemini] {model} attempt {attempt + 1}: {type(e).__name__}")
            if attempt == 0:
                continue
            return None
        if r.status_code in (429, 500, 503):
            time.sleep(8 * (attempt + 1)); continue
        return r
    return r

def _valid(d):
    sc = [s for s in d.get("scenes", []) if s.get("narration") and s.get("image_prompt")]
    if not 5 <= len(sc) <= 14:
        return False
    d["scenes"] = sc
    d.setdefault("characters", {})
    d["mood"] = "horror" if d.get("mood") == "horror" else "warm"
    return True

def generate(mode, genre, cands, recent_titles):
    cand_text = "\n".join(f"- {c['title']} :: {c.get('context', '')}" for c in cands[:25]) or "(none, invent freely)"
    tmpl = STORY_PROMPT if mode == "story" else REMIX_PROMPT
    prompt = tmpl.format(lang=L["name"], genre=genre, genre_note=GENRE_NOTES.get(genre, ""),
                         recent="; ".join(recent_titles[-20:]) or "none", cands=cand_text)
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.95,
                                 "maxOutputTokens": 8192}}
    models = [MODEL_OVERRIDE] if MODEL_OVERRIDE else discover_models()[:5]
    print("[gemini] models to try:", models)
    for model in models:
        r = _call(model, body)
        if r is None or not r.ok:
            print(f"[gemini] {model} -> {'no response' if r is None else 'HTTP ' + str(r.status_code)}, trying next")
            continue
        try:
            raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            data = json.loads(re.sub(r"^```(?:json)?|```$", "", raw.strip()).strip())
            if _valid(data):
                data.setdefault("genre", genre)
                print(f"[gemini] using {model}")
                return data
            print(f"[gemini] {model}: script failed validation")
        except Exception as e:
            print(f"[gemini] {model} bad output: {e}")
    raise RuntimeError("No Gemini model produced a valid script (see log above)")
