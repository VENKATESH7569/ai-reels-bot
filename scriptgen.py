"""Story engine (Gemini free API, model auto-detected): series planning, part writing, standalone stories."""
import json, os, random, re, time, requests
from config import *

BASE = "https://generativelanguage.googleapis.com/v1beta"
MODEL_OVERRIDE = os.environ.get("GEMINI_MODEL", "").strip()
_AVOID = ("lite", "image", "tts", "live", "audio", "thinking", "exp", "preview",
          "vision", "embedding", "learnlm", "gemma", "robotics", "computer")

# ---------------------------------------------------------------- Gemini plumbing
def discover_models():
    try:
        r = requests.get(f"{BASE}/models", params={"key": GEMINI_API_KEY, "pageSize": 200}, timeout=30)
        r.raise_for_status()
    except requests.exceptions.RequestException as e:
        print("[gemini] model list failed, using defaults:", type(e).__name__)
        return ["gemini-2.5-flash", "gemini-flash-latest"]
    names = [m["name"].split("/")[-1] for m in r.json().get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", []) and "flash" in m["name"]
             and "tts" not in m["name"]]
    def rank(n):
        v = re.search(r"gemini-(\d+(?:\.\d+)?)", n)
        return (not any(b in n for b in _AVOID), float(v.group(1)) if v else 0.0, -len(n))
    ranked = sorted(names, key=rank, reverse=True)
    for safe in ("gemini-2.5-flash", "gemini-flash-latest"):
        if safe not in ranked[:5]:
            ranked = ranked[:4] + [safe]
            break
    return ranked

def _call(model, body):
    url = f"{BASE}/models/{model}:generateContent"
    r = None
    for attempt in range(3):
        try:
            r = requests.post(url, params={"key": GEMINI_API_KEY}, json=body, timeout=(15, 100))
        except requests.exceptions.RequestException as e:
            print(f"[gemini] {model} attempt {attempt + 1}: {type(e).__name__}")
            if attempt == 0:
                continue
            return None
        if r.status_code in (429, 500, 503):
            time.sleep(8 * (attempt + 1)); continue
        return r
    return r

def gemini_json(prompt, validator, temperature=0.9):
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": temperature,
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
            if validator(data):
                print(f"[gemini] using {model}")
                return data
            print(f"[gemini] {model}: output failed validation")
        except Exception as e:
            print(f"[gemini] {model} bad output: {e}")
    raise RuntimeError("No Gemini model produced valid output (see log above)")

# ---------------------------------------------------------------- shared rules
RULES = """
LANGUAGE AND VOICE RULES
- title, description and every narration line are in natural SPOKEN {lang} script (names allowed). Write like a gifted
  storyteller speaking, not like a textbook: short sentences, emotion, rhythm. Use correct standard spellings of names.
- A human narrator will read this aloud: use "..." for dramatic pauses, "?" and "!" for emphasis. NEVER use digits,
  symbols, emojis, brackets or English letters in narration (write numbers as words).
- image_prompt, style and character descriptions are in ENGLISH.

VISUAL RULES (this decides how good the video looks)
- "style": ONE reusable art-direction sentence for every image of this story.
- "characters": 1 to 4 recurring characters, each with a FIXED, DISTINCTIVE visual description (age, face, clothes,
  hair, colours, accessories) so they look the same in every image. Never real people or celebrities.
- each scene's "image_prompt" must show EXACTLY what that narration line says: who, what they do, where, camera angle,
  lighting, emotion. Vary shots (extreme close-up, wide establishing, over-the-shoulder, low angle, silhouette).
  Compose one continuous shot, describe each visible person once, and keep faces and hands inside the frame.
  Lead with the visible action and framing in under 40 English words. Keep the same wardrobe across shots.
  No text or letters in the image. Name the characters present in "characters".
- "camera": one of zoom_in, zoom_out, pan_left, pan_right (vary them).
- "mood": "horror" (scary), "devotional" (gods, epics, sacred stories) or "warm" (everything else).
- "voice_gender": "male" or "female" (the narrator).

CATEGORY NOTES
{category_note}
"""

CATEGORY_NOTES = {
    "mythology": ("Retell this faithfully from the traditional sources (Valmiki Ramayanam, Vyasa Mahabharatam, Bhagavata Purana and other "
                  "Puranas). Do NOT invent events or change the meaning; if tellings differ, follow the most widely told version. "
                  "Tone: reverent, emotional, awe-inspiring; never humorous about deities. Mention the source in 'source'. "
                  "Depict deities in classical Indian devotional-art style with ACCURATE iconography and dignity (for example "
                  "Vishnu: dark blue skin, four arms holding conch, discus, mace and lotus, yellow garments, crown, Kaustubha gem; "
                  "Rama: dark green-blue skin, bow and arrows, crown, calm eyes; Krishna: dark blue skin, peacock feather, flute, yellow dhoti; "
                  "Hanuman: golden-orange, mace, devoted folded-hands pose; Shiva: blue throat, crescent moon, matted hair, Ganga, trident). "
                  "Rich colours, golden divine light, temple and forest settings. No nudity, no mockery. mood = devotional."),
    "horror": ("Fiction only, NEVER claim it is a true story; no real people, places tied to real incidents, brands. Genuinely creepy: slow dread, "
               "eerie setting (night, old house, village, hostel, road), a chilling twist. Scary through atmosphere and suspense only: no gore, "
               "no violence against children. Visuals: moody but READABLE, always with a clear subject (a person, a creature, an object), "
               "not just dark empty scenery; use silhouettes and back views to keep characters consistent. mood = horror."),
    "thriller_mystery": "Fiction. A puzzling situation, rising tension, a clever twist ending. Clear, readable visuals. mood = warm.",
    "moral_folk": "A Telugu folk tale or moral story with a clever or touching ending, village settings, warm colours. mood = warm.",
    "funny_emotional": "A light funny story with a surprise punchline OR a touching emotional story. Warm colours. mood = warm.",
}

JSON_SCENE = ('"scenes": [{{"narration": "...", "image_prompt": "...", "characters": ["Name"], '
              '"camera": "zoom_in"}}]')

def _scenes_ok(d, lo=8, hi=15, wlo=55, whi=135):
    sc = [s for s in d.get("scenes", []) if s.get("narration") and s.get("image_prompt")]
    words = sum(len(s["narration"].split()) for s in sc)
    if not (lo <= len(sc) <= hi and wlo <= words <= whi):
        return False
    d["scenes"] = sc
    return True

def _finish(d, base):
    for k in ("style", "characters", "mood", "voice_gender"):
        d.setdefault(k, base.get(k))
    d["mood"] = d["mood"] if d["mood"] in ("horror", "devotional", "warm") else base.get("mood", "warm")
    if d.get("voice_gender") not in ("male", "female"):
        d["voice_gender"] = base.get("voice_gender") or "male"
    d.setdefault("characters", {})
    d.setdefault("hashtags", [])
    return d

def _recent(recent):
    return "; ".join(recent[-25:]) or "none"

def _ideas(cands):
    return "\n".join(f"- {c['title']} :: {c.get('context', '')}" for c in cands[:25]) or "(none, choose freely)"

# ---------------------------------------------------------------- series planning
PLAN_PROMPT = """You are a head writer for a viral {lang} Shorts/Reels story channel. Plan ONE multi-part story series.
Category: {category}
Pick the single strongest story from the ideas below (trending ideas are inspiration only, never copy a video) and plan it
as a series of between {pmin} and {pmax} parts. Choose the number of parts by how big the story naturally is: a short episode
= {pmin}, a big epic arc = {pmax}. Each part is a 60-second video that must hook, move the story, and END ON A CLIFFHANGER
(the final part resolves everything).
Do not repeat these recent stories: {recent}

Ideas:
{ideas}
""" + RULES + """
Return ONLY JSON:
{{"series_title": "<catchy {lang} series title under 50 chars>", "series_title_en": "<short English label>",
 "logline": "<one English sentence>", "total_parts": <integer>, "category": "{category}",
 "mood": "...", "voice_gender": "...", "source": "<source text or 'original fiction'>",
 "style": "...", "characters": {{"Name": "fixed description"}}, "hashtags": ["#Shorts", "..."],
 "outline": [{{"part": 1, "title": "<{lang} part title>", "beats": "<2-3 English sentences of what happens>", "cliffhanger": "<English>"}}]}}"""

def plan_series(category, cands, recent):
    prompt = PLAN_PROMPT.format(lang=L["name"], category=category, pmin=PARTS_MIN, pmax=PARTS_MAX,
                                recent=_recent(recent), ideas=_ideas(cands),
                                category_note=CATEGORY_NOTES.get(category, ""))
    def ok(d):
        try:
            n = int(d["total_parts"])
        except Exception:
            return False
        if not PARTS_MIN <= n <= PARTS_MAX or len(d.get("outline", [])) != n:
            return False
        d["total_parts"] = n
        return bool(d.get("style") and d.get("characters") and d.get("series_title"))
    plan = gemini_json(prompt, ok)
    plan["category"] = category
    plan = _finish(plan, {"mood": "devotional" if category == "mythology" else ("horror" if category == "horror" else "warm")})
    plan["seed"] = random.randint(1, 10**6)
    plan["next_part"] = 1
    plan["parts_done"] = []
    return plan

# ---------------------------------------------------------------- one part of a series
PART_PROMPT = """You are writing PART {n} of {total} of the {lang} story series "{series_title}" (category: {category}).
Series logline: {logline}
Source: {source}

FULL OUTLINE:
{outline}

WHAT HAS ALREADY BEEN TOLD:
{done}

Write ONLY part {n}, following its outline entry. {position_rule}
Length: 10 to 13 scenes, 7 to 10 words each, total 80 to 95 words (about 60 seconds when narrated slowly). Hook in the first line.
Keep the same characters, style and tone. Do not repeat earlier parts.
""" + RULES + """
Return ONLY JSON:
{{"title": "<{lang} title for this part, no part number>", "description": "<2 short {lang} lines>",
 "hashtags": ["#Shorts", "..."], "summary": "<2 English sentences of what happened in this part>",
 """ + JSON_SCENE + "}}"

def write_part(active, n, recent):
    total = active["total_parts"]
    outline = "\n".join(f"Part {o['part']}: {o['title']} | {o['beats']} | cliffhanger: {o.get('cliffhanger', '')}"
                        for o in active["outline"])
    done = "\n".join(f"Part {p['part']}: {p.get('summary', '')}" for p in active.get("parts_done", [])) or "(nothing yet)"
    if n == 1:
        rule = "This is the opening: hook strongly, introduce the characters, end on a cliffhanger."
    elif n < total:
        rule = ("Start with a one-line recap of the previous part (at most 10 words, beginning like 'last time...'), then continue. "
                "End on a cliffhanger that makes people want part " + str(n + 1) + ".")
    else:
        rule = "This is the FINAL part: start with a one-line recap, deliver the climax and a satisfying resolution, end with a memorable last line."
    prompt = PART_PROMPT.format(n=n, total=total, lang=L["name"], series_title=active["series_title"],
                                category=active["category"], logline=active.get("logline", ""),
                                source=active.get("source", ""), outline=outline, done=done, position_rule=rule,
                                category_note=CATEGORY_NOTES.get(active["category"], ""))
    d = gemini_json(prompt, _scenes_ok)
    return _finish(d, active)

# ---------------------------------------------------------------- standalone story
STANDALONE_PROMPT = """You are a viral {lang} storyteller writing ONE COMPLETE story for a single 90 to 120 second vertical Short/Reel.
The story must reach a clear, satisfying END inside this one video (no "to be continued", no parts): hook, setup, rising
conflict, climax, resolution, and a memorable closing line (a twist, a moral, or a chill). Pick a story small enough to be
told properly in about 150 words; compress faithfully, never rush the ending.
Category: {category}
Pick the strongest idea below (trending ideas are inspiration only, never copy a video).
Do not repeat these recent stories: {recent}

Ideas:
{ideas}

Length: 14 to 18 scenes, 8 to 11 words each, total 130 to 170 words (about 100 seconds when narrated slowly). Every scene
is a NEW picture, so each narration line must describe something visual that happens.
""" + RULES + """
Return ONLY JSON:
{{"topic_title": "<short English label>", "title": "<catchy {lang} title under 60 chars>",
 "description": "<2 short {lang} lines>", "hashtags": ["#Shorts", "..."], "summary": "<English>",
 "mood": "...", "voice_gender": "...", "source": "...", "style": "...", "characters": {{"Name": "fixed description"}},
 """ + JSON_SCENE + "}}"

def write_standalone(category, cands, recent):
    prompt = STANDALONE_PROMPT.format(lang=L["name"], category=category, recent=_recent(recent), ideas=_ideas(cands),
                                      category_note=CATEGORY_NOTES.get(category, ""))
    d = gemini_json(prompt, lambda x: _scenes_ok(x, 12, 20, 110, 210) and bool(x.get("style")))
    d["category"] = category
    return _finish(d, {"mood": "devotional" if category == "mythology" else ("horror" if category == "horror" else "warm")})
