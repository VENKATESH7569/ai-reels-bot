"""Render a non-publishable comparison cut of an already recorded story."""
import os,json
from pathlib import Path
import images,video,publication

def render():
    saved=json.loads(Path("saved/story.json").read_text(encoding="utf8"))
    script=saved["story"]
    script.update(display_title=script["title"],benchmark_only=True)
    paths=[]
    for i,source in enumerate(os.environ["PICKS"].split(",")):
        if source=="saved":
            path,=Path("saved").glob(f"*/{i}.jpg")
        elif source in {"first","second","third","fourth","fifth"}:
            path=Path(source)/f"scene-{i+1}.jpg"
        else:
            raise ValueError("Invalid image source")
        if not images.usable(path):
            raise ValueError(f"Missing frame {i+1}")
        paths.append(str(path))
    if len(paths)!=len(script["scenes"]) or len(set(publication.frames(paths)))!=len(paths):
        raise ValueError("Missing or duplicate frame")
    video.build_video(script,reviewed_frames=paths)
    publication.check(script,[],rendered=True)
    Path("output/script.json").write_text(json.dumps(script,ensure_ascii=False),encoding="utf8")

if __name__=="__main__":
    render()
