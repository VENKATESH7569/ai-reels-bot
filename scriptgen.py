"""Write an ORIGINAL short-video script with Gemini's free API."""
import json, time, requests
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

def generate(cands):
    text = "\n".join(f"- {c['title']} :: {c['context']}" for c in cands)
    body = {"contents": [{"parts": [{"text": PROMPT.format(lang=L["name"], niche=NICHE, cands=text)}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.8}}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    for attempt in range(4):
        r = requests.post(url, params={"key": GEMINI_API_KEY}, json=body, timeout=90)
        if r.status_code in (429, 500, 503):
            time.sleep(10 * (attempt + 1)); continue
        r.raise_for_status()
        data = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
        scenes = [s for s in data.get("scenes", []) if s.get("narration")]
        if 4 <= len(scenes) <= 10:
            data["scenes"] = scenes
            return data
    raise RuntimeError("Gemini did not return a valid script")
