"""Last-resort inference on the ephemeral GitHub-hosted Linux runner."""
import json
import os
import re
import subprocess
import time
from functools import lru_cache
import requests

MODEL="gemma3:4b"
URL="http://127.0.0.1:11434/api"


@lru_cache(maxsize=1)
def start():
    if os.getenv("GITHUB_ACTIONS")!="true" or os.getenv("RUNNER_ENVIRONMENT")!="github-hosted":
        raise RuntimeError("Local fallback requires the hosted runner")
    subprocess.run(["docker","run","-d","--rm","--name","reel-review",
                    "-p","127.0.0.1:11434:11434","ollama/ollama"],check=True,timeout=240)
    for _ in range(25):
        try:
            if requests.get(URL+"/tags",timeout=2).ok:
                break
        except requests.RequestException:
            pass
        time.sleep(1)
    subprocess.run(["docker","exec","reel-review","ollama","pull",MODEL],
                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True,timeout=350)


def ask(text, schema, temperature, image=None):
    message={"role":"user","content":text}
    if image:
        message["images"]=[image]
    body={"model":MODEL,"messages":[message],"stream":False,"format":schema,
          "options":{"temperature":temperature,"num_ctx":6144,"num_predict":96 if image else 3200}}
    response=requests.post(URL+"/chat",json=body,timeout=(5,140 if image else 520))
    response.raise_for_status()
    return json.loads(response.json()["message"]["content"])


def story(prompt, validator, temperature):
    """Constrain the runner's output shape, then retry once with length feedback."""
    start()
    text = {"type":"string"}
    scene = {"type":"object", "properties":{"narration":text, "image_prompt":text},
             "required":["narration","image_prompt"], "additionalProperties":False}
    deity = re.search(r"Central deity: ([^.]+)\.", prompt)
    cast = {"type":"object","additionalProperties":text}
    if deity:
        cast.update(properties={deity[1]:text}, required=[deity[1]])
    fields = {"title":text, "cover_title":text, "description":text,
              "characters":cast,
              "scenes":{"type":"array","items":scene,"minItems":10,"maxItems":10}}
    schema = {"type":"object","properties":fields,"required":list(fields),"additionalProperties":False}
    feedback = ""
    for temp in (temperature, 0.35):
        try:
            candidate = ask(prompt+feedback, schema, temp)
            if isinstance(candidate,dict) and validator(candidate):
                return candidate
            count = sum(len(s["narration"].split()) for s in candidate["scenes"])
            print("[runner] rejected story, word count",count)
            feedback = (f"\nPrevious story rejected ({count} words). Rewrite with 130 words. "
                        "Use the exact central deity as an English cast key and in the image prompts. "
                        "Keep the first narration under six words and use the requested language in every shot.")
        except (ValueError, KeyError, TypeError, AttributeError, requests.RequestException) as exc:
            print("[runner] story unavailable",type(exc).__name__)
    raise RuntimeError("Runner model output failed validation for story")


def generate(prompt, validator, temperature=0.5, image_parts=()):
    start()
    print("[runner] using",MODEL)
    if image_parts:
        accepted=[]
        for i in range(0,len(image_parts),2):
            desc=image_parts[i]["text"]
            number=int(re.match(r"Scene (\d+):",desc).group(1))
            keys=("action","cast","composition")
            schema={"type":"object","required":["visible",*keys],"properties":{
                "visible":{"type":"string"},**{key:{"type":"boolean"} for key in keys}}}
            result=ask("First describe the visible pose and subjects in under 12 words in visible. "
                       "action: is the exact narrated action happening in the correct setting? A static portrait cannot depict motion. "
                       "cast: are all required characters, ages, deity forms and attributes correct? "
                       "composition: are heads and bodies intact, no unintended duplicates, no lettering or blank areas? "
                       "If uncertain, return false. Expected: "+desc,schema,0,image_parts[i+1]["inlineData"]["data"])
            if result.get("visible") and all(result.get(key) is True for key in keys):
                accepted.append(number)
        data={"approved":accepted}
    else:
        data=ask(prompt+"\nReturn one JSON object only.","json",temperature)
    if not isinstance(data,dict) or not validator(data):
        raise RuntimeError("Runner model output failed validation")
    return data
