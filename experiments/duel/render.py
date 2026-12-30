"""Render an alternating Telugu dialogue using only the project's six takes."""
from pathlib import Path
import json, subprocess as sp, sys, wave, io, os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import resvg_py
from PIL import Image
from imageio_ffmpeg import get_ffmpeg_exe

FPS=24
RATE=24000
STEP=RATE//FPS

def picture(svg):
    return Image.open(io.BytesIO(resvg_py.svg_to_bytes(svg_string=svg.decode().strip()))).convert("RGB").tobytes()

def draw_batch(args):
    exe, batch=args
    data=sp.check_output([exe],input=batch.encode()).splitlines()
    assert len(data)==batch.count("\n")
    return b''.join(map(picture,data))

def stamp(n):
    c=round(n*100/FPS)
    return f"0:{c//6000:02}:{c//100%60:02}.{c%100:02}"

def build(folder,exe):
    lines=json.loads((folder/"lines.json").read_text(encoding="utf8"))
    assert len(lines)==6
    ff=get_ffmpeg_exe()
    ass="""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: D,FONTNAME,50,&H00F1FAFF,&H00000000,&H25150410,&H55150710,-1,0,0,0,100,100,0,0,1,3,2,2,59,59,211,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""".replace("FONTNAME","Nirmala UI" if os.name=="nt" else "Noto Sans Telugu")
    frames=[]
    tracks=[]
    for k,line in enumerate(lines):
        s=np.frombuffer(sp.check_output([ff,"-loglevel","error","-i",str(folder/f"{k}.wav"),"-ar",str(RATE),"-ac","1","-f","f32le","-"]),dtype="<f4")
        idx=np.flatnonzero(abs(s)>.014)
        assert idx.size>0
        s=s[max(0,idx[0]-1700):idx[-1]+2600].copy()
        assert RATE*.7<len(s)<RATE*14
        s*=min(.78/max(abs(s)),.11/np.sqrt(np.mean(s*s)))
        s[:300]*=np.linspace(0,1,300)
        s[-300:]*=np.linspace(1,0,300)
        s=np.pad(s,(STEP*3,STEP*(12 if k in [1,4] else 7)+(-len(s))%STEP))
        tracks.append(s)
        energy=np.sqrt(np.mean(s.reshape(-1,STEP)**2,axis=1))
        energy=np.convolve(energy,[.15,.65,.2],"same")
        env=np.clip((energy-.005)/np.percentile(energy,93),0,1)**.68
        start=len(frames)
        for j,amp in enumerate(env):
            frames.append(f"{len(frames)/FPS} {k} {j/len(env)} {amp} {amp}\n")
        ass+=f"Dialogue: 0,{stamp(start+1)},{stamp(len(frames)-2)},D,,0,0,0,,{line}\n"
        print(k,round(start/FPS,2),round(len(frames)/FPS,2),line,flush=True)
    for j in range(26):
        frames.append(f"{len(frames)/FPS} 7 {j/26} 0 0\n")
    for j in range(48):
        frames.append(f"{len(frames)/FPS} 6 {j/48} 0 0\n")
    s=np.concatenate(tracks+[np.zeros(74*STEP)])
    # Procedural wind, arrow flight and impact only. No reference audio.
    rng=np.random.default_rng(1729)
    t=np.arange(len(s))/RATE
    wind=np.convolve(rng.normal(size=len(s)),np.hanning(96)/48,mode="same")
    s+=wind*.033
    tail=t-t[-1]+2
    impact=np.maximum(tail-1.24,0)
    s+=wind*np.exp(-((tail-.86)/.3)**2)*.39
    s+=(tail>1.24)*np.exp(-impact*7)*(.24*np.sin(impact*(530-170*impact))+.37*wind)
    s[-6000:]*=np.linspace(1,0,6000)
    assert len(s)==STEP*len(frames)
    with wave.open("duel.wav","wb") as f:
        f.setparams((1,2,RATE,0,"NONE","NONE"))
        f.writeframes(np.int16(np.clip(s,-.88,.88)*32767).tobytes())
    Path("duel.ass").write_text(ass,encoding="utf-8-sig")
    batches=[(exe,"".join(frames[i:i+6])) for i in range(0,len(frames),6)]
    cmd=[ff,"-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-s","720x1280","-r","24","-i","-","-i","duel.wav","-vf","ass=duel.ass","-af","loudnorm=I=-16:TP=-1.8:LRA=9","-ar","48000","-c:a","aac","-b:a","160k","-c:v","libx264","-preset","veryfast","-crf","16","-threads","3","-pix_fmt","yuv420p","-movflags","+faststart","Duel.mp4"]
    with sp.Popen(cmd,stdin=sp.PIPE) as movie, ProcessPoolExecutor(3) as pool:
        for batch in pool.map(draw_batch,batches):
            movie.stdin.write(batch)
        movie.stdin.close()
        assert movie.wait()==0
if __name__=="__main__":
    build(Path(sys.argv[1]),str(Path(sys.argv[2]).resolve()))
