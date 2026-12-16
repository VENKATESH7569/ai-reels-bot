"""Select this rig only for compatible Kaliya storyboards with locally prepared art."""
from pathlib import Path
import os,re,subprocess
from functools import lru_cache

def plan(script):
    if script.get("topic_title")!="Krishna subdues Kaliya":
        return None
    folder=Path(os.getenv("KALIYA_ART_DIR","private-art/kaliya"))
    if not all((folder/f"{prefix}{i}.png").is_file() for i in range(8) for prefix in ("","b")):
        return None
    actions=[
        ("mercy",r"wives|praying|forgiv|plead|mercy"),
        ("river",r"purified|clear blue|restored|clear water"),
        ("victory",r"surrender|lowering|defeat|triumph"),
        ("dance",r"danc|tandav"),
        ("leap",r"break|escap|expand|freeing"),
        ("coil",r"coil|trapped|villager|constrict|terrified"),
        ("jump",r"jump|leap|diving|dives"),
        ("poison",r"poison|cow|venom|black river"),
        ("rise",r"surfac|splash|emerg")]
    sequence=[]
    for scene in script["scenes"]:
        shot=next((n for n,r in actions if re.search(r,scene["image_prompt"],re.I)),None)
        if not shot:
            return None
        sequence.append(shot)
    if not {"jump","dance","mercy"}.issubset(sequence):
        return None
    return folder,sequence

@lru_cache(maxsize=1)
def stage(folder):
    from kaliya_motion import Stage
    return Stage(folder)

def artwork(script,work):
    selected=plan(script)
    if not selected:
        return None
    import cv2
    folder,shots=selected
    paths=[]
    for i,name in enumerate(shots):
        path=str(Path(work)/f"pose-{i}.png")
        if not cv2.imwrite(path,stage(folder).frame(name,.42,1.0)):
            raise RuntimeError("Could not write animation frame")
        paths.append(path)
    return paths

def animate(script,index,path,frames,fps):
    from kaliya_motion import W,H
    folder,shots=plan(script)
    name=shots[index]
    cmd=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-s",f"{W}x{H}","-pix_fmt","bgr24",
         "-r",str(fps),"-i","pipe:0","-an","-c:v","libx264","-pix_fmt","yuv420p","-crf","15","-preset","veryfast",path]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for n in range(frames):
            t=n/fps
            u=n/max(frames-1,1)
            if name=="jump" and u>.74:
                frame=stage(folder).frame("rise",(u-.74)/.26,t*.26)
            else:
                frame=stage(folder).frame(name,u/.74 if name=="jump" else u,t)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Character motion encode failed")
