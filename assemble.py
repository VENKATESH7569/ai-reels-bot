"""Render the operator's reviewed selection from two project artwork runs."""
from pathlib import Path
import os
import re
import json
import publication
import images


def selected(names):
    paths=[]
    for name in names:
        if re.fullmatch(r"[0-9]{2}-[0-2]", name):
            file = Path("options")/(name+".jpg")
        elif re.fullmatch(r"(?:main)?[0-9]{1,2}",name):
            file, = Path("saved").glob("*/"+name+".jpg")
        else:
            raise ValueError("Invalid scene identifier")
        if not images.usable(file):
            raise ValueError("Unusable scene "+name)
        paths.append(str(file))
    if len(set(publication.frames(paths)))!=len(names):
        raise ValueError("Duplicate frames")
    return paths


if __name__=="__main__":
    saved=json.loads(Path("saved/story.json").read_text(encoding="utf8"))
    script=saved["story"]
    script["display_title"]=script["title"]
    script["review_slot"]=saved["identity"][0]
    picks=os.environ["PICKS"].split(",")
    script["review_frames"]=picks
    history=json.loads(Path("posted.json").read_text(encoding="utf8"))
    if os.getenv("BENCHMARK")!="true" and any(p.startswith("main") for p in picks):
        import discovery
        _,language,episode=saved["identity"][:3]
        os.environ.update(EPIC_CUT="1", REQUIRE_MOTION_CLIPS="1", SHADOW_THEATRE="0", LANGUAGE=language)
        script.update(language=language,episode_id=episode["episode_id"],central_deity=episode["deity"])
        script["display_title"]=discovery.title_for(script,language)
    import video
    paths=selected(picks)
    if os.getenv("BENCHMARK")=="true":
        tag=script.pop("review_slot")
        row,=[r for r in history if r.get("slot_tag")==tag]
        if (row.get("frame_hashes")!=publication.frames(paths) or
                row.get("narration_hashes")!=publication.signature(script) or row["title"]!=script["display_title"]):
            raise ValueError("Benchmark needs the exact recorded story and artwork")
        history.remove(row)
        script["benchmark_only"]=True
    if os.environ.get("REPLACE_ID"):
        from replace_pending import pending
        row=pending(history,script["review_slot"],os.environ["REPLACE_ID"])
        if script["topic_title"]!=row["topic"] or publication.signature(script)!=row["narration_hashes"]:
            raise ValueError("Replacement must preserve the scheduled story")
        script["replace_only"]=row["youtube_video_id"]
        history.remove(row)
    publication.check(script,history)
    if script["topic_title"]=="Vamana asks for three steps" and "colossal" in script["scenes"][5]["image_prompt"]:
        from devotional import REVEALS
        REVEALS[script["topic_title"]]=(6,"Vamana expands into his cosmic form")
    video.build_video(script, reviewed_frames=paths)
    publication.check(script,history,rendered=True)
    Path("output/script.json").write_text(json.dumps(script,ensure_ascii=False),encoding="utf8")
