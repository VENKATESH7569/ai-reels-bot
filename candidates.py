"""Produce alternate frames from a saved project-generated script for visual review."""
import sys, json, os
from pathlib import Path
import images

part = int(sys.argv[1])
script=json.loads(Path("saved/story.json").read_text(encoding="utf8"))["story"]
ids = list(range(part,len(script["scenes"]),4))
Path("options").mkdir(exist_ok=True)
if os.getenv("SAMPLE")=="true":
    i=[1,2,5,6][part] % len(script["scenes"])
    path=f"options/{i:02}-0.jpg"
    images.local_sd(dict(script,scenes=[script["scenes"][i]]),[path],int(os.environ["GITHUB_RUN_ID"])%100000+part)
    if not images.portrait_candidate(path):
        raise RuntimeError("No usable portrait")
    sys.exit()

assert script["topic_title"]=="Hanuman meets Surasa"
prompts=[
"Enormous dark haired Indian demon queen rising from the stormy blue sea, hooded cobras behind her, gushing waves, lightning",
"Closeup Hanuman monkey god looking determined, golden crown orange silk scarf in the wind, ocean below",
"Terrifying Indian demon queen opening wide fanged mouth, hooded cobra crown, crashing turquoise waves",
"Colossal Hanuman monkey god standing tall above the sea, gold crown orange silk dhoti, golden sunlight",
"Extreme close up cavernous open mouth of a gigantic sea serpent, two fangs, ocean waves, sunlight",
"Indian monkey god Hanuman with folded hands in prayer, crown, expressive eyes, side portrait, ocean",
"Tiny glowing golden silhouette flying from the jaws of an enormous open mouthed serpent over stormy waves",
"Hanuman monkey god in prayer with folded hands above blue ocean waves, side profile in gold crown and saffron dhoti",
"Beautiful Indian serpent goddess smiling, Indian woman in gold crown and red silk sari, cobra hood, blessing gesture above ocean",
"Flying Hanuman monkey god above a vast blue ocean heading to a distant tropical island, golden sunlight"]
assert len(script["scenes"])==len(prompts)
for variant in range(3):
    selection=[dict(script["scenes"][i],_shot=prompts[i],_variant=variant) for i in ids]
    paths=[f"options/{i:02}-{variant}.jpg" for i in ids]
    images.local_sd(dict(script, scenes=selection),paths,int(os.environ["GITHUB_RUN_ID"])%100000+100*variant+part*10)
    for path in paths:
        if not images.portrait_candidate(path):
            Path(path).unlink(missing_ok=True)
