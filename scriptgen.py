"""Write an ORIGINAL short-video script with Gemini's free API."""
import json, os, re, time, requests
from config import *

PROMPT = """You are a scriptwriter for 35-45 second vertical Shorts/Reels in {lang}.
Niche focus: {niche}

Candidate trending topics (title + context):
{cands}

Pick the single best topic for a viral, informative short and write the script.

STRICT RULES (copyright + accuracy):
- Fully original wording. Never quote articles, videos, lyrics or people.
- Use ONLY facts present in the provided context. Do not invent numbers, names, quotes or dates. If context is thin, keep claims general.
- No claims that could defame real people.
- image_prompt: generic stylized cinematic illustration. NO real people or celebrities, NO logos or brands, NO copyrighted characters, NO text in image.
- Scene 1 is a strong hook (under 12 words). Last scene is a short call to action (follow for more).
- 6 to 8 scenes, each narration 8-18 words, total 90-120 words.

Return ONLY JSON:
{{"topic_title": "<exact candidate title you picked>",
 "title": "<catchy title under 70 chars>",
 "description": "<2 short sentences>",
 "hashtags": ["#AI", "..."],
 "scenes": [{{"narration": "...", "image_prompt": "...", "keywords": "2-3 word stock photo search"}}]}}"""

BASE = "https://generativelanguage.googleapis.com/v1beta"
MODEL_OVERRIDE = os.environ.get("GEMINI_MODEL", "").strip()
_AVOID = ("lite", "image", "tts", "live", "audio", "thinking", "exp", "preview",
          "vision", "embedding", "learnlm", "gemma", "robotics", "computer")

def discover_models():
    """Ask the API which models this key can use, so a retired model name never breaks the bot."""
    r = requests.get(f"{BASE}/models", params={"key": GEMINI_API_KEY, "pageSize": 200}, timeout=30)
    r.raise_for_status()
    names = [m["name"].split("/")[-1] for m in r.json().get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", [])
             and "flash" in m["name"]]
    def rank(n):
        v = re.search(r"gemini-(\d+(?:\.\d+)?)", n)
        return (not any(b in n for b in _AVOID), float(v.group(1)) if v else 0.0, -len(n))
    return sorted(names, key=rank, reverse=True)

def _call(model, body):
    url = f"{BASE}/models/{model}:generateContent"
    r = None
    for attempt in range(3):
        r = requests.post(url, params={"key": GEMINI_API_KEY}, json=body, timeout=90)
        if r.status_code in (429, 500, 503):
            time.sleep(8 * (attempt + 1)); continue
        break
    return r

def generate(cands):
    text = "\n".join(f"- {c['title']} :: {c['context']}" for c in cands)
    body = {"contents": [{"parts": [{"text": PROMPT.format(lang=L["name"], niche=NICHE, cands=text)}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.8}}
    models = [MODEL_OVERRIDE] if MODEL_OVERRIDE else discover_models()[:5]
    print("[gemini] models to try:", models)
    for model in models:
        r = _call(model, body)
        if not r.ok:
            print(f"[gemini] {model} -> HTTP {r.status_code}"); continue
        try:
            raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            data = json.loads(re.sub(r"^```(?:json)?|```$", "", raw.strip()).strip())
            scenes = [s for s in data.get("scenes", []) if s.get("narration")]
            if 4 <= len(scenes) <= 10:
                data["scenes"] = scenes
                print(f"[gemini] using {model}")
                return data
        except Exception as e:
            print(f"[gemini] {model} bad output: {e}")
    raise RuntimeError("No Gemini model produced a valid script (see log above)")
