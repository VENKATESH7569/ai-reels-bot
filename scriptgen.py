from devotional import STYLE, REVEALS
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

def _responses(models, body):
    """Try alternatives before retrying a busy model. Never retry a permanent error."""
    pending = list(dict.fromkeys(models))
    delay = 0
    for attempt in range(3):
        if not pending:
            return
        if attempt:
            time.sleep(max(delay, 8 * attempt))
        delay = 0
        retry = []
        for model in pending:
            url = f"{BASE}/models/{model}:generateContent"
            try:
                response = requests.post(url, params={"key": GEMINI_API_KEY}, json=body, timeout=(15, 100))
            except (requests.Timeout, requests.ConnectionError) as exc:
                print(f"[gemini] {model} attempt {attempt + 1}: {type(exc).__name__}")
                if attempt == 0:
                    retry.append(model)
                continue
            except requests.RequestException as exc:
                print(f"[gemini] {model}: {type(exc).__name__}")
                continue
            if response.status_code in (429, 500, 502, 503, 504):
                print(f"[gemini] {model} attempt {attempt + 1}: HTTP {response.status_code}")
                wait = response.headers.get("Retry-After", "").strip()
                if wait:
                    # Skip long or date-based waits instead of retrying too early.
                    if not wait.isdecimal() or len(wait) > 3 or int(wait) > 60:
                        continue
                    delay = max(delay, int(wait))
                retry.append(model)
            elif response.ok:
                yield model, response
            else:
                print(f"[gemini] {model}: HTTP {response.status_code}")
        pending = retry


def gemini_json(prompt, validator, temperature=0.9, image_parts=()):
    body = {"contents": [{"parts": [{"text": prompt}, *image_parts]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": temperature,
                                 "maxOutputTokens": 8192}}
    models = [MODEL_OVERRIDE] if MODEL_OVERRIDE else discover_models()[:5]
    print("[gemini] models to try:", models)
    for model, r in _responses(models, body):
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

STORY AND PUBLICATION COPY
- Start immediately with a concrete danger, decision, or question about the named deity that this episode answers.
  Make the very first spoken phrase understandable by itself. Ground the opening in the visible first shot.
  Keep the source chronology. Show a cause, a choice, and its consequence; resolve the opening before the final line.
  In a series, resolve the question for this part and only then introduce the next unresolved event.
- Compose for a phone: one unmistakable focal action per frame. Alternate a wide view of the problem with
  a closer view of the deity's response. Keep the key gesture, face and identifying attributes in the middle
  of the portrait; leave the lower quarter quiet for subtitles. Maintain location, costume and screen direction.
- Write an accurate short title naming the deity and the incident in natural {lang}. Write description as two
  concise sentences naming the episode and explaining what the viewer learns. For instagram_hook, write a
  distinct opening question or vivid line in {lang} that the video actually answers. Use natural search terms.
  Give three relevant hashtags about the deity, episode or language. Keep hashtags and calls to action out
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
    return (f"Assigned episode: {episode['title']}. Central deity: {episode['deity']}. "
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
Length: 10 to 13 scenes, 7 to 10 words each, total 80 to 95 words (about 60 seconds when narrated slowly). Hook in the first line.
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
    d = gemini_json(prompt, lambda x: _scenes_ok(x) and cast_matches(x, active["characters"], episode))
    d.update(topic_title=episode["title"], source=episode["source"])
    return _finish(d, active)

# ---------------------------------------------------------------- standalone story
STANDALONE_PROMPT = """Tell one complete {lang} devotional story about the assigned episode.
Category: {category}
{ideas}
Choose a fresh opening angle compared with these previous titles: {recent}

Write 10 to 12 shots unless the supplied storyboard specifies a different count.
Use 60 to 75 spoken words TOTAL. Keep the supplied shot count even for a longer storyboard.
Start with one 3 to 6 word question or action. Put the central problem in the first two shots.
Use your own words. Explain one specific choice or consequence using two concrete details from
this episode. Give the audience an insight that would make no sense attached to another story.
Do not recite a source passage or attach a generic moral.
Make one promise in the opening, then show evidence through action. By shot two, make it
clear what could be lost. Show the obstacle, a surprising choice, and the visible result.
Every 2-3 shots change what the viewer knows. Do not reveal a false mystery or make up dialogue.
Each following image must advance the action. Drop greetings, generic praise, repeated setup and recaps.
Use one short, speakable sentence per shot. Make the turning point visible and explain its consequence.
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

GOVARDHANA_SHOTS = (
    "Storm clouds above Vraj", "Lightning and downpour", "Calves in floodwater",
    "Herder comforts a calf", "Herder asks Krishna for help", "Krishna smiles reassuringly",
    "Krishna walks to the hill", "Krishna lifts Govardhana with one hand",
    "Wide view of the lifted hill", "Krishna invites everyone underneath", "Herder brings cattle inside",
    "People and cattle rest beneath the hill", "Krishna holds the hill through the night",
    "Sunshine returns", "Krishna sets the hill down", "Villagers thank Krishna"
)


# Explicit Telugu openings put the deity and the stakes before the backstory.
TELUGU_OPENINGS = {
    "Hanuman meets Surasa": ("హనుమంతుడు ఒక్కసారిగా ఎందుకు చిన్నవాడయ్యాడు?", "Surasa"),
    "Krishna welcomes Sudama": ("కుచేలుడి మూటలో ఏముంది?", "Kuchela"),
    "Rama lifts the bow at Mithila": ("మిథిలలో శివధనుస్సు ఎలా విరిగింది?", "Mithila"),
    "Matsya guides the boat": ("చిన్న చేపే రాజును కాపాడింది!", "MatsyaAvatar"),
    "Hanuman gives Sita the ring": ("సీతమ్మకు ఆ ఉంగరమే సాక్ష్యం!", "SundaraKanda"),
    "Krishna shows Yashoda the universe": ("కృష్ణుడి నోట్లో యశోద ఏం చూసింది?", "Yashoda"),
    "Shiva receives the Ganga": ("గంగను శివుడు జటల్లో ఎందుకు ఆపాడు?", "Gangavataranam"),
    "Kurma supports Mount Mandara": ("మందర పర్వతం ఎందుకు మునిగింది?", "KurmaAvatar"),
    "Krishna lifts Govardhana": ("కృష్ణుడు కొండనే ఎందుకు ఎత్తాడు?", "Govardhana"),
    "Shiva drinks the poison": ("శివుడు విషాన్ని ఎందుకు తాగాడు?", "Neelakantha"),
    "Vishnu frees Gajendra": ("గజేంద్రుడి మొర విష్ణువుకు ఎలా చేరింది?", "GajendraMoksham"),
    "Hanuman crosses the ocean": ("హనుమంతుడు ఎందుకు ఆగలేదు?", "SundaraKanda"),
    "Varaha raises the earth": ("వరాహస్వామి భూమిని ఎలా కాపాడాడు?", "VarahaAvatar"),
    "Krishna subdues Kaliya": ("కృష్ణుడు విషసర్పంపై నాట్యం ఎందుకు చేశాడు?", "KaliyaMardanam"),
    "Narasimha appears from the pillar": ("నరసింహుడు స్తంభం నుంచే ఎందుకు వచ్చాడు?", "Prahlada"),
    "Vamana asks for three steps": ("వామనుడి మూడో అడుగుకు చోటెక్కడ?", "VamanaAvatar"),
}


def write_standalone(category, episode, recent):
    prompt = STANDALONE_PROMPT.format(lang=L["name"], category=category, recent=_recent(recent), ideas=episode_brief(episode),
                                      category_note=CATEGORY_NOTES.get(category, ""))
    opening = TELUGU_OPENINGS.get(episode["title"]) if LANGUAGE == "te" else None
    repeat = episode.get("appearances", 0) > 0
    if repeat:
        approaches = ("Explain a small but consequential detail from a witness's perspective.",
                      "Trace a single cause and its consequence using a contrast between two images.",
                      "Explain the meaning of an object, place or name through the episode.")
        prompt += "\n" + approaches[(episode["appearances"] - 1) % len(approaches)]
        prompt += " Use a new visual sequence, without adding characters or events."
    if opening and repeat:
        prompt += (f"\nUse a NEW Telugu opening naming {episode['deity']}. Do not repeat this hook: "
                   f"{opening[0]} Focus on a different choice, obstacle or consequence from this episode. "
                   "Keep the source events intact.")
    elif opening:
        prompt += f"\nThe first narration line is exactly: {opening[0]} Begin the answer in scene two. Use a concise Telugu title naming the deity and event."
    reveal = REVEALS.get(episode["title"])
    if reveal:
        scene_number, event = reveal
        prompt += (f"\nBuild devotional awe. Open on a concrete danger or seemingly impossible task. "
                   f"Build tension through visible details. In scene {scene_number} show and narrate: {event}. "
                   "Give that action one short powerful sentence. End on the change it brought. "
                   "No invented dialogue, exaggerated claims, or calls for engagement in the narration.")
    else:
        prompt += "\nTell this as a quiet story of trust and compassion. End with a specific tender image."
    fixed_art = {"Krishna lifts Govardhana": GOVARDHANA_SHOTS, "Hanuman crosses the ocean": (
        "Hanuman faces a vast ocean", "He must find Sita", "He crouches atop Mount Mahendra",
        "He leaps from the peak", "He flies over waves", "His shadow moves over the sea",
        "Mount Mainaka rises and offers rest", "He touches the mountain in gratitude",
        "He continues the mission without resting", "Lanka comes into view",
        "He lands and studies the walls", "At night he shrinks to enter unnoticed"
    ), "Vishnu frees Gajendra": (
        "Gajendra leads the herd to the lotus lake", "The elephant bathes", "A crocodile catches his foot",
        "Gajendra struggles towards shore", "The herd tries to help", "His strength wanes",
        "He raises a lotus in prayer", "Vishnu rides Garuda to the lake", "Gajendra offers the lotus",
        "Vishnu lifts Gajendra", "His discus frees the elephant", "Gajendra bows in gratitude"
    ), "Shiva drinks the poison": (
        "Mount Mandara in the Ocean of Milk", "Devas and asuras churn using Vasuki", "Waves surge around Mandara",
        "Halahala poison rises", "Living beings fear the spreading poison", "The devas seek refuge on Kailasa",
        "Shiva sits with Parvati", "The devas appeal to Shiva", "Shiva resolves to protect creation",
        "Shiva drinks the poison from his palm", "His throat turns blue; explain the name Neelakantha",
        "Creation is safe and the devas give thanks"
    )}.get(episode["title"])
    if repeat:
        fixed_art = None
    if LANGUAGE == "te" and not repeat:
        from illustrated import STORIES
        story = STORIES.get(episode["title"])
        if story:
            shots = story["shots"]
            return _finish({
                **{k:v for k,v in story.items() if k != "shots"},
                "category": category, "topic_title": episode["title"],
                "voice_gender": "male", "instagram_hook": shots[0][0],
                "scenes": [dict(narration=line, image_prompt=shot, characters=cast,
                                art_id=i+1, camera=("zoom_in","zoom_out","pan_right")[i%3])
                           for i,(line,shot,cast) in enumerate(shots)]
            }, {})

    if LANGUAGE == "te" and episode["title"] == "Varaha raises the earth" and not repeat:
        shots = [
            ("భూమిని మోసిన వరాహం ఎంత చిన్నదో తెలుసా?", "Earth reflected in Varaha's eye", ["Varaha"]),
            ("సముద్రంలో భూమి మునిగిపోయింది.", "Earth underwater", []),
            ("భూమిని ఎలా పైకి తేవాలా అని బ్రహ్మ ఆలోచిస్తుండగా...", "Brahma on a lotus", ["Brahma"]),
            ("ఆయన ముక్కు నుంచి ఓ వరాహం బయటకొచ్చింది. బొటనవేలి కొనంత!", "A thumbtip for scale", ["Varaha"]),
            ("చూస్తుండగానే ఏనుగంత పెరిగి గర్జించింది!", "Varaha towers above the clouds", ["Varaha"]),
            ("సముద్రంలోకి దూకి, వాసనతో భూమి జాడ పట్టింది.", "Varaha dives", ["Varaha"]),
            ("తన కోరలపై భూమిని మెల్లగా ఎత్తుకుంది.", "Earth rests on ivory tusks", ["Varaha"]),
            ("మొదట వేలి కొనంత. ఇప్పుడు ఆయన కోరల కొనపై భూమంతా! ఆయనే శ్రీమహావిష్ణువు.", "Varaha emerges with Earth", ["Varaha"]),
        ]
        return _finish({
            "title": "వరాహావతారం | వేలి కొన నుంచి భూమి దాకా",
            "cover_title": "వరాహం ఎంత చిన్నది?", "instagram_hook": shots[0][0],
            "source": "Bhagavata Purana 3.13.17–33", "category": category,
            "topic_title": episode["title"],
            "description": "బ్రహ్మ చూస్తుండగానే బొటనవేలి కొనంత వరాహం ఏనుగంత పెరిగింది. సముద్రపు అడుగున భూమి జాడ ఎలా పట్టిందో భాగవతం చెబుతుంది.",
            "discussion_question": "ఈ కథలో మిమ్మల్ని ఆశ్చర్యపరిచిన విషయం ఏది?",
            "hashtags": ["#Varaha", "#TeluguBhakti", "#Bhagavatam"],
            "characters": {"Varaha": "Indigo divine boar", "Brahma": "Creator on a lotus"},
            "voice_gender": "male",
            "scenes": [dict(narration=line, image_prompt=shot, characters=cast,
                            art_id=i+1, camera=("zoom_in", "zoom_out")[i%2])
                       for i,(line,shot,cast) in enumerate(shots)]
        }, {})

    # Keep this illustrated Telugu episode available during script API outages.
    if LANGUAGE == "te" and episode["title"] == "Hanuman crosses the ocean" and not repeat:
        lines = (
            opening[0],
            "లంకలో సీతమ్మ జాడ వెతకాలి. ఎదురుగా మహాసముద్రం!",
            "మహేంద్ర పర్వతంపై పాదాలు బిగించాడు.",
            "ఒక్క ఊపుతో ఆకాశంలోకి దూసుకెళ్లాడు!",
            "కింద అలలు ఎగసిపడుతున్నాయి.",
            "అలలపై ఆయన నీడ పరుగులు తీసింది.",
            "ఇంతలో, విశ్రాంతి తీసుకోమంటూ సముద్రం నుంచి మైనాకుడు పైకి లేచాడు.",
            "హనుమంతుడు కృతజ్ఞతతో మైనాకుణ్ణి తాకాడు.",
            "ఆ స్పర్శతో ఆతిథ్యాన్ని గౌరవించాడు. రామకార్యం ఆలస్యం కాకుండా ముందుకు సాగాడు.",
            "చివరికి దూరంగా లంకా నగరం కనిపించింది.",
            "తీరానికి చేరి లంక చుట్టూ ఉన్న ప్రాకారాలను గమనించాడు.",
            "సముద్రాన్ని దాటిన మహాకాయుడు, లంకలోకి రహస్యంగా వెళ్లేందుకు చిన్నవాడయ్యాడు!",
        )
        scenes = [{"narration": line, "image_prompt": shot, "characters": ["Hanuman"],
                   "art_id": i + 1, "camera": ("zoom_in", "zoom_out", "pan_right")[i % 3]}
                  for i, (line, shot) in enumerate(zip(lines, fixed_art, strict=True))]
        return _finish({
            "title": "హనుమంతుడి సముద్ర లంఘనం | సుందరకాండ",
            "topic_title": episode["title"], "source": episode["source"], "category": category,
            "cover_title": "హనుమంతుడు ఎందుకు ఆగలేదు?",
            "instagram_hook": "మైనాకుడు ఆహ్వానించినా హనుమంతుడు ఎందుకు ఆగలేదు?",
            "description": "సీతమ్మను వెతుకుతూ లంకకు బయలుదేరిన హనుమంతుడికి సముద్రం మధ్యలో మైనాకుడు ఎదురయ్యాడు. ఆతిథ్యాన్ని గౌరవిస్తూనే హనుమంతుడు తన ప్రయాణం కొనసాగించాడు.",
            "discussion_question": "హనుమంతుడిలో మిమ్మల్ని ఎక్కువగా ఆకట్టుకున్నది బలమా, కార్యదీక్షా?",
            "hashtags": ["#Hanuman", "#SundaraKanda", "#TeluguBhakti"],
            "characters": {"Hanuman": "Hanuman in saffron with a crimson scarf"},
            "voice_gender": "male", "scenes": scenes
        }, {})

    if fixed_art:
        prompt += "\nUse exactly one scene for EACH of these illustrated story beats, IN THIS ORDER (this overrides the general scene count):\n" + "\n".join(fixed_art)
    def valid_story(candidate):
        count = len(fixed_art) if fixed_art else None
        if not _scenes_ok(candidate, count or 10, count or 12, 55, 105):
            return False
        first_line = candidate["scenes"][0]["narration"].strip()
        if repeat and (candidate.get("title") in recent or (opening and first_line == opening[0])):
            return False
        return (len(first_line.split()) <= 8 and bool(candidate.get("title"))
                and cast_matches(candidate, candidate.get("characters"), episode))

    d = gemini_json(prompt, valid_story)
    if opening:
        if not repeat:
            d["scenes"][0]["narration"] = opening[0]
        d["hashtags"] = ["#" + episode["deity"], "#" + opening[1], "#TeluguBhakti"]
    if fixed_art:
        for i, scene in enumerate(d["scenes"], 1):
            scene["art_id"] = i
    if not fixed_art:
        for scene in d["scenes"]:
            scene.pop("art_id", None)
    d.update(category=category, topic_title=episode["title"], source=episode["source"])
    return _finish(d, {"mood": "devotional"})
