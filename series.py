"""Series planner + state (series.json). Decides what the next video is: a part of a running
series, a standalone video (breather after a finished series) or the start of a new series."""
import json, random, time
from config import *

STATE = "series.json"

def load():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except Exception:
        return {"active": None, "history": [], "standalone_left": 0, "recent_categories": []}

def save(state):
    json.dump(state, open(STATE, "w", encoding="utf-8"), indent=1, ensure_ascii=False)

def pick_category(state, avoid=None):
    cats, w = list(CATEGORY_WEIGHTS), list(CATEGORY_WEIGHTS.values())
    if avoid in cats and len(cats) > 1:
        i = cats.index(avoid); cats.pop(i); w.pop(i)
    return random.choices(cats, weights=w)[0]

def _last_series_category(state):
    h = state.get("history") or []
    return h[-1]["category"] if h else None

def decide(state):
    if not SERIES_ENABLED:                              # every video is one complete story
        recent = state.get("recent_categories") or []
        cat = FIRST_CATEGORY if not recent else pick_category(state, avoid=recent[-1])
        return {"kind": "standalone", "category": cat}
    act = state.get("active")
    if act and act["next_part"] <= act["total_parts"]:
        return {"kind": "series_part"}
    if state.get("standalone_left", 0) > 0:
        return {"kind": "standalone", "category": pick_category(state)}
    never_posted = not state.get("history") and not act
    if never_posted:                                   # first ever story: a god story series
        return {"kind": "new_series", "category": FIRST_CATEGORY}
    if random.random() < 0.15:                         # sometimes a short breather before the next series
        state["standalone_left"] = 2
        return {"kind": "standalone", "category": pick_category(state)}
    return {"kind": "new_series", "category": pick_category(state, avoid=_last_series_category(state))}

def after_post(state, plan, script):
    """Call only after a successful upload."""
    cat = script.get("category") or plan.get("category")
    state.setdefault("recent_categories", []).append(cat)
    state["recent_categories"] = state["recent_categories"][-10:]
    if plan["kind"] == "standalone":
        state["standalone_left"] = max(0, state.get("standalone_left", 0) - 1)
        return
    act = state["active"]
    act.setdefault("parts_done", []).append({"part": act["next_part"], "title": script.get("title"),
                                             "summary": script.get("summary", ""), "time": int(time.time())})
    act["next_part"] += 1
    if act["next_part"] > act["total_parts"]:          # series finished -> 2-3 days of standalone videos
        state.setdefault("history", []).append({"title": act["series_title"], "category": act["category"],
                                                "parts": act["total_parts"], "finished": int(time.time())})
        state["active"] = None
        state["standalone_left"] = random.randint(*COOLDOWN_VIDEOS)
