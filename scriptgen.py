from devotional import STYLE, REVEALS
"""Story engine (Gemini free API, model auto-detected): series planning, part writing, standalone stories."""
import json, os, random, re, time, requests
from functools import lru_cache
from config import *
import gemini_pool

BASE = "https://generativelanguage.googleapis.com/v1beta"
MODEL_OVERRIDE = os.environ.get("GEMINI_MODEL", "").strip()
_AVOID = ("lite", "image", "tts", "live", "audio", "thinking", "exp", "preview",
          "vision", "embedding", "learnlm", "gemma", "robotics", "computer")

# ---------------------------------------------------------------- Gemini plumbing
@lru_cache(maxsize=1)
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
    # Keep a lower-cost stable model in the rotation during Flash capacity spikes.
    lite = next((m for m in ranked if "lite" in m and not any(b in m for b in _AVOID if b!="lite")),None)
    if lite:
        ranked = list(dict.fromkeys(ranked[:2]+[lite]+ranked))
    return ranked

def _call(model, body, read_timeout=65):
    url = f"{BASE}/models/{model}:generateContent"
    for attempt in range(3):
        try:
            response = gemini_pool.generate(url, GEMINI_API_KEY, body, read_timeout)
        except requests.RequestException as e:
            print(f"[gemini] {model}: {type(e).__name__}")
            return None
        if attempt == 2 or response.status_code not in (429,500,502,503,504):
            return response
        delay = 3 * 2**attempt + random.random()
        retry = response.headers.get("Retry-After", "")
        if retry.isdigit():
            delay = max(delay, int(retry))
        if response.status_code == 429:
            # Avoid repeated calls against an exhausted daily allocation.
            try:
                error = response.json().get("error",{})
                details = error.get("details",[])
                daily = any("perday" in v.get("quotaId","").lower()
                            for d in details for v in d.get("violations",[]))
                for d in details:
                    if "retryDelay" in d:
                        delay = max(delay,float(d["retryDelay"].rstrip("s")))
                        retry = "specified"
            except (TypeError,ValueError,AttributeError):
                return response
            if daily or not retry or attempt:
                return response
        if delay>30:
            return response
        print(f"[gemini] HTTP {response.status_code}, waiting {delay:.1f}s")
        time.sleep(delay)


_cooldown = 0


def gemini_json(prompt, validator, temperature=0.9, image_parts=(), backup=None):
    body = {"contents": [{"parts": [{"text": prompt}, *image_parts]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": temperature,
                                 "maxOutputTokens": 8192}}
    global _cooldown
    models = []
    if GEMINI_API_KEY and time.monotonic() >= _cooldown:
        try:
            models = [MODEL_OVERRIDE] if MODEL_OVERRIDE else discover_models()[:3]
        except (ValueError, KeyError, TypeError, AttributeError):
            models = ["gemini-flash-latest"]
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
    if models:
        _cooldown = time.monotonic()+300
    if not backup and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.getenv("SAVE_IMAGE_QUOTA")=="1":
        from runner_ai import generate as local
        print("[backup] using runner for text and review to reserve Workers AI for art")
        return local(prompt,validator,temperature,image_parts)
    from backup_ai import generate
    print("[backup] switching to Workers AI")
    try:
        if backup:
            return backup(generate)
        return generate(prompt, validator, temperature, image_parts)
    except RuntimeError:
        if os.getenv("RUNNER_ENVIRONMENT")!="github-hosted":
            raise
        from runner_ai import generate as local
        if not backup:
            return local(prompt,validator,temperature,image_parts)
        from runner_ai import story
        return backup(story)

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
  For at least four key actions show one prominent figure with clearly separated limbs, visible elbows,
  hands and face. Use side views for animal movement. Avoid hiding a gesture behind another character.
  Lead with the visible action and framing in under 40 English words. Keep the same wardrobe across shots.
  No text or letters in the image. Name the characters present in "characters".
- "camera": one of zoom_in, zoom_out, pan_left, pan_right (vary them).
- "mood": "horror" (scary), "devotional" (gods, epics, sacred stories) or "warm" (everything else).
- "voice_gender": "male" or "female" (the narrator).

STORY AND PUBLICATION COPY
- Start immediately with a concrete danger, decision, or question about the named deity that this episode answers.
  Make the very first spoken phrase understandable by itself. Ground the opening in the visible first shot.
  Lead with a concrete reversal or risk. For an epic duel, name both opponents and show what could turn the fight.
  Keep the source chronology. Show a cause, a choice, and its consequence; resolve the opening before the final line.
  Give one decisive choice room to breathe. If the source supports speech, paraphrase one short plea or challenge
  in the character's own voice with clear attribution. Never invent dialogue or facts to force this.
  Alternate decisive actions with a witness's reaction or a revealing detail. End on the consequence the viewer
  can see. For peaceful stories and temple traditions use discovery and wonder rather than manufacturing conflict.
  In a series, resolve the question for this part and only then introduce the next unresolved event.
- Compose for a phone: one unmistakable focal action per frame. Alternate a wide view of the problem with
  a closer view of the deity's response. Keep the key gesture, face and identifying attributes in the middle
  of the portrait; leave the lower quarter quiet for subtitles. Maintain location, costume and screen direction.
- Lead the title with the deity and a concrete action or object in natural {lang}, under 60 characters.
  Use a fresh angle grounded in this narration. Start the description with the specific turning point. Write two
  concise sentences naming the episode and explaining what the viewer learns. For instagram_hook, write a
  distinct opening question or vivid line in {lang} that the video actually answers. Use natural search terms.
  Give relevant hashtags for the deity, episode, alternate name, tradition and language. Keep hashtags and calls to action out
  of the prose. Avoid invented dialogue, generic suspense, promised blessings and engagement bait.

CATEGORY NOTES
{category_note}
"""

CATEGORY_NOTES = {"mythology": (
    "Tell only the assigned sacred episode in the stated source's order. Explain why the deity acts, "
    "what changes, and how the episode ends. Do not invent dialogue, miracles, motives or twists. "
    "Draw each narrated action as one clear 2D Indian devotional illustration. Keep the deity's form, "
    "clothing and colours consistent except for transformations in the brief. Use props only when the "
    "action calls for them. Show the cause before the result. Use the exact English deity name from "
    "the brief as a cast key and in scene character lists whenever visible. Name each visible cast member "
    "in the English image prompt. Keep the key action in the middle of the portrait frame."
)}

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
    d.update(style=STYLE, mood="devotional")
    if d.get("voice_gender") not in ("male", "female"):
        d["voice_gender"] = base.get("voice_gender") or "male"
    d.setdefault("characters", {})
    d.setdefault("hashtags", [])
    return d

def _recent(recent):
    return "; ".join(recent[-25:]) or "none"

def episode_brief(episode):
    return (f"Assigned episode: {episode['title']}. Central character: {episode['deity']}. "
            f"Source: {episode['source']}. Story order: {episode['beats']}")


def cast_matches(script, cast, episode):
    scenes = script.get("scenes", [])
    return (isinstance(cast, dict) and episode["deity"] in cast
            and any(episode["deity"] in sc.get("characters", []) for sc in scenes)
            and all(isinstance(sc.get("characters"), list)
                    and all(name in cast for name in sc["characters"]) for sc in scenes))

# ---------------------------------------------------------------- series planning
PLAN_PROMPT = """You are a head writer for a viral {lang} Shorts/Reels story channel. Plan ONE multi-part story series.
Category: {category}
Use the assigned sacred episode below and plan it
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
 "mood": "...", "voice_gender": "...", "source": "<assigned source text>",
 "style": "...", "characters": {{"Name": "fixed description"}}, "hashtags": ["#Shorts", "..."],
 "outline": [{{"part": 1, "title": "<{lang} part title>", "beats": "<2-3 English sentences of what happens>", "cliffhanger": "<English>"}}]}}"""

def plan_series(category, episode, recent):
    prompt = PLAN_PROMPT.format(lang=L["name"], category=category, pmin=PARTS_MIN, pmax=PARTS_MAX,
                                recent=_recent(recent), ideas=episode_brief(episode),
                                category_note=CATEGORY_NOTES.get(category, ""))
    def ok(d):
        try:
            n = int(d["total_parts"])
        except Exception:
            return False
        if not PARTS_MIN <= n <= PARTS_MAX or len(d.get("outline", [])) != n:
            return False
        d["total_parts"] = n
        return bool(d.get("style") and d.get("characters") and d.get("series_title") and episode["deity"] in d["characters"])
    plan = gemini_json(prompt, ok)
    plan.update(category=category, episode=episode, source=episode["source"])
    plan = _finish(plan, {"mood": "devotional"})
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
Length: 12 to 13 scenes, total 128 to 140 words (about 80 seconds). Hook in the first line.
Keep the same characters, style and tone. Do not repeat earlier parts.
""" + RULES + """
Return ONLY JSON:
{{"title": "<{lang} title for this part, no part number>", "description": "<two episode-specific {lang} sentences>", "instagram_hook": "<one short {lang} line>", "cover_title": "<2 to 5 {lang} words naming the deity or episode for the cover>",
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
    episode = active["episode"]
    prompt += "\n" + episode_brief(episode) + "\nFixed cast: " + json.dumps(active["characters"])
    d = gemini_json(prompt, lambda x: _scenes_ok(x, 10, 15, 115, 155) and cast_matches(x, active["characters"], episode))
    d.update(topic_title=episode["title"], source=episode["source"])
    return _finish(d, active)

# ---------------------------------------------------------------- standalone story
STANDALONE_PROMPT = """Tell one complete {lang} devotional story about the assigned episode.
Category: {category}
{ideas}
Choose a fresh opening angle compared with these previous titles: {recent}

Write 10 to 12 shots unless the supplied storyboard specifies a different count.
Aim for 128 to 140 spoken words TOTAL, about 80 seconds at a natural storytelling pace. Keep the supplied shot count even for a longer storyboard.
Start with one 3 to 5 word question or action. Put the central problem in the first shot.
Use your own words. Explain one specific choice or consequence using two concrete details from
this episode. Give the audience an insight that would make no sense attached to another story.
Do not recite a source passage or attach a generic moral.
Make one promise in the opening, then show evidence through action. By shot two, make it
clear what could be lost. Show the obstacle, a surprising choice, and the visible result.
Every 2-3 shots change what the viewer knows. Do not reveal a false mystery or make up dialogue.
Each following image must advance the action. Drop greetings, generic praise, repeated setup and recaps.
Use one or two short, speakable sentences per shot. Make the turning point visible and explain its consequence.
End with a concrete image that answers the opening. Keep the ending inside this video.
For the description, give a vivid detail and a reason the choice mattered. No requests to
like, share, follow or comment in any field. The separate discussion question is the only invitation. Avoid claims about what
will happen to the viewer. Write a separate discussion_question about a choice or detail a viewer
might interpret differently. Keep it brief, specific to this story, and distinct from the opening.
Use a short searchable title with the deity or episode first. Keep the cover title to 2 to 4 words.
""" + RULES + """
Return ONLY JSON:
{{"topic_title": "<short English label>", "title": "<catchy {lang} title under 60 chars>",
 "description": "<two episode-specific {lang} sentences>", "instagram_hook": "<one short {lang} line>", "cover_title": "<2 to 5 {lang} words naming the deity or episode for the cover>", "discussion_question": "<one natural {lang} question>", "hashtags": ["<deity>", "<episode>", "<language and genre>"], "summary": "<English>",
 "mood": "...", "voice_gender": "...", "source": "...", "style": "...", "characters": {{"Name": "fixed description"}},
 """ + JSON_SCENE + "}}"

OPENING = """
Shot 1 (3 to 5 spoken words): show the defining action or obstacle already in motion.
Name the concrete object or action in the first breath. No vague warning, greeting or title.
For example, show poison rising as the ocean churns instead of announcing danger.
Shot 2 (4 to 6 words): show the immediate effect on a specific person or place.
By shot 2 name the central character and pose one short, specific question about
the apparent impossibility or heartfelt choice. Use conversational spoken Telugu for te.
Never invent a number, a quotation or a motive to strengthen a hook.
Shot 3: show a decision or a new clue that starts answering the question. No recap.
Answer the opening question through a visible turning point. End on the human
consequence of that choice, without a generic moral, repeated hook or spoken CTA.
Plan a distinct physical beat every 2-4 seconds in longer scenes: intent, movement, reaction.
Use only events in the assigned episode, in order. For quiet stories open on a meaningful gesture.
Keep every face and the key action above the bottom third, clear of the subtitle band.
"""


def concise_opening(scenes):
    first, second = (scene["narration"].strip().split() for scene in scenes[:2])
    return (1 <= len(first) <= 5 and 1 <= len(second) <= 6
            and first != second)


def write_standalone(category, episode, recent):
    from storyboards import shot_order
    order = shot_order(episode["title"])
    if episode.get("episode_id"):
        order += ("\nGive each scene a different physical action matching the Telugu narration. "
            "Write each image_prompt in English naming the visible actors, setting and action. "
            "Use Krishna, Rama, Sita, Balarama, Hanuman, Shiva or Vishnu only when present. "
            "Name boy, sage, mother, king, guard and other supporting roles explicitly. "
            "Show the actual episode and never insert an unrelated god. No graphic violence.")
    from epic_rotation import INDEX
    if episode.get("episode_id") in INDEX:
        order += ("\nThe lead is "+episode["deity"]+". A lead can be a human warrior, animal or devotee. "
                  "The deity field means protagonist here. Preserve the actual identity. No invented gods. "
                  "Begin on the precise threat, dilemma or price of victory. By the second scene give a first answer "
                  "instead of asking a second question. Show an irreversible choice by scene three. "
                  "Use contrasting action and reaction. No gore or made-up powers. "
                  "Keep names like Karna, Bhima, Jatayu and Abhimanyu spelled exactly in English visual prompts. "
                  "Use a physical verb and name the weapon when present. Put the Telugu hero name in the title.")
    prompt = STANDALONE_PROMPT.format(lang=L["name"], category=category, recent=_recent(recent), ideas=episode_brief(episode),
                                      category_note=CATEGORY_NOTES.get(category, ""))
    if episode.get("episode_id") in INDEX:
        prompt = prompt.replace("deity", "protagonist").replace("devotional story", "epic story")
    repeat = episode.get("appearances", 0) > 0
    if repeat:
        approaches = ("Explain a small but consequential detail from a witness's perspective.",
                      "Trace a single cause and its consequence using a contrast between two images.",
                      "Explain the meaning of an object, place or name through the episode.")
        prompt += "\n" + approaches[(episode["appearances"] - 1) % len(approaches)]
        prompt += " Use a fresh perspective within the assigned actions."
    prompt += (f"\nIdentify {episode['deity']} naturally when first introduced in the requested language. "
               "Begin the answer in scene two. Use a concise title naming the lead and event.")
    reveal = REVEALS.get(episode["title"])
    if episode.get("episode_id"):
        direction = (
            "\nOpen mid-action with a precise obstacle, surprising image or urgent choice. "
            "In two short breaths make clear who could lose what. Do not announce the result. "
            "By shot 3 show an attempt. Move from obstacle to response to consequence, "
            "changing the active subject or visible action each time. Give the decisive "
            "act a short, forceful spoken sentence and a reaction. Close the story fully. "
            "Use natural Telugu verbs for te. No fabricated danger, generic praise, or engagement bait. "
            "For a reunion build anticipation from a specific source detail. Never force a battle.")
        order += direction
    if reveal:
        scene_number, event = reveal
        prompt += (f"\nBuild devotional awe. Open on a concrete danger or seemingly impossible task. "
                   f"Build tension through visible details. In scene {scene_number} show and narrate: {event}. "
                   "Give that action one short powerful sentence. End on the change it brought. "
                   "No invented dialogue, exaggerated claims, or calls for engagement in the narration.")
    elif not episode.get("episode_id"):
        prompt += "\nTell this as a quiet story of trust and compassion. End with a specific tender image."
    if reveal:
        prompt += ("\nLead with what could be lost, seen through the eyes of a witness in the source. "
                   "Show a concrete obstacle, then a beat of stillness just before the divine intervention. "
                   "In the reveal shot clearly name and show the deity performing the assigned action. "
                   "Resolve with the same place or person visibly transformed. Avoid invented quotes.")
    prompt += ("\nExactly 10 scenes. Use a single visible action and at most two foreground characters per image. "
               "Keep English image prompts under 22 words. Name each figure with a short defining visual trait. "
               "For unseen events show a place or object mentioned in narration. No multi-panel images. "
               "Keep character descriptions under 15 words. After the first two short shots, use about 15 to 16 words per shot. Explain the motivation, turning point and aftermath without repetition.") + OPENING + order
    def valid_story(candidate, *, fallback=False):
        if not _scenes_ok(candidate, 10, 12, 115, 155):
            return False
        scenes = candidate["scenes"]
        # Keep the prior safety margin on the last-resort runner. Never
        # truncate a sentence or lose a valid batch for one extra word.
        opening_ok = (1 <= len(scenes[0]["narration"].split()) <= 8
                      if fallback else concise_opening(scenes))
        return (opening_ok and bool(candidate.get("title"))
                and candidate["title"] not in recent
                and cast_matches(candidate, candidate.get("characters"), episode))

    def compact_story(generate):
        brief = (episode_brief(episode) + OPENING + order + f"""
Write an original {L['name']} devotional short for this episode. Build tension, finish with a concrete emotional consequence. Do not invent dialogue or events. Use exactly ten scenes and 128 to 140 spoken words total for an 80-second story.
{f"Show {reveal[1]} in scene {reveal[0]}." if reveal else ""}
Return one JSON object. Use these keys and no commentary:
title (lead and specific action under 60 characters), cover_title, description (two sentences naming the turning point without hashtags), discussion_question in {L['name']}, hashtags (list), characters (object mapping names in English including {episode['deity']} to brief visible traits), scenes (10 objects).
Each scene has two keys: narration (one or two natural {L['name']} sentences, about 15 to 16 words per shot after shot two), image_prompt (one matching action with exact English names of visible characters, under 20 words). Include {episode['deity']} by name in the image_prompt when visible. No text in images.
Show one main figure with visible joints and a clear action in at least four shots. Keep animal forms in profile.
Avoid these titles: {_recent(recent[-4:])}""")
        def adapt(obj):
            cast = obj.get("characters")
            if not isinstance(cast,dict) or not all(isinstance(x,str) for x in cast.values()):
                return False
            if not isinstance(obj.get("scenes"),list):
                return False
            for scene in obj["scenes"]:
                if not isinstance(scene,dict) or not all(isinstance(scene.get(k),str) for k in ("image_prompt","narration")):
                    return False
                scene["characters"] = [name for name in cast if name.lower() in scene["image_prompt"].lower()]
                if LANGUAGE=="te" and not re.search("[అ-౿]",scene["narration"]):
                    return False
            if not isinstance(obj.get("title"),str) or not valid_story(obj, fallback=True):
                return False
            obj["instagram_hook"]=obj["scenes"][0]["narration"]
            return True
        return generate(brief,adapt,0.55)
    import matsya_story, ganga_story, ring_story
    if (LANGUAGE == "te" and episode["title"] == matsya_story.TITLE and not repeat
            and os.getenv("PUBLISH_TAG") == "reels-slots/2026-12-19-morning"):
        d = matsya_story.story()
        if not valid_story(d):
            raise ValueError("Matsya script failed story validation")
    elif LANGUAGE == "te" and episode["title"] in (ganga_story.TITLE, ring_story.TITLE) and not repeat:
        d = (ganga_story if episode["title"] == ganga_story.TITLE else ring_story).story()
        if not valid_story(d):
            raise ValueError("Storyboard script failed story validation")
    else:
        d = gemini_json(prompt, valid_story, backup=compact_story)
    for scene in d["scenes"]:
        scene.pop("art_id", None)
    d.update(category=category, topic_title=episode["title"], source=episode["source"])
    return _finish(d, {"mood": "devotional"})
