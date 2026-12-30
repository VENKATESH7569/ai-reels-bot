"""Offline review of the encoded Karna cut."""
import cv2 as cv,numpy as np,subprocess as sp,re
from pathlib import Path
from imageio_ffmpeg import get_ffmpeg_exe
from fall import lines
ff=get_ffmpeg_exe()
path="Karna-Final-Battle.mp4"
args=[ff,'-hide_banner','-i',path,'-vf','blackdetect=d=0.08,freezedetect=d=0.5:n=-54dB','-af','volumedetect','-ac','1','-ar','24000','-f','f32le','-']
r=sp.run(args,capture_output=True,check=True)
logs=r.stderr.decode(errors='replace')
print([s for s in logs.splitlines() if any(t in s for t in ['black_start','freeze_start','max_volume','Duration:','mean_volume'])])
assert 'black_start' not in logs and 'freeze_start' not in logs
assert -7<float(re.search('max_volume: ([-.0-9]+)',logs)[1])<-.2
s=np.frombuffer(r.stdout,'<f4')
pages=[l.split(',',9) for l in Path('karna.ass').read_text(encoding='utf-8-sig').splitlines() if l.startswith('Dialogue:')]
assert ' '.join(p[9] for p in pages)==' '.join(lines)
def seconds(x):
    h,m,s=x.split(':')
    return int(h)*3600+int(m)*60+float(s)
last=0
targets=[0]
for p in pages:
    a,b=map(seconds,p[1:3])
    assert last<=a<b<=len(s)/24000
    rms=np.std(s[int(a*24000):int(b*24000)])
    assert rms>.006,(a,b,rms)
    targets.append(round(12*(a+b)))
    last=b
cap=cv.VideoCapture(path)
n=int(cap.get(7));assert 75<=n/24<=85 and cap.get(5)==24 and abs(n/24-len(s)/24000)<.07
targets.append(n-1)
imgs=[]
for j in range(n):
    ok,f=cap.read()
    assert ok and f.shape==(1280,720,3)
    if j in targets:imgs.append(cv.resize(f,(135,240),interpolation=cv.INTER_AREA))
assert len(imgs)==len(targets)
imgs.extend([imgs[0]*0]*(-len(imgs)%7))
cv.imwrite('check-ending.jpg',np.vstack([np.hstack(imgs[i:i+7]) for i in range(0,len(imgs),7)]),[cv.IMWRITE_JPEG_QUALITY,94])
print(n,'frames',n/24,'seconds',len(pages),'caption intervals')
