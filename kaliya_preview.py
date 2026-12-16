"""Render a private motion study against a previously rendered Telugu soundtrack."""
import json, subprocess, sys, math
from pathlib import Path
from functools import lru_cache
import numpy as np
import cv2 as cv
import freetype as ft
import uharfbuzz as hb
import imageio_ffmpeg
from kaliya_motion import Stage,W,H,S,ease

FONT='C:/Windows/Fonts/Nirmala.ttc'
@lru_cache(None)
def line(text,size):
    font=hb.Font(hb.Face(Path(FONT).read_bytes(),1))
    font.scale=(size*64,size*64)
    face=ft.Face(FONT,index=1)
    face.set_pixel_sizes(0,size)
    buf=hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font,buf)
    raw=np.zeros((size*4,4000),'uint8')
    pen=20.
    for info,pos in zip(buf.glyph_infos,buf.glyph_positions):
        face.load_glyph(info.codepoint,ft.FT_LOAD_RENDER)
        g=face.glyph
        bm=g.bitmap
        x=round(pen+pos.x_offset/64+g.bitmap_left)
        y=round(size*2-pos.y_offset/64-g.bitmap_top)
        if bm.rows and bm.width:
            roi=raw[y:y+bm.rows,x:x+bm.width]
            np.maximum(roi,np.array(bm.buffer,'uint8').reshape(bm.rows,bm.pitch)[:,:bm.width],out=roi)
        pen+=pos.x_advance/64
    x,y,w,h=cv.boundingRect(raw)
    return raw[y:y+h,x:x+w].copy()

@lru_cache(None)
def label(text,title):
    size=52 if title else 39
    words=text.split()
    lines=[text]
    if line(text,size).shape[1]>W*.84 and len(words)>1:
        i=min(range(1,len(words)),key=lambda k:abs(len(" ".join(words[:k]))-len(" ".join(words[k:]))))
        lines=[" ".join(words[:i])," ".join(words[i:])]
    while max(line(s,size).shape[1] for s in lines)>W*.84:
        size-=1
    return [line(s,size).astype('float32')[:,:,None]/255 for s in lines]

def caption(f,text,title=False):
    lines=label(text,title)
    h=sum(a.shape[0] for a in lines)+15*(len(lines)-1)
    y=int(H*.755)-h//2
    w=max(a.shape[1] for a in lines)+42
    bx=(W-w)//2
    bottom=y+h+20
    plate=f[y-18:bottom,bx:bx+w]
    a=np.zeros(plate.shape[:2],'uint8')
    cv.rectangle(a,(13,13),(w-14,len(a)-14),210,26,cv.LINE_AA)
    cv.rectangle(a,(13,13),(w-14,len(a)-14),210,-1)
    mix=a.astype('float32')[:,:,None]/255
    plate[:]=plate*(1-mix)+mix*[27,16,14]
    for row in lines:
        rh,rw=row.shape[:2]
        x=(W-rw)//2
        roi=f[y:y+rh,x:x+rw]
        roi[:]=roi*(1-row)+([95,221,255] if title else [238,251,255])*row
        y+=rh+15

# Start time, panel, initial and final lens magnification, framing center.
EDIT=[
 (0,'victory',1.13,1.02,167,239),
 (.78,'poison',1,1.22,210,215),
 (3.567,'poison',1.46,1.22,105,431),
 (6.471,'coil',1.62,1.36,146,146),
 (8.70,'jump',1.12,1.00,176,215),
 (11.85,'rise',1,1.13,163,350),
 (13.4,'coil',1.13,1.02,172,344),
 (16.267,'coil',1.79,1.40,126,127),
 (19.424,'rise',1.25,1.02,162,284),
 (21.667,'coil',1,1.3,170,322),
 (24.245,'leap',1.04,1,166,267),
 (26.567,'dance',1,1.07,171,251),
 (29.067,'dance',1.33,1.09,172,224),
 (32.44,'victory',1.13,1,170,241),
 (34.967,'mercy',1.25,1.08,130,348),
 (37.049,'mercy',1,1.15,219,244),
 (39.667,'river',1.18,1.01,169,368),
 (41.845,'victory',1.01,1.07,173,227)]
def shot(stage,t):
    j=max(i for i,seq in enumerate(EDIT) if t>=seq[0])
    start,kind,z0,z1,cx,cy=EDIT[j]
    end=EDIT[j+1][0] if j+1<len(EDIT) else 44
    u=(t-start)/(end-start)
    if kind=='dance':
        animtime=t-26.567
    else:
        animtime=t-start
    f=stage.frame(kind,u,animtime)
    z=z0+(z1-z0)*ease(u)
    mw,mh=round(W/z),round(H/z)
    x=max(0,min(W-mw,round(cx*S-mw/2)))
    y=max(0,min(H-mh,round(cy*S-mh/2)))
    if mw!=W:f=cv.resize(f[y:y+mh,x:x+mw],(W,H),interpolation=cv.INTER_CUBIC)
    if j in [5,10,11,14]:
        f=cv.addWeighted(f,1,np.full_like(f,(180,246,255)),.46*max(0,1-animtime/.16)**2,0)
    return f

def render(art,source,target):
    cv.setNumThreads(3)
    stage=Stage(art)
    script=json.loads((source/'script.json').read_text(encoding='utf8'))
    if script['topic_title']!='Krishna subdues Kaliya':
        raise ValueError("Wrong story for this animation")
    cues=[x for s in script['scenes'] for x in s['captions']]
    if cues[-1]['endMs']!=44000 or (source/'reel.mp4').resolve()==target.resolve():
        raise ValueError("Use the original 44-second soundtrack and a separate output file")
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','pipe:0',
          '-i',str(source/'reel.mp4'),'-map','0:v','-map','1:a:0','-vf','scale=1080:1920:flags=lanczos,setsar=1','-threads','5','-c:v','libx264',
          '-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart','-t','44',str(target)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for n in range(1320):
            t=n/30
            f=shot(stage,t)
            if t<.75:
                caption(f,script['cover_title'],True)
            else:
                for c in cues:
                    if c['startMs']<=1000*t<c['endMs']:
                        caption(f,c['text'])
                        break
            proc.stdin.write(f.tobytes())
            if n%150==0:print('Rendered second',t,flush=True)
        proc.stdin.close()
        if proc.wait():raise RuntimeError("Encoding error")
if __name__=='__main__':
    render(*map(Path,sys.argv[1:]))
