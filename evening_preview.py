import json, pathlib
import discovery, scriptgen, video, publication, episode_library
rows=json.loads(pathlib.Path("posted.json").read_text())
original,=[r for r in rows if r.get("slot_tag")=="reels-slots/2026-12-24-evening"]
assert original["episode_id"]=="v6.1" and str(original["run_id"])=="51455303381"
history=[r for r in rows if r is not original]
episode=dict(title=original["topic"], deity="Rama", source=original["source"], episode_id="v6.1", appearances=0,
    beats="Hanuman has found Sita. Rama weighs the extraordinary ocean crossing and service against what he can give in exile. Rama embraces Hanuman as his gift. The army must still cross. Open with the contrast between crossing the sea and the reward Rama can offer. Make the embrace the emotional climax. Show Rama and Hanuman embracing. Never imply Sita is already rescued. Use short natural Telugu.")
try:
    episode=episode_library.grounded(episode)
except (episode_library.requests.RequestException,ValueError):
    print("Using the verified Yuddha Kanda 1 outline.")
s=scriptgen.write_standalone("mythology",episode,[r.get("title","") for r in rows[-25:]])
s.update(episode_id="v6.1",central_deity="Rama",language="te")
s["display_title"]=discovery.title_for(s,"te")
publication.check(s,history)
out=pathlib.Path(video.build_video(s))
publication.check(s,history,rendered=True)
assert s["narrator"]=="Achird"
(out.parent/"script.json").write_text(json.dumps(s,ensure_ascii=False))
