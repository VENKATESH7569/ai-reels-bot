"""Cloudflare Workers AI backup for structured text and visual review."""
import json
import re
import requests
from config import CF_ACCOUNT_ID, CF_API_TOKEN

MODEL = "@cf/google/gemma-4-26b-a4b-it"


def decode(raw):
    if isinstance(raw,dict):
        return raw
    raw=re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
    start=raw.find("{")
    if start < 0:
        raise ValueError("No object in reply")
    result, end=json.JSONDecoder().raw_decode(raw[start:])
    if "{" in raw[start+end:]:
        raise ValueError("Ambiguous multiple replies")
    return result


exhausted = False


def generate(prompt, validator, temperature=0.9, image_parts=()):
    global exhausted
    if exhausted:
        raise RuntimeError("Workers AI daily allocation unavailable")
    if not CF_ACCOUNT_ID or not CF_API_TOKEN:
        raise RuntimeError("Workers AI backup is not configured")
    content = [{"type":"text","text":prompt+"\nOutput only a JSON object."}]
    for part in image_parts:
        if "text" in part:
            content.append({"type":"text","text":part["text"]})
        else:
            image = part["inlineData"]
            url = "data:"+image["mimeType"]+";base64,"+image["data"]
            content.append({"type":"image_url","image_url":{"url":url}})
    body = {"messages":[{"role":"user","content":content if image_parts else content[0]["text"]}],
            "max_tokens":512 if image_parts else 4096,"temperature":temperature}
    models = [MODEL,MODEL] if image_parts else [MODEL,"@cf/meta/llama-3.3-70b-instruct-fp8-fast",MODEL]
    for attempt,model in enumerate(models):
        print("[backup] requesting",model)
        if model == MODEL:
            body["chat_template_kwargs"]={"enable_thinking":False}
        else:
            body.pop("chat_template_kwargs",None)
        if attempt == 0:
            body["response_format"]={"type":"json_object"}
        else:
            body.pop("response_format",None)
        try:
            r = requests.post(f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/{model}",
                              headers={"Authorization":"Bearer "+CF_API_TOKEN},json=body,timeout=(10,75 if image_parts else 135))
            if not r.ok:
                print("[backup] Workers AI HTTP",r.status_code)
                if r.status_code==429:
                    try:
                        errors = r.json().get("errors",[])
                        daily = any(any(key in str(e.get("message","")).lower() for key in ("daily","neurons","free tier")) for e in errors)
                        exhausted = daily
                        print("[backup] daily allocation exhausted" if daily else "[backup] throttled", [int(e.get("code",0)) for e in errors])
                    except (TypeError,ValueError,AttributeError):
                        pass
                if r.status_code in (401,403,429):
                    break
                continue
            result = r.json()["result"]
            raw = result.get("response") or result["choices"][0]["message"]["content"]
            print("[backup] reply length",len(raw or ""), "finish", (result.get("choices") or [{}])[0].get("finish_reason","unknown"))
            obj = decode(raw)
            if isinstance(obj,dict) and validator(obj):
                print("[backup] validated",model)
                return obj
            print("[backup] output failed validation")
        except (requests.RequestException,ValueError,KeyError,TypeError,IndexError,AttributeError) as exc:
            print("[backup]", type(exc).__name__)
    raise RuntimeError("Workers AI failed or returned invalid output")


if __name__ == "__main__":
    import base64
    import glob
    from pathlib import Path
    generate('Return {"ok":true}',lambda data:data.get("ok") is True,0)
    encoded = base64.b64encode(Path(sorted(glob.glob("assets/hanuman/*.jpg"))[0]).read_bytes()).decode()
    generate('Identify the subject of the picture in JSON with key subject.',
             lambda data:bool(data.get("subject")),0,
             [{"inlineData":{"mimeType":"image/jpeg","data":encoded}}])
