import json, os, sys, time
from config import *
import trends, scriptgen, video, uploaders

POSTED = "posted.json"

def load():
    try: return json.load(open(POSTED))
    except Exception: return []

def main():
    if not GEMINI_API_KEY:
        sys.exit("GEMINI_API_KEY missing")
    posted = load()
    cands = trends.collect({p["topic"].lower() for p in posted})
    if not cands:
        sys.exit("no fresh trending topics found")
    script = scriptgen.generate(cands)
    print("[script]", script["title"])
    path = video.build_video(script)
    if DRY_RUN:
        print("DRY_RUN=1: skipping upload"); return
    done = []
    if YT_REFRESH_TOKEN:
        try: uploaders.upload_youtube(path, script); done.append("youtube")
        except Exception as e: print("[youtube] FAILED:", e)
    if IG_ACCESS_TOKEN and IG_USER_ID:
        try: uploaders.upload_instagram(path, script); done.append("instagram")
        except Exception as e: print("[instagram] FAILED:", e)
    if done:
        posted.append({"topic": script.get("topic_title", script["title"]), "title": script["title"],
                       "platforms": done, "time": int(time.time())})
        json.dump(posted[-300:], open(POSTED, "w"), indent=1)
    else:
        sys.exit("nothing was uploaded")

if __name__ == "__main__":
    main()
