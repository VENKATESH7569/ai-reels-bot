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
        elif re.fullmatch(r"[0-9]{1,2}",name):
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
    import video
    saved=json.loads(Path("saved/story.json").read_text(encoding="utf8"))
    script=saved["story"]
    script["display_title"]=script["title"]
    script["review_slot"]=saved["identity"][0]
    picks=os.environ["PICKS"].split(",")
    script["review_frames"]=picks
    history=json.loads(Path("posted.json").read_text(encoding="utf8"))
    paths=selected(picks)
    assert script["review_slot"]=="reels-slots/2026-12-17-evening"
    row,=[r for r in history if r.get("slot_tag")==script["review_slot"]]
    assert row["topic"]==script["topic_title"]=="Krishna welcomes Sudama"
    assert row["youtube_video_id"]=="DYd78Y9Wi0c" and row["instagram_queued"]
    assert row["frame_hashes"]==publication.frames(paths)
    history.remove(row)
    order=[1,2,3,4,5,6,0,8,9]
    lines=[
        "కృష్ణుడికి కానుక పిడికెడు అటుకులా?",
        "రాజభవనం ముందు సుదాముడు తటపటాయించాడు.",
        "అంతలోనే కృష్ణుడు పరుగున వచ్చి మిత్రుణ్ణి హత్తుకున్నాడు!",
        "ద్వారకకు రాజైన కృష్ణుడే సుదాముడి పాదాలు కడిగాడు.",
        "సుదాముడు సిగ్గుతో దాచిన అటుకుల మూటను కృష్ణుడు విప్పాడు.",
        "ఒక్క గుప్పెడు అటుకులు ఎంతో ఇష్టంగా తిన్నాడు.",
        "సుదాముడు ఏమీ అడగకుండానే ఇంటికి తిరిగొచ్చాడు.",
        "తన గుడిసె ఉన్న చోట అద్భుతమైన భవనం!",
        "సుదాముడు అడగలేకపోయాడు. కృష్ణుడు అడిగేదాకా ఆగలేదు."
    ]
    script.update(scenes=[dict(script["scenes"][i],narration=line) for i,line in zip(order,lines)],
        review_frames=[picks[i] for i in order],title="సుదాముడి పిడికెడు అటుకులు | కృష్ణుడి స్నేహం",
        cover_title="సుదాముడి పిడికెడు అటుకులు",instagram_hook=lines[0],
        description="అటుకుల మూటను దాచుకున్న సుదాముడి పాదాలను శ్రీకృష్ణుడు స్వయంగా కడిగాడు. అడగకుండానే మిత్రుడి అవసరం తెలుసుకున్న కృష్ణుడి కథ.",
        discussion_question="మీ మనసును తాకింది కృష్ణుడి కౌగిలా, సుదాముడి మౌనమా?")
    script["display_title"]=script["title"]
    paths=[paths[i] for i in order]
    script["scenes"][6]["image_prompt"]="Sudama walking home along the village path"
    script["scenes"][8]["image_prompt"]="Sudama with folded hands, moved by Krishna's kindness"
    if os.getenv("BENCHMARK")=="true":
        tag=script.pop("review_slot")
        row,=[r for r in history if r.get("slot_tag")==tag]
        if (row.get("frame_hashes")!=publication.frames(paths) or
                row.get("narration_hashes")!=publication.signature(script) or row["title"]!=script["display_title"]):
            raise ValueError("Benchmark needs the exact recorded story and artwork")
        history.remove(row)
        script["benchmark_only"]=True
    publication.check(script,history)
    if script["topic_title"]=="Vamana asks for three steps" and "colossal" in script["scenes"][5]["image_prompt"]:
        from devotional import REVEALS
        REVEALS[script["topic_title"]]=(6,"Vamana expands into his cosmic form")
    video.build_video(script, reviewed_frames=paths)
    publication.check(script,history,rendered=True)
    Path("output/script.json").write_text(json.dumps(script,ensure_ascii=False),encoding="utf8")
