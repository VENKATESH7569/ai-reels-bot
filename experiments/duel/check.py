import subprocess as sp
import json, re
from pathlib import Path
from imageio_ffmpeg import get_ffmpeg_exe
import numpy as np
from PIL import Image

ff=get_ffmpeg_exe()
def check():
    path=Path("Duel.mp4")
    probe=sp.run([ff,"-hide_banner","-i",str(path),"-vf","blackdetect=d=0.1,freezedetect=d=0.6:n=-54dB","-af","volumedetect","-f","null","-"],capture_output=True,text=True)
    probe.check_returncode()
    assert not any(tag in probe.stderr for tag in ("black_start:","freeze_start:"))
    peak=float(re.search(r"max_volume: ([-.0-9]+)",probe.stderr)[1])
    assert -15<peak<-.25
    def seconds(value):
        h,m,s=map(float,value.split(":"))
        return h*3600+m*60+s
    times=[tuple(map(seconds,l.split(",")[1:3])) for l in Path("duel.ass").read_text(encoding="utf-8-sig").splitlines() if l.startswith("Dialogue:")]
    assert len(times)==6
    s=np.frombuffer(sp.check_output([ff,"-loglevel","error","-i",str(path),"-ar","16000","-ac","1","-f","f32le","-"]),dtype="<f4")
    frames=sp.check_output([ff,"-loglevel","error","-i",str(path),"-vf","fps=4,scale=216:384","-pix_fmt","rgb24","-f","rawvideo","-"])
    frames=np.frombuffer(frames,np.uint8).reshape(-1,384,216,3)
    assert abs(len(frames)/4-len(s)/16000)<.3
    sheet=Image.new("RGB",(864,768))
    for i,(a,b) in enumerate(times):
        rms=np.sqrt(np.mean(s[int(a*16000):int(b*16000)]**2))
        assert rms>.008
        print(i+1,a,b,round(float(rms),3))
    for j,time in enumerate([.16]+[(a+b)/2 for a,b in times]+[len(s)/16000-.66]):
        sheet.paste(Image.fromarray(frames[int(time*4)]),(j%4*216,j//4*384))
    sheet.save("frames.jpg",quality=94)
    print("duration",len(s)/16000,"peak",peak)
if __name__=="__main__":
    check()
