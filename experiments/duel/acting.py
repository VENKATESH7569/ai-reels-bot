"""Actor dispatch only, no narration or publisher imports."""
import os,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import voice
from experiments.duel.write import compose

def perform(item):
    i,line=item
    who,actor,tone=[("Karna","Charon","Deep weathered baritone, fierce, restrained pride"),("Arjuna","Achird","Younger, direct, contained grief under a steely resolve")][i%2]
    os.environ["GEMINI_NARRATOR"]=actor
    voice.DIRECTION["duel"]=(f"Native Telugu actor playing {who} opposite his rival on the battlefield.",tone+". Speak directly to him in conversational Telugu. No introduction. No narrator cadence. Perform only the line.")
    voice.TTS_MODELS=["gemini-3.1-flash-tts-preview","gemini-2.5-flash-preview-tts"]
    if not voice.gemini_tts(line,"duel","male",f"takes/{i}.wav"):
        raise RuntimeError(f"Voice unavailable for turn {i}")

if __name__=="__main__":
    lines=compose()
    assert len(lines)==6 and "అభిమన్యు" in lines[1] and "బాణ" in lines[-1]
    out=Path("takes")
    out.mkdir(exist_ok=True)
    (out/"lines.json").write_text(json.dumps(lines,ensure_ascii=False),encoding="utf8")
    saved=Path("recovery/takes")
    jobs=[]
    for i,line in enumerate(lines):
        old=saved/f"{i}.wav"
        if old.exists() and json.loads((saved/"lines.json").read_text(encoding="utf8"))[i]==line and .25*len(line.split())<=voice.duration(str(old))<=1.8*len(line.split()):
            (out/old.name).write_bytes(old.read_bytes())
        else:
            jobs.append((i,line))
    with ProcessPoolExecutor(2) as p:
        list(p.map(perform,jobs))

