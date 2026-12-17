"""Separate IST slots share one Workers AI allocation until 00:00 UTC."""
from pathlib import Path
from datetime import datetime,timezone
import json,os

def state():
    path=Path("render-progress/workers-budget.json") if os.getenv("STAGE_RELEASE")=="1" else None
    today=str(datetime.now(timezone.utc).date())
    if path and path.is_file():
        saved=json.loads(path.read_text(encoding="utf8"))
        if saved.get("day")==today:
            return path,saved
    return path,dict(day=today,calls=0,exhausted=False)

def reserve():
    path,s=state()
    if s["exhausted"] or s["calls"]>=12:
        return False
    s["calls"]+=1
    if path:
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(s),encoding="utf8")
    return True

def quota_response(response):
    try:
        codes=[item.get("code") for item in response.json().get("errors",[]) if isinstance(item,dict)]
    except (ValueError,AttributeError,TypeError):
        codes=[]
    print("[images] Workers error codes", [str(c) for c in codes if str(c).isdigit()])
    if 4006 in codes or "4006" in codes:
        path,s=state()
        s["exhausted"]=True
        if path:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(json.dumps(s),encoding="utf8")
        print("[images] Workers AI daily allocation exhausted (4006). Local fallback until 05:30 IST.")
        return True
    if response.status_code==429: print("[images] Workers AI temporarily throttled. Falling back for this attempt.")
    return False
