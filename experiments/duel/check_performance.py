"""Check the exported movie, including each caption and adjacent action frames."""
from pathlib import Path
import numpy as np
import cv2 as cv
from imageio_ffmpeg import get_ffmpeg_exe
import subprocess as sp,re
ff=get_ffmpeg_exe()
movie='Karna-Arjuna.mp4'
run=sp.run([ff,'-hide_banner','-i',movie,'-vf','blackdetect=d=0.09,freezedetect=d=0.54:n=-54dB','-af','volumedetect','-f','null','-'],capture_output=True,text=True,check=True)
tags=[s for s in run.stderr.splitlines() if any(t in s for t in ['black_start','freeze_start','max_volume','Duration:'])]
print(tags)
assert not any('start:' in s and 'Duration' not in s for s in tags)
assert -10<float(re.search('max_volume: ([-.0-9]+)',run.stderr)[1])<-.3
s=np.frombuffer(sp.check_output([ff,'-loglevel','error','-i',movie,'-ar','16000','-ac','1','-f','f32le','-']),'<f4')
captions=Path('performance.ass').read_text(encoding="utf-8-sig")
ranges=[[float(v.split(':')[-1]) for v in line.split(',')[1:3]] for line in captions.splitlines() if line.startswith("Dialogue:")]
assert len(ranges)==12
last=0
for a,b in ranges:
    assert last<=a<b<len(s)/16000
    assert np.sqrt((s[int(a*16000):int(b*16000)]**2).mean())>.01
    last=b
v=cv.VideoCapture(movie)
fps=v.get(cv.CAP_PROP_FPS)
assert fps==24 and abs(v.get(7)/fps-len(s)/16000)<.08
shots=[int((a+b)*fps/2) for a,b in ranges]+[707,744,781,798,834,849]
targets=sorted(shots)
imgs=[]
n=0
while True:
    ok,f=v.read()
    if not ok:break
    assert f.shape==(1280,720,3)
    if n in targets:imgs.append(cv.resize(f,(180,320),interpolation=cv.INTER_AREA))
    n+=1
assert n==864 and len(imgs)==18
cv.imwrite('performance-review.jpg',cv.vconcat([cv.hconcat(imgs[i:i+6]) for i in range(0,18,6)]),[cv.IMWRITE_JPEG_QUALITY,94])
print(n,"frames and 12 audio-caption ranges checked")
