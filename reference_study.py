"""Non-publishing inspection of project-generated deity shots from an existing story."""
import json,os
from pathlib import Path
from portrait_model import PortraitModel
import art_reference,images

def render():
    script=json.loads(Path("saved/script.json").read_text(encoding="utf8"))
    model=PortraitModel(images.CF_ACCOUNT_ID,images.CF_API_TOKEN)
    folder=Path("study")
    folder.mkdir(exist_ok=True)
    selected={}
    for i,sc in enumerate(script["scenes"]):
        guide=art_reference.guide(script,sc)
        if not guide or len(selected)>=3:
            continue
        path=str(folder/f"scene-{i+1}.jpg")
        if model.draw(sc,images.full_prompt(script,sc),path,int(os.environ["GITHUB_RUN_ID"])+i,guide=guide):
            if images.portrait_candidate(path):
                selected[i]=path
    if not selected:
        raise RuntimeError("No reference renders available")
    approved=images.reviewed(script,list(selected),selected)
    print("Reviewed scene numbers",sorted(i+1 for i in selected),"accepted",sorted(i+1 for i in approved))
    if approved!=set(selected):
        raise RuntimeError("Character or action mismatch. No publication.")
if __name__=="__main__":
    render()
