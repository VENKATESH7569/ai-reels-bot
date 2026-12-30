"""Experimental action edit for the Karna/Arjuna dialogue. Inputs stay offline."""
from pathlib import Path
import ctypes as ct
import math, os, wave, sys, subprocess
import cv2 as cv
import numpy as np
from imageio_ffmpeg import get_ffmpeg_exe
from cinema import atmosphere, crop, smooth, release

cv.setNumThreads(2)
FPS=24
W,H=720,1280
# Consecutive indices refer to the actual project WAV in 1000-sample blocks.
def read():
    with wave.open('duel.wav','rb') as a:
        assert (a.getframerate(),a.getnchannels())==(24000,1)
        return np.frombuffer(a.readframes(a.getnframes()),'<i2').astype(np.float32)/32768
sound=read()
energy=np.sqrt((sound.reshape(-1,1000)**2).mean(axis=1))
spec=abs(np.fft.rfft(sound.reshape(-1,1000)*np.hanning(1000)))
color=spec[:,8:30].sum(axis=1)/(1+spec[:,8:142].sum(axis=1))
color=np.convolve(color,[.2,.6,.2],'same')
# Suppress mouth movement on breaths and leave room for consonant closures.
energy=np.convolve(energy,[.08,.76,.16],'same')
for a,b in zip([0,96,243,359,479,591],[96,243,359,479,591,680]):
    energy[a:b]=np.clip((energy[a:b]-.018)/np.percentile(energy[a:b],94),0,1)**.69
energy[680:]=0
z=np.zeros((H,W),np.float32)
tex=[cv.imread(f'cast/{n}.jpg') for n in [0,1]]+[cv.imread(f'memory/{n}.jpg') for n in range(4)]
dep=[cv.imread(f'cast/{n}.png',0) for n in [0,1]]+[cv.imread(f'memory/{n}.png',0) for n in range(4)]
mod=ct.CDLL(str(Path('stage.dll' if os.name=='nt' else 'stage.so').resolve()))
project=mod.portrait
project.argtypes=[ct.c_void_p]*4+[ct.c_int,ct.c_void_p]
project.restype=None

def acting(i,t,amp,turn,pitch,scale,x,y,blink,gaze,emotion,rounding=0):
    out=np.zeros((H,W,3),np.uint8)
    p=np.array([t,amp,rounding,blink,gaze,turn,pitch,scale,x,y,emotion],np.float32)
    project(tex[i].ctypes.data,dep[i].ctypes.data,out.ctypes.data,z.ctypes.data,i,p.ctypes.data)
    if (z==-500).sum()>5:raise ValueError(('exposed edge',i,t))
    return out

def flowclip(n):
    cap=cv.VideoCapture(f'move{n}.mp4')
    frames=[]
    while True:
        ok,bgr=cap.read()
        if not ok:break
        frames.append(bgr)
    cap.release()
    assert len(frames)>=62
    return frames

movies=[flowclip(i) for i in range(2)]
yy,xx=np.mgrid[0:832,0:480].astype(np.float32)
dis=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)
def movie(n,idx):
    seq=movies[n]
    j=int(idx)
    a=seq[j];u=idx-j
    if u>.015 and j+1<len(seq):
        b=seq[j+1]
        ga,gb=[cv.cvtColor(v,cv.COLOR_BGR2GRAY) for v in [a,b]]
        f=dis.calc(ga,gb,None)
        g=dis.calc(gb,ga,None)
        left=cv.remap(a,xx-f[:,:,0]*u,yy-f[:,:,1]*u,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
        right=cv.remap(b,xx-g[:,:,0]*(1-u),yy-g[:,:,1]*(1-u),cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
        a=cv.addWeighted(left,1-u,right,u,0)
    a=cv.resize(a[:,6:474],(720,1280),interpolation=cv.INTER_LANCZOS4)
    return cv.addWeighted(a,1.44,cv.GaussianBlur(a,(0,0),1.26),-.44,0)

def blink(at,*times):
    return max(math.exp(-((at-j)/1.56)**2) for j in times)

def closeup(j):
    t=j/24; m=float(energy[j]);s=math.sin
    if j<96:
        # Karna's suspicion turns to a direct challenge.
        u=smooth((j-12)/46)
        scale=2.15-.21*j/28 if j<28 else 1.34-.1*u
        params=(0,.093-.20*u,-.025+.105*s(j*.062),scale,415+11*u,442 if j<28 else 509,blink(j,33),.58-u*1.4,.51+.48*u)
    elif j<196:
        u=smooth((j-111)/38)
        params=(1,.08-.159*u,.103-.201*u,1.18+.28*u,319-14*u,568-36*u,blink(j,126,177),-.75+1.25*u,.66-.61*u)
    elif j<359:
        u=smooth((j-258)/55)
        params=(0,-.091+.207*u,-.095+.2*u,1.61-.39*u,433-29*u,463+57*u,blink(j,297),.89-1.53*u,.03+.68*u)
    elif j<479:
        u=smooth((j-411)/41)
        params=(1,.148-.215*u,.075-.19*u,1.23+.41*u,311+17*u,547-12*u,blink(j,417),-.17-.59*u,.88)
    elif j<591:
        u=smooth((j-485)/35)
        params=(0,.098-.178*u,.054-.13*u,1.19+.12*u,430-13*u,509,blink(j,514),-.67,.98)
    else:
        u=smooth((j-604)/34)
        params=(1,-.094+.231*u,.084-.191*u,1.4+.16*u,319+11*u,539-18*u,blink(j,628),-.61,.96)
    i,yaw,pitch,zoom,x,y,b,g,e=params
    return acting(i,t,m,yaw+.017*s(t*4),pitch+.043*m+.021*s(t*5.8),zoom,x,y,b,g,e+.29*m,m*color[j])

def scene(j):
    t=j/24
    if 25<=j<40:
        u=(j-25)/15
        return crop(cv.imread('cast/2.jpg'),1.51+u*.14,442+11*u+2*math.sin(u*19),554+5*math.sin(32*u))
    if 174<=j<206:
        u=(j-174)/32
        return acting(3,t,0,-.13+.18*u,.047-.12*u,1.14+.21*u,367,472,blink(j,186),.51-.6*u,0)
    if 206<=j<248:
        u=(j-206)/42
        return acting(2,t,0,-.06+.12*u,.11-.18*u,1.67-.51*smooth(u),357,524+69*u,0,0,0)
    if 348<=j<413:
        u=(j-348)/65
        return acting(4,t,0,.09-.19*u,-.074+.15*u,1.22+.2*u,331+57*u,570+68*u,0,0,0)
    if 576<=j<593:
        f=movie(0,1+(j-576)*.955)
        if j>=591: f=crop(f,1.12,364,633)
        return f
    if 668<=j<724:
        return movie(1,1+(j-668)*.799)
    if 724<=j<751:
        return movie(0,17+(j-724)*1.77)
    if 751<=j<770:
        return movie(1,45+(j-751)*.83)
    if 770<=j<785:
        u=(j-770)/15
        return acting(5,t,0,.16-.29*u,.014,1.16+.54*u,319+71*u,618,0,0,0)
    if j>=785:return release(j-785+36)
    return closeup(j)

def frame(j):
    im=scene(j)
    t=j/24
    tone=.45+.25*math.sin(5*t)
    if j<770:atmosphere(im,t,tone)
    for center in [174,206,248,348,413,770]:
        offset=j-center
        if -2<=offset<=3:
            flash=math.exp(-.68*offset*offset)
            cv.convertScaleAbs(im,dst=im,alpha=1+flash*.33,beta=128*flash)
    if j>=815:im=cv.convertScaleAbs(im,alpha=1-smooth((j-814)/10)*.91)
    return im

if __name__=='__main__' and 'review' in sys.argv:
    shots=[3,29,68,123,156,190,228,293,384,451,501,555,619,672,716,725,737,747,768,778]
    thumbs=[cv.resize(frame(j),(162,288),interpolation=cv.INTER_AREA) for j in shots]
    cv.imwrite('sequence.jpg',cv.vconcat([cv.hconcat(thumbs[i:i+5]) for i in range(0,len(thumbs),5)]))

# Cut in 24 fps units, preserving natural breaths within lines.
removed=[(114,126),(173,180),(287,295),(418,426)]
def timeline():
    return [i for i in range(823) if all(i<a or i>=b for a,b in removed)]
def conform(j):
    return j-sum(max(0,min(j,b)-a) for a,b in removed)
def mix():
    # Rebuild the foley to follow the release in this edit.
    s=np.pad(sound[:680000],(0,143000))
    r=np.random.default_rng(414)
    def transient(j,length,level,f0,f1,decay):
        t=np.arange(int(length*24000))/24000
        v=r.normal(size=t.size)
        v=np.convolve(v,np.hanning(20)/10,'same')
        strike=np.sin(2*math.pi*(f0*t+.5*(f1-f0)/length*t*t))
        val=(strike*.58+v)*np.exp(-t*decay)*np.minimum(1,t*130)*level
        val[-450:]*=np.linspace(1,0,450)
        s[j*1000:j*1000+len(val)]+=val
    for j in (25,576,671,725):
        transient(j,.53,.078,185,52,8)
    for j in (174,206,348):
        transient(j,.75,.10,85,36,5)
    transient(766,.48,.197,336,94,8)
    transient(770,.31,.13,96,385,9)
    transient(803,.78,.40,113,32,6)
    # Short band-limited rush building toward collision
    w=np.convolve(r.normal(size=len(s)),np.hanning(80)/40,'same')
    t=np.arange(len(s))/24000
    s+=w*(.031+.17*np.exp(-((t-32.44)/.34)**2)+.08*np.exp(-((t-30.8)/1.1)**2))
    s[-8000:]*=np.linspace(1,0,8000)
    for a,b in removed:
        s[1000*a-230:1000*a]*=np.linspace(1,0,230)
        s[1000*b:1000*b+230]*=np.linspace(0,1,230)
    s=s.reshape(-1,1000)[timeline()].ravel()
    with wave.open("master.wav","wb") as out:
        out.setparams((1,2,24000,0,'NONE','NONE'))
        out.writeframes(np.int16(np.clip(s,-.92,.92)*32767).tobytes())
def titles():
    data=Path("duel.ass").read_text(encoding='utf-8-sig')
    head=data.partition("Dialogue:")[0].replace(",50,",",54,").replace("1,3,2,2,59,59,211","1,4,3,2,50,50,207")
    words=[l.split(",",9)[-1].split() for l in data.splitlines() if l.startswith("Dialogue:")]
    def stamp(j):
        n=round(conform(j)*100/24)
        return f"0:00:{n//100:02}.{n%100:02}"
    # First word / second clause are synchronized to the preceding breaths.
    for line,(a,b,c,split) in zip(words,[(3,36,88,1),(99,183,232,4),(246,297,350,2),(363,429,470,4),(481,527,582,3),(593,631,673,3)]):
        for start,end,part in [(a,b,line[:split]),(b,c,line[split:])]:
            head+=f"Dialogue: 0,{stamp(start)},{stamp(end)},D,,0,0,0,,{' '.join(part)}\n"
    Path("action.ass").write_text(head,encoding="utf-8-sig")
def export():
    titles();mix()
    cmd=[get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pixel_format','bgr24','-s','720x1280','-r','24','-i','-','-i','master.wav','-vf','ass=action.ass','-af','loudnorm=I=-16:TP=-1.7:LRA=8','-ar','48000','-c:a','aac','-b:a','192k','-c:v','libx264','-preset','veryfast','-crf','15','-threads','4','-pix_fmt','yuv420p','-movflags','+faststart','Kurukshetra.mp4']
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as mov:
        for j in timeline():
            im=frame(j)
            if j%96==0:print(j,flush=True)
            mov.stdin.write(im.tobytes())
        mov.stdin.close()
        assert mov.wait()==0
if __name__=='__main__' and 'review' not in sys.argv:export()
