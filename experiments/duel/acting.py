"""A stand-alone screen test. No publisher imports or credentials."""
import os, json, re
from pathlib import Path
import scriptgen, voice

def valid(d):
    a=d.get("turns",[]) if isinstance(d,dict) else []
    return isinstance(a,list) and len(a)==6 and all(isinstance(s,str) and re.fullmatch(r"[ఀ-౿ .,!?…।]+",s) and 4<=len(s.split())<=11 for s in a)

def record():
    out=Path("takes")
    out.mkdir(exist_ok=True)
    prompt="""Write a new, fictional Telugu anime dialogue for a Mahabharata duel. Only two warriors speak to each other in first and second person on Kurukshetra before the archers exchange arrows. No narrator or exposition. Six alternating lines: Karna, Arjuna, Karna, Arjuna, Karna, Arjuna. Karna hears a quiver in Arjuna's bowstring. Arjuna mentions his son Abhimanyu and asks a pointed question. Karna's confidence falters for a breath. Answer each previous line directly. Resolve with a terse challenge, then arrows collide. Start with a cutting question. Respect the epic, no claim they know they are brothers. Make the language idiomatic modern spoken Telugu, not a translation, no English, no quotation marks, no character labels, no stage directions. Each line MUST be 5 to 9 space-separated words. Output a JSON object with turns, a list of six Telugu strings."""
    lines=scriptgen.gemini_json(prompt,valid)["turns"]
    (out/"lines.json").write_text(json.dumps(lines,ensure_ascii=False),encoding="utf8")
    for i,line in enumerate(lines):
        who,actor,tone=[("Karna","Charon","Deep weathered baritone, fierce, restrained pride"),("Arjuna","Achird","Younger, direct, contained grief under a steely resolve")][i%2]
        os.environ["GEMINI_NARRATOR"]=actor
        voice.DIRECTION["duel"]=(f"Native Telugu actor playing {who} opposite his rival on the battlefield.",tone+". Speak directly to him in conversational Telugu. No introduction. No narrator cadence. Perform only the line.")
        if not voice.gemini_tts(line,"duel","male",str(out/f"{i}.wav")):
            raise RuntimeError(f"Voice unavailable for turn {i}")
if __name__=="__main__":
    record()

