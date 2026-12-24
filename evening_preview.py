import json, pathlib
import discovery, scriptgen, video, publication, episode_library
rows=json.loads(pathlib.Path("posted.json").read_text())
original,=[r for r in rows if r.get("slot_tag")=="reels-slots/2026-12-24-evening"]
assert original["episode_id"]=="v6.1" and str(original["run_id"])=="51455303381"
history=[r for r in rows if r is not original]
episode=dict(title=original["topic"], deity="Rama", source=original["source"], episode_id="v6.1", appearances=0,
    beats="Hanuman has found Sita. Rama weighs the extraordinary ocean crossing and service against what he can give in exile. Rama embraces Hanuman as his gift. The army must still cross. Open with the contrast between crossing the sea and the reward Rama can offer. Make the embrace the emotional climax. Show Rama and Hanuman embracing. Never imply Sita is already rescued. Use short natural Telugu.")
lines=[x.split("|") for x in pathlib.Path("rama_preview.txt").read_text().splitlines()]
cast={"Rama":"forest exile, blue skin and topknot","Hanuman":"devoted vanara","Lakshmana":"young prince"}
scenes=[dict(narration=n,image_prompt=a,characters=[k for k in cast if k in a]) for n,a in lines]
assert scriptgen._scenes_ok({"scenes":scenes},10,12,115,155)
assert scriptgen.concise_opening(scenes)
s=scriptgen._finish(dict(title="సముద్రం దాటిన హనుమంతుడికి రాముడిచ్చిన బహుమతి ఏమిటి?",topic_title=episode["title"],source=episode["source"],category="mythology",cover_title="రాముడిచ్చిన బహుమతి",description="సీతమ్మ జాడ తెచ్చిన హనుమంతుడికి శ్రీరాముడు ఇచ్చిన అపురూపమైన కానుక. వాల్మీకి రామాయణం, యుద్ధకాండ మొదటి సర్గ.",instagram_hook=lines[0][0],discussion_question="రాముడి ఆలింగనం మీకేం గుర్తుచేస్తుంది?",hashtags=["Hanuman","SriRama","TeluguRamayanam"],summary=episode["beats"],characters=cast,scenes=scenes),{})
assert scriptgen.cast_matches(s,cast,episode)
s.update(episode_id="v6.1",central_deity="Rama",language="te")
s["display_title"]=discovery.title_for(s,"te")
publication.check(s,history)
out=pathlib.Path(video.build_video(s))
publication.check(s,history,rendered=True)
assert s["narrator"]=="Achird"
(out.parent/"script.json").write_text(json.dumps(s,ensure_ascii=False))
