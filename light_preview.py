"""Non-publishing A/B render using the saved film mix and the approved source art."""
import os
import json
from pathlib import Path
import cv2 as cv
import numpy as np
import painted, video, assemble, film_review

def render():
    os.environ["CINEMA_LIGHT"]="1"
    cv.setNumThreads(2)
    src=Path("baseline")
    out=Path("output")
    out.mkdir(exist_ok=True)
    work=Path(video.WORK)
    work.mkdir(exist_ok=True)
    script=json.loads((src/"script.json").read_text(encoding="utf8"))
    paths=assemble.selected(script["review_frames"])
    assert len(paths)==len(script["scenes"]) and script["narrator"]=="Achird"
    stage=painted.Stage(work)
    fps=30
    count=round(script["duration_seconds"]*fps)
    def frames():
        for i,(scene,path) in enumerate(zip(script["scenes"],paths)):
            cues=scene["captions"]
            start=round(cues[0]["startMs"]*fps/1000)
            end=round(script["scenes"][i+1]["captions"][0]["startMs"]*fps/1000) if i+1<len(paths) else count
            print("Rendering",i+1,start,end,flush=True)
            plan=video.caption_plan(i,scene["narration"],(end-start)/fps,script["mood"])
            if len(plan)!=len(cues):
                raise RuntimeError("Caption layout changed")
            pages=[cv.imread(p[0],cv.IMREAD_UNCHANGED) for p in plan]
            prev=None
            for j,img in enumerate(painted.sequence(stage,path,(end-start)/fps,i,start/fps,fps=fps)):
                # Short shutter blend within this shot only. Keep text outside the effect.
                frame=cv.addWeighted(img,.84,prev,.16,0) if prev is not None else img
                prev=img
                frame=cv.resize(frame,(1080,1920),interpolation=cv.INTER_CUBIC)
                for q,page in zip(cues,pages):
                    if q["startMs"]<=round((start+j)*1000/fps)<q["endMs"]:
                        h,w=page.shape[:2]
                        left=(1080-w)//2
                        bottom=scene["caption_bottom"]
                        roi=frame[bottom-h:bottom,left:left+w]
                        a=page[:,:,3:].astype(np.float32)/255
                        roi[:]=roi*(1-a)+page[:,:,:3]*a
                        break
                yield frame
    import subprocess as sp
    path=out/"reel.mp4"
    cmd=[painted.ffmpeg(),"-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s","1080x1920",
         "-r",str(fps),"-i","-","-i",str(src/"reel.mp4"),"-map","0:v","-map","1:a:0","-c:a","copy",
         "-vf","format=yuv420p,noise=alls=2:allf=t+u",*video.ENC,"-movflags","+faststart",str(path)]
    with sp.Popen(cmd,stdin=sp.PIPE) as proc:
        for frame in frames():
            proc.stdin.write(frame.tobytes())
    if proc.returncode:
        raise RuntimeError("Encoding failed")
    script["benchmark_only"]=True
    script["treatment"]="cinema_light"
    (out/"script.json").write_text(json.dumps(script,ensure_ascii=False),encoding="utf8")
    film_review.inspect(path,script,painted.ffmpeg())

if __name__=="__main__":
    render()
