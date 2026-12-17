"""Produce alternate frames from a saved project-generated script for visual review."""
import sys, json, os
from pathlib import Path
import images

part = int(sys.argv[1])
script=json.loads(Path("saved/story.json").read_text(encoding="utf8"))["story"]
shots=[
    "Poor elderly Indian Brahmin woman with grey hair in faded ochre cotton sari, looking into an empty clay cooking pot in a humble mud hut, side view",
    "Beautiful queen Rukmini in a deep crimson sari, tall gold crown and traditional gold jewelry, raises her right hand gently, looking to her left in a golden Dwaraka palace, close portrait",
    "Elderly Indian woman with grey hair and ochre silk sari with a gold border, joyful tears in her eyes and palms joined in greeting at a grand golden palace doorway",
    "Indian devotional still life, close up of a small pile of white flattened rice flakes on a torn cotton cloth on an earthen floor, soft sunlight in a mud hut",
    "Two small Indian boys, one blue skinned Krishna and one brown skinned Sudama as young pupils in simple saffron robes gathering firewood in monsoon rain under a forest tree",
    "Adult blue skinned Lord Krishna in a peacock feather golden crown, tear glistening on his cheek, smiling tenderly in a golden palace, close up, traditional Vaishnava portrait",
    "An empty earthen cooking pot in doorway of thatched Indian mud hut, peaceful rural village at sunrise, mango tree, ancient India",
    "Sunrise over the ancient golden city of Dwaraka on the shore of the Arabian sea, distant spires, ornate Hindu palace, glowing sky",
]
script["scenes"]=[dict(_shot=t,image_prompt=t,characters=[]) for t in shots]
ids = list(range(part,len(script["scenes"]),4))
Path("options").mkdir(exist_ok=True)
if os.getenv("SAMPLE")=="true":
    i=[1,2,5,6][part] % len(script["scenes"])
    path=f"options/{i:02}-0.jpg"
    images.local_sd(dict(script,scenes=[script["scenes"][i]]),[path],int(os.environ["GITHUB_RUN_ID"])%100000+part)
    if not images.portrait_candidate(path):
        raise RuntimeError("No usable portrait")
    sys.exit()
for variant in range(3):
    selection = [dict(script["scenes"][i],_variant=variant) for i in ids]
    item = dict(script,scenes=selection)
    if variant==1:
        for scene in selection:
            if "Kaliya" in str(script["scenes"]):
                scene["image_prompt"] = (scene["image_prompt"]
                    .replace("Lord Krishna","blue-skinned child Krishna with peacock feather and golden yellow dhoti")
                    .replace("serpent Kaliya","giant hooded cobra Kaliya")
                    .replace("Weak cows and young cowherds collapsing","Exhausted white Indian cows lying beside seated cowherd boys"))
            scene["image_prompt"]=scene["image_prompt"].replace("King Bali","mature mustached Indian king in gold crown").replace("Vamana","small Indian Brahmin boy with parasol")
        images.STYLE="Dramatic Indian temple mural, vibrant hand painted devotional illustration"
    if variant==2:
        images.STYLE="Detailed Hindu mythology calendar art, traditional Indian painting, golden light"
    paths=[f"options/{i:02}-{variant}.jpg" for i in ids]
    if variant==0 and images.CF_ACCOUNT_ID and images.CF_API_TOKEN:
        from portrait_model import PortraitModel
        model=PortraitModel(images.CF_ACCOUNT_ID,images.CF_API_TOKEN)
        for sc,path in zip(selection,paths):
            prompt=images.action_prompt(script,sc,1)
            if prompt:
                model.draw(sc,prompt+". Detailed Indian devotional painting, ornate golden light, single portrait panel, no text",path,int(os.environ["GITHUB_RUN_ID"])+int(Path(path).stem[:2]))
        pending=[(sc,path) for sc,path in zip(selection,paths) if not images.portrait_candidate(path)]
        if not pending:
            continue
        item["scenes"],paths=map(list,zip(*pending))
    images.local_sd(item,paths,int(os.getenv("GITHUB_RUN_ID","1000"))%100000+100*variant+part*10)
    for path in paths:
        if not images.portrait_candidate(path):
            Path(path).unlink(missing_ok=True)
