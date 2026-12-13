import json, sys, time
from config import *
import trends, scriptgen, series, video, uploaders

POSTED = "posted.json"

def load_posted():
    try: return json.load(open(POSTED, encoding="utf-8"))
    except Exception: return []

def main():
    if not GEMINI_API_KEY:
        sys.exit("GEMINI_API_KEY missing")
    posted = load_posted()
    recent = [p.get("title", "") for p in posted[-25:]]
    state = series.load()
    plan = series.decide(state)
    if MODE == "standalone" and plan["kind"] != "standalone":      # manual override from the Run workflow form
        plan = {"kind": "standalone", "category": series.pick_category(state)}
    print(f"[main] plan={plan} language={LANGUAGE} standalone_left={state.get('standalone_left', 0)}")

    n = 1
    if plan["kind"] == "series_part":
        act = state["active"]; n = act["next_part"]
        script = scriptgen.write_part(act, n, recent)
    elif plan["kind"] == "new_series":
        act = scriptgen.plan_series(plan["category"], trends.research(plan["category"]), recent)
        state["active"] = act
        print(f"[main] NEW SERIES: {act['series_title']} ({act['total_parts']} parts, {act['category']})")
        script = scriptgen.write_part(act, 1, recent)
    else:
        script = scriptgen.write_standalone(plan["category"], trends.research(plan["category"]), recent)

    if plan["kind"] != "standalone":
        act = state["active"]
        script.update(style=act["style"], characters=act["characters"], mood=act["mood"],
                      voice_gender=act["voice_gender"], seed=act["seed"], category=act["category"])
        script["badge"] = {"title": act["series_title"], "part": n, "total": act["total_parts"]}
        script["display_title"] = f"{act['series_title']} - {PART_WORD} {n}/{act['total_parts']} | {script['title']}"
        tags = list(dict.fromkeys(act.get("hashtags", []) + script.get("hashtags", [])))
        script["hashtags"] = tags
        script["series_line"] = f"{act['series_title']} - {PART_WORD} {n}/{act['total_parts']}"
    else:
        script["display_title"] = script["title"]
    print("[script]", script["display_title"], "| mood:", script["mood"], "| scenes:", len(script["scenes"]))

    path = video.build_video(script)
    with open(os.path.join(os.path.dirname(path), "script.json"), "w", encoding="utf-8") as f:
        json.dump(script, f, ensure_ascii=False)
    if DRY_RUN:
        print("DRY_RUN=1: skipping upload and state update"); return
    done = []
    if YT_REFRESH_TOKEN:
        try: uploaders.upload_youtube(path, script); done.append("youtube")
        except Exception as e: print("[youtube] FAILED:", e)
    if IG_DIRECT_TOKEN or (IG_ACCESS_TOKEN and IG_USER_ID):
        try: uploaders.upload_instagram(path, script); done.append("instagram")
        except Exception as e: print("[instagram] FAILED:", e)
    if not done:
        sys.exit("nothing was uploaded")
    series.after_post(state, plan, script)
    series.save(state)
    posted.append({"topic": script.get("topic_title") or script["display_title"], "title": script["display_title"],
                   "kind": plan["kind"], "category": script.get("category"), "platforms": done, "time": int(time.time())})
    json.dump(posted[-300:], open(POSTED, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" or os.environ.get("PUBLISH_SLOT"):
        missing = {"youtube", "instagram"} - set(done)
        if missing:
            sys.exit("Scheduled upload incomplete. Missing: " + ", ".join(sorted(missing)))

if __name__ == "__main__":
    main()
