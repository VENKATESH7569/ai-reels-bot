"""Narration. Primary: Google Gemini TTS (human-like, takes acting directions, free tier).
Backup: Microsoft Edge neural voices. One Gemini call per video keeps the performance consistent;
the audio is then cut into scenes at the natural pauses."""
from devotional import REVEALS
import asyncio, base64, re, subprocess, time, wave
import requests, edge_tts
from config import *
import gemini_pool
from textutil import clean_text

BASE = "https://generativelanguage.googleapis.com/v1beta"
TTS_MODELS = [m for m in (GEMINI_TTS_MODEL, "gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts",
                          "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts") if m]
VOICES = {("horror", "male"): "Algenib", ("horror", "female"): "Enceladus",
          ("devotional", "male"): "Achird", ("devotional", "female"): "Aoede",
          ("warm", "male"): "Achird", ("warm", "female"): "Kore"}
DIRECTION = {
    "horror": ("A seasoned Telugu village storyteller narrating a terrifying ghost story late at night.",
               "Low, slow, hushed and ominous. Natural breathing, long dramatic pauses, a trembling whisper at the scary moments, "
               "sudden intensity at the twist. Never rushed, never robotic."),
    "devotional": ("A native Telugu storyteller speaking closely to one listener in a quiet room.",
                   "Use everyday spoken Telugu rhythm. Let phrases flow together. No chanting, announcer cadence, "
                   "or artificial deepening. Give each sentence its own melody. Begin with curiosity, lean into "
                   "the pivotal action, then finish with quiet warmth. Ask the first question directly as if sharing a secret. Emphasize the contrasting words. Leave a short natural breath between scenes and a tiny pause before the turning point."),
    "warm": ("A friendly, expressive Telugu storyteller talking to a close friend.",
             "Natural conversational rhythm, warmth and curiosity, genuine emotion, small smiles in the voice. Never robotic."),
}

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f"{cmd[0]} failed:\n{p.stderr[-1200:]}")
    return p.stderr

def duration(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).strip())

def narration_text(scenes):
    parts = []
    for s in scenes:
        t = clean_text(s["narration"].strip())
        if t and t[-1] not in ".!?…।":
            t += "."
        parts.append(t)
    return "\n".join(parts)

def narrator(mood, gender):
    # Script generators can change gender between stories. Keep one channel voice.
    if LANGUAGE == "te" and (mood == "devotional" or env("EPIC_CUT")=="1"):
        return "Achird"
    return env("GEMINI_NARRATOR") or VOICES.get((mood, gender), "Charon")


# ------------------------------------------------------------------ Gemini TTS
def gemini_tts(text, mood, gender, out_wav, reveal=None, target=None):
    if not GEMINI_API_KEY:
        return False
    voice = narrator(mood, gender)
    profile, notes = DIRECTION.get(mood, DIRECTION["warm"])
    if reveal:
        notes += (f" Build quiet tension. Pause briefly just before this moment: {reveal[1]}. "
                  "Deliver that line with power and awe, without shouting. Soften at the end.")
    if target:
        notes += (f" Finish the transcript in about {target:.1f} seconds at a lively conversational pace."
                  " Read only the transcript. Use a quick breath at line breaks and no long pauses.")
        text = re.sub(r"\.{3,}|…+", ",", text)
    prompt = (f"# AUDIO PROFILE\n{profile}\n\n## DIRECTOR'S NOTES\n{notes}\nLanguage: {L['name']}, "
              f"native, authentic and natural pronunciation.\n\n## TRANSCRIPT\n{text}")
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    words = max(len(text.split()), 1)
    deadline = time.monotonic()+150
    limited=0
    models = list(dict.fromkeys(TTS_MODELS))
    if target:
        models.sort(key=lambda m: (m != GEMINI_TTS_MODEL, "2.5" not in m, "3.1" not in m))
    for model in models:
        for attempt in range(2):
            if time.monotonic() >= deadline:
                return False
            try:
                r = gemini_pool.generate(f"{BASE}/models/{model}:generateContent", GEMINI_API_KEY,
                                         body, 100, deadline)
            except requests.exceptions.RequestException as e:
                print(f"[tts] {model}: {type(e).__name__}"); break
            if r.status_code == 429:
                limited+=1
                print(f"[tts] {model}: rate limited")
                if limited>=2:
                    return False
                break  # Try a different voice model once, never loop on the same quota.
            if not r.ok:
                print(f"[tts] {model}: HTTP {r.status_code}"); break
            try:
                part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
                pcm = base64.b64decode(part["data"])
                m = re.search(r"rate=(\d+)", part.get("mimeType", ""))
                rate = int(m.group(1)) if m else 24000
                with wave.open(out_wav, "wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)
                d = duration(out_wav)
                if target and not 0.85 * target <= d <= 1.16 * target:
                    print(f"[tts] {model}: {d:.1f}s outside target for {target:.1f}s passage")
                    break
                if not 0.25 * words <= d <= 1.8 * words:      # model read the directions aloud or failed
                    print(f"[tts] {model}: odd length {d:.1f}s for {words} words, rejecting"); break
                print(f"[tts] using Gemini voice {voice} ({model}), {d:.1f}s")
                return True
            except Exception as e:
                print(f"[tts] {model}: bad response: {e}"); break
    return False

# ------------------------------------------------------------------ cut into scenes at natural pauses
def split_by_scenes(wav, scenes, outdir):
    total = duration(wav)
    err = subprocess.run(["ffmpeg", "-i", wav, "-af", "silencedetect=noise=-32dB:d=0.18", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    mids = [(a + b) / 2 for a, b in zip(starts, ends)]
    weights = [max(len(s["narration"].replace(" ", "")), 1) for s in scenes]
    acc, expected = 0, []
    for w in weights[:-1]:
        acc += w; expected.append(total * acc / sum(weights))
    # Consider all nearby pauses together. Greedy cuts can strand the last line.
    states={0.0:(0.0,[0.0])}
    for e in expected:
        choices={}
        for m in mids:
            if abs(m-e)>1.75 or total-m<0.7:
                continue
            prev=[(cost+(m-e)**2,path+[m]) for last,(cost,path) in states.items() if m-last>=0.85]
            if prev:
                choices[m]=min(prev)
        if not choices:
            return None
        states=choices
    bounds=min(states.values())[1]+[total]
    paths = []
    for i in range(len(scenes)):
        p = f"{outdir}/a_{i}.wav"
        run(["ffmpeg", "-y", "-i", wav, "-ss", f"{bounds[i]:.3f}", "-to", f"{bounds[i + 1]:.3f}",
             "-ar", "44100", "-ac", "2", p])
        paths.append(p)
    return paths

def voice_fx(src, dst, mood):
    fx = {"horror": "highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=90,aecho=0.85:0.5:50|110:0.14|0.08",
          "devotional": "highpass=f=65,acompressor=threshold=-18dB:ratio=1.6:attack=18:release=160",
          "warm": "highpass=f=60,acompressor=threshold=-20dB:ratio=2:attack=8:release=100"}[mood if mood in ("horror", "devotional") else "warm"]
    run(["ffmpeg", "-y", "-i", src, "-af", fx, "-ar", "44100", "-ac", "2", dst])

# ------------------------------------------------------------------ Edge fallback (per scene)
EDGE = {"male": {"horror": ("-10%", "-8Hz"), "devotional": ("+2%", "-4Hz"), "warm": ("-2%", "+0Hz")},
        "female": {"horror": ("-8%", "-2Hz"), "devotional": ("+2%", "+0Hz"), "warm": ("+0%", "+0Hz")}}

def edge_tts_scene(text, path, mood, gender):
    voice = VOICE_OVERRIDE or L["voices"][gender]
    rate, pitch = EDGE[gender].get(mood, EDGE[gender]["warm"])
    async def go(p):
        await edge_tts.Communicate(text, voice, rate=rate, pitch=p).save(path)
    try:
        asyncio.run(go(pitch))
    except Exception as e:
        print("[tts] edge retry without pitch:", e)
        asyncio.run(go("+0Hz"))

def make_voice(script, outdir):
    """Returns one audio file per scene."""
    scenes, mood = script["scenes"], script.get("mood", "warm")
    gender = script.get("voice_gender") if script.get("voice_gender") in ("male", "female") else "male"
    def perform():
        whole=f"{outdir}/voice_full.wav"
        target = 79 if mood=="devotional" and LANGUAGE=="te" and 10 <= len(scenes) <= 12 else None
        ok = gemini_tts(narration_text(scenes),mood,gender,whole,REVEALS.get(script.get("topic_title")),target=target)
        if not ok and not target:
            return None
        # Find breaths in the clean take before compression changes the noise floor.
        parts=split_by_scenes(whole,scenes,outdir) if ok else None
        if not parts:
            print("[tts] retrying in short connected passages")
            parts=[]
            for i in range(0,len(scenes),3):
                group=scenes[i:i+3]
                folder=f"{outdir}/take_{i}"
                os.makedirs(folder,exist_ok=True)
                take=folder+"/voice.wav"
                budget = target * speech_weight(group) / speech_weight(scenes) if target else None
                if not gemini_tts(narration_text(group),mood,gender,take,target=budget):
                    return None
                clips=split_by_scenes(take,group,folder)
                if not clips and target and len(group)>1:
                    # Re-record only a passage without safe cuts. Never split inside words.
                    clips=[]
                    for j, scene in enumerate(group):
                        path=f"{folder}/line_{j}.wav"
                        seconds=target*speech_weight([scene])/speech_weight(scenes)
                        if not gemini_tts(narration_text([scene]),mood,gender,path,target=seconds):
                            return None
                        clips.append(path)
                if not clips:
                    return None
                parts.extend(clips)
        return parts

    parts=perform()
    if parts:
        paths=[]
        for i,raw in enumerate(parts):
            out=f"{outdir}/clean_{i}.wav"
            voice_fx(raw,out,mood)
            paths.append(out)
        script["narrator"]=narrator(mood, gender)
        return paths
    if LANGUAGE=="te" and (mood=="devotional" or env("EPIC_CUT")=="1"):
        raise RuntimeError("Natural Telugu narration unavailable or mistimed. Retry before publishing.")
    script["narrator"]=VOICE_OVERRIDE or L["voices"][gender]
    print("[tts] falling back to Edge voices")
    paths = []
    for i, s in enumerate(scenes):
        raw, out = f"{outdir}/raw_{i}.mp3", f"{outdir}/a_{i}.wav"
        edge_tts_scene(s["narration"], raw, mood, gender)
        voice_fx(raw, out, mood)
        paths.append(out)
    return paths


def speech_weight(scenes):
    return sum(max(1,len(re.sub(r"[\s.…!?]+","",s["narration"]))) for s in scenes)
