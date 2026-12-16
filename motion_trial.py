"""CPU-only workflow benchmark. No social credentials or write access."""
from pathlib import Path
import os, subprocess, json
import cv2 as cv
import story_motion as motion
from devotional import EPISODES

def main():
    folder=Path("samples")
    folder.mkdir(exist_ok=True)
    cases=[("hanuman","Hanuman leaps over the sea",[6,4,5,1]),
           ("gajendra","Elephant Gajendra raises his trunk",[1,4,6,12]),
           ("govardhana","Krishna lifts the mountain",[8,7,12,13]),
           ("varaha","Varaha raises the earth",[4,7,8]),
           ("neelakantha","Shiva receives the poison",[7,5,10])]
    results={}
    for name,prompt,indices in cases:
        for i in indices:
            src=Path(f"assets/{name}/{i:02}.jpg")
            if not src.exists():continue
            frame=cv.imread(str(src))
            h,w=frame.shape[:2]
            scale=min(720/w,1280/h)
            from PIL import Image,ImageOps
            with Image.open(src) as img:
                ImageOps.pad(img.convert("RGB"),(720,1280),color="#201821").save("portrait.jpg")
            scene={"characters":[name],"image_prompt":prompt}
            out=folder/(name+".mp4")
            if not motion.render("portrait.jpg",str(out),scene,60,30):continue
            cap=cv.VideoCapture(str(out))
            frames=[]
            while True:
                ok,frame=cap.read()
                if not ok:break
                frames.append(cv.resize(frame,(180,320)))
            cap.release()
            assert len(frames)==60 and min(f.mean() for f in frames)>8
            delta=cv.absdiff(frames[0],frames[30])
            if delta.max()<18:continue
            results[name]=[i,scene['motion'],int(delta.max())]
            print(name,results[name],flush=True)
            break
    print("Configured stories",len(EPISODES),"motion samples",len(results))
    (folder/"results.json").write_text(json.dumps(results))
    assert len(results)==len(cases)
if __name__=="__main__":
    main()
