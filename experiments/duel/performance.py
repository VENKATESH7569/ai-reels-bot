"""Full neural Telugu performance plus Wan action and procedural C++ arrow clash."""
from pathlib import Path
import os,sys,subprocess as sp, wave,ctypes as ct,math
from functools import lru_cache
import numpy as np
import cv2 as cv
from imageio_ffmpeg import get_ffmpeg_exe
from shots import atmosphere,crop,smooth,movie,dis,read
cv.setNumThreads(2)
W,H,FPS=720,1280,24
native=ct.CDLL(str(Path('clash.dll' if os.name=='nt' else 'clash.so').resolve()))
native.clash.argtypes=[ct.c_void_p,ct.c_float]
native.clash.restype=None
native.shade.argtypes=[ct.c_void_p,ct.c_float,ct.c_int,ct.c_float]
native.shade.restype=None
bounds=[0,96,243,359,479,591,680]
yy,xx=np.mgrid[0:512,0:512].astype(np.float32)
actors=[cv.imread(f'cast/{n}.jpg') for n in [0,1]]
audio=read()
@lru_cache(maxsize=6)
def performance(k):
    data=np.load(f'poses/{k}.npz')
    raw=data['energy']
    start=max(0,np.flatnonzero(abs(raw)>.014)[0]-1700)-3000
    count=len(data['pts'])
    paths=[Path(f'film/{k}-{i:03d}.jpg') for i in range(0,count,2)]
    if not all(p.is_file() for p in paths):
        raise RuntimeError(f"Incomplete neural performance {k}. Holding export.")
    return paths,start
@lru_cache(maxsize=4)
def decode(p):
    f=cv.imread(str(p))
    if f is None or f.shape!=(512,512,3):raise ValueError(p)
    return f
@lru_cache(maxsize=2)
def ref(i):
    base=decode(Path(f'film/{i}-000.jpg'))
    top=[25,78][i]
    original=cv.resize(actors[i][top:top+864],(512,512),interpolation=cv.INTER_AREA)
    regions=[[(384,229,30,17),(323,133,72,21)],[(150,241,29,16)]][i]
    mask=np.zeros(xx.shape,np.float32)
    for x,y,rx,ry in regions:
        radius=((xx-x)/rx)**2+((yy-y)/ry)**2
        mask=np.maximum(mask,np.clip((2.15-radius)*.85,0,1))
    return cv.cvtColor(base,cv.COLOR_BGR2GRAY),original,mask
align=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
@lru_cache(maxsize=4)
def corrected(k,p):
    a=decode(p)
    base,original,mask=ref(k%2)
    delta=align.calc(cv.cvtColor(a,cv.COLOR_BGR2GRAY),base,None)
    # Stabilize fine linework on the far eye and forehead ornament in actor space.
    delta=cv.GaussianBlur(delta,(0,0),6)
    if k%2:
        # Avoid stretching the iris when the generated eyelid closes unevenly.
        dx,dy=np.median(delta[216:265:3,120:181:3],axis=(0,1))
        delta[201:299,85:210]=(dx,dy)
    x,y=xx+delta[:,:,0],yy+delta[:,:,1]
    tex=cv.remap(original,x,y,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    w=cv.remap(mask,x,y,cv.INTER_LINEAR)[:,:,None]
    return (a*(1-w)+tex*w).astype(np.uint8)
def retime(k,j):
    seq,offset=performance(k)
    v=np.clip((j*1000+offset)/24000*12.5,0,len(seq)-1)
    a=int(v)
    t=float(v-a)
    f=corrected(k,seq[a])
    if a+1==len(seq) or t<.01:return f
    g=corrected(k,seq[a+1])
    f0,g0=[cv.cvtColor(im,cv.COLOR_BGR2GRAY) for im in [f,g]]
    flow=dis.calc(f0,g0,None)
    rev=dis.calc(g0,f0,None)
    left=cv.remap(f,xx-t*flow[:,:,0],yy-t*flow[:,:,1],cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
    right=cv.remap(g,xx-(1-t)*rev[:,:,0],yy-(1-t)*rev[:,:,1],cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
    return cv.addWeighted(left,1-t,right,t,0)

def fullbody(k,j):
    f=retime(k,j)
    top=[25,78][k%2]
    a=actors[k%2].copy()
    p=cv.resize(f,(720,864),interpolation=cv.INTER_LANCZOS4)
    p=cv.addWeighted(p,1.5,cv.GaussianBlur(p,(0,0),1.5),-.5,0)
    blend=np.minimum(np.arange(864)/42,(863-np.arange(864))/106).clip(0,1).astype('float32')
    blend=blend[:,None,None]
    a[top:top+864]=p*blend+a[top:top+864]*(1-blend)
    return a
def portrait(k,j):
    a=fullbody(k,j)
    u=j/(bounds[k+1]-bounds[k])
    s=smooth(u)
    # Different lenses for the retort, reaction and final challenge.
    zoom=[1.33-.17*s,1.15+.18*s,1.26-.14*s,1.17+.27*s,1.29-.16*s,1.15+.23*s][k]
    if k==0 and j<31:zoom=1.91-.22*smooth(j/31)
    if k==3 and j>65:zoom+=.13
    cx=360+([1,-1][k%2])*min(65,(zoom-1)*175)
    cy=max(650/zoom,[556,581,534,568,531,557][k])
    return crop(a,zoom,cx,cy)
sky=cv.imread('cast/3.jpg')
def actionshot(j):
    if j<39:return movie(0,1+j*.92)
    if j<86:return movie(1,1+(j-39)*.78)
    if j<108:return movie(0,37+(j-86)*1.24)
    if j<128:return movie(1,37+(j-108)*1.28)
    tick=j-128
    im=crop(sky,1.12+.07*smooth(tick/33),360,760)
    im=cv.convertScaleAbs(im,alpha=.66,beta=1)
    native.clash(im.ctypes.data,float(tick))
    if tick>45:im=cv.convertScaleAbs(im,alpha=1-.97*smooth((tick-45)/11))
    return im
def draw(j):
    if j<680:
        k=np.searchsorted(bounds,j,side='right')-1
        frame=portrait(int(k),j-bounds[k])
        native.shade(frame.ctypes.data,j/FPS,int(k%2),float(np.std(audio[j*1000:j*1000+1000]))*4)
    else:frame=actionshot(j-680)
    if j<808:atmosphere(frame,j/FPS,.33+.28*math.sin(j*.32))
    return frame
def mix():
    s=np.pad(audio[:680000],(0,184000))
    r=np.random.default_rng(827)
    def strike(start,f,rate,amount,seconds):
        n=int(24000*seconds)
        phase=np.arange(n)/24000
        hiss=np.convolve(r.normal(size=n),np.hanning(11)/5,mode='same')
        src=np.sin(6.283*phase*(f+rate*phase))*.61+hiss
        src*=amount*np.exp(-6.5*phase)*np.minimum(1,phase*165)
        src[-400:]*=np.linspace(1,0,400)
        s[start*1000:start*1000+n]+=src
    for j in (680,719,766,788):strike(j,133,-58,.095,.5)
    strike(806,346,-204,.23,.53)
    strike(841,142,-125,.49,.90)
    wind=np.convolve(r.normal(size=len(s)),np.hanning(56)/28,mode='same')
    t=np.arange(len(s))/24000
    s+=wind*(.025+.12*np.exp(-((t-34.3)/.46)**2)+.053*np.exp(-((t-31.25)/.96)**2))
    s[-12000:]*=np.linspace(1,0,12000)
    with wave.open("performance.wav","wb") as out:
        out.setparams((1,2,24000,0,'NONE','NONE'))
        out.writeframes(np.int16(np.clip(s,-.94,.94)*32767).tobytes())
def conform(j):return j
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
    Path("performance.ass").write_text(head,encoding="utf-8-sig")
def preview():
    shots=[5,27,46,106,165,210,246,289,341,373,408,456,489,537,565,611,637,660,696,738,778,804,835,849]
    thumbs=[cv.resize(draw(j),(165,293),interpolation=cv.INTER_AREA) for j in shots]
    cv.imwrite('performance-preview.jpg',cv.vconcat([cv.hconcat(thumbs[i:i+6]) for i in range(0,len(thumbs),6)]))
def export():
    titles();mix()
    cmd=[get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pixel_format','bgr24','-s','720x1280','-r','24','-i','-','-i','performance.wav','-vf','ass=performance.ass','-af','loudnorm=I=-16:TP=-1.7:LRA=8','-ar','48000','-c:a','aac','-b:a','192k','-c:v','libx264','-preset','veryfast','-crf','15','-threads','4','-pix_fmt','yuv420p','-movflags','+faststart','Karna-Arjuna.mp4']
    with sp.Popen(cmd,stdin=sp.PIPE) as mov:
        for j in range(864):
            frame=draw(j)
            if j%96==0:print(j,flush=True)
            mov.stdin.write(frame.tobytes())
        mov.stdin.close()
        assert mov.wait()==0
if __name__=='__main__':
    if 'review' in sys.argv:preview()
    else:export()
