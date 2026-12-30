"""Karna's last stand. Execute from the saved cinema workspace with fall/ assets."""
from pathlib import Path
import math,sys,wave,subprocess as sp
import numpy as np,cv2 as cv
from imageio_ffmpeg import get_ffmpeg_exe
from fall import lines
import action as a
from shots import atmosphere,smooth
ff=get_ffmpeg_exe()
# Measured onset, end, phrase transitions (original seconds, word index).
timing=[
(.15,10.24,[(1.55,2),(3.26,5),(4.79,7),(6.68,9),(8.45,13)]),
(.21,9.81,[(1.87,2),(3.34,4),(4.89,6),(6.77,8),(8.12,10)]),
(.06,7.71,[(1.84,3),(4.43,7),(6.29,11)]),
(.13,7.66,[(1.15,1),(2.79,4),(4.67,9),(6.17,11)]),
(.24,12.62,[(1.32,2),(3.46,5),(4.53,6),(7.65,9),(10.67,13)]),
(.11,8.03,[(1.85,3),(3.79,6),(4.9,7),(6.47,10)]),
(.21,10.69,[(1.56,2),(3.62,5),(5.81,7),(7.9,11)]),
(.14,9.73,[(2.41,3),(3.93,6),(5.65,9),(6.84,11),(8.06,12)]),
(.11,11.38,[(1.13,2),(3.29,5),(5.49,8),(7.27,11),(9.19,15)])]
# Original take clock, asset, initial and final zoom, focal height.
cuts=[
[(0,'K',1.56,1.27,539),(3.22,'A',1.23,1.59,560),(4.84,5,1.44,1.12,709),(6.59,9,1.12,1.36,490)],
[(0,4,1.43,1.1,638),(3.3,'K',1.18,1.28,586),(4.84,'A',1.22,1.33,584),(6.71,'impact',1,1,0)],
[(0,0,1.15,1.52,734),(2.1,0,1.85,1.31,879),(4.36,'wheel',1,1,0)],
[(0,'talk',1.43,1.21,541),(2.8,0,1.52,1.19,669),(5.46,'talk',1.17,1.38,560)],
[(0,1,1.11,1.38,508),(3.47,1,1.93,1.76,371),(4.51,'child',1.14,1.25,502),(7.6,'ring',1.38,1.1,655),(10.5,1,2.17,2.41,387)],
[(0,9,1.15,1.34,532),(1.88,'bow0',1,1,0),(6.54,'arrow',1,1,0)],
[(0,3,1.57,1.11,544),(3.57,5,1.17,1.48,727),(5.7,'strain',1,1,0)],
[(0,'A',1.61,1.21,536),(2.35,6,1.11,1.39,598),(5.5,'bow1',1,1,0)],
[(0,'last',1,1,0),(2.92,7,1.44,1.12,701),(8.5,8,1.16,1.05,613)]]
def stamp(j):
    sec=round(j/24*100)
    return f'0:{sec//6000:02}:{sec//100%60:02}.{sec%100:02}'
def score():
    script=Path('duel.ass').read_text(encoding='utf-8-sig').partition("Dialogue:")[0].replace(',50,',',55,').replace('1,3,2,2,59,59,211','1,4,3,2,64,76,248')
    chunks=[];edit=[];length=0
    for i,(start,end,pages) in enumerate(timing):
        pcm=sp.check_output([ff,'-v','error','-ss',str(start),'-t',str(end-start),'-i',f'fall/{i}.wav','-af','highpass=f=72,atempo=1.065','-ar','24000','-ac','1','-f','f32le','-'])
        x=np.frombuffer(pcm,'<f4').copy()
        x*=.105/np.std(x)
        x[:180]*=np.linspace(0,1,180);x[-360:]*=np.linspace(1,0,360)
        n=math.ceil(len(x)/1000)
        idx=lambda t:length+round(n*(max(start,t)-start)/(end-start))
        words=lines[i].split()
        b=[(start,0)]+pages+[(end,len(words))]
        for (t,k),(u,l) in zip(b,b[1:]):
            script+=f"Dialogue: 0,{stamp(idx(t))},{stamp(idx(u))},D,,0,0,0,,{' '.join(words[k:l])}\n"
        for t,*shot in cuts[i]:edit.append((idx(t),*shot))
        length+=n+(2 if i<8 else 18)
        chunks.append(np.pad(x,(0,(n+(2 if i<8 else 18))*1000-len(x))))
    assert 75*24<=length<=85*24,length
    Path('karna.ass').write_text(script,encoding='utf-8-sig')
    x=np.concatenate(chunks);r=np.random.default_rng(432)
    amp=np.clip((np.std(x.reshape(-1,1000),axis=1)-.018)*5.1,0,1)
    noise=r.standard_normal(len(x))
    x+=np.convolve(noise,np.hanning(87)/43,'same')*.033
    for j,s,*_ in edit:
        if s not in ('arrow','last','wheel','impact',3,5,6,7,0,'bow1','bow0'):continue
        p=j*1000
        if s=='impact':p+=int(1.52*24000)
        t=np.arange(21600)/24000
        if s in ('arrow','last','bow1','bow0'):
            y=np.convolve(noise[p:p+len(t)],np.hanning(16)/8,'same')*.25*np.exp(-28*(t-.3)**2)
        else:
            y=(.18*np.sin(6.283*t*(99-51*t))+.14*np.convolve(noise[p:p+len(t)],np.hanning(6)/3,'same'))*np.exp(-6*t)
        x[p:p+len(t)]+=y*np.minimum(1,t*115)
    x[-18000:]*=np.linspace(1,0,18000)
    with wave.open('karna.wav','wb') as f:
        f.setparams((1,2,24000,0,'NONE','NONE'));f.writeframes(np.int16(np.tanh(x)*32767).tobytes())
    return edit,length,amp
edit,N,amp=score()
print('Duration',N/24,'seconds',flush=True)
for k in range(10):
    a.tex.append(cv.imread(f'fall/{k}.jpg'));a.dep.append(cv.imread(f'fall/{k}.png',0))
for name in ['fall/2.mp4','move8.mp4']:
    cap=cv.VideoCapture(name);seq=[]
    while True:
        ok,f=cap.read()
        if not ok:break
        seq.append(f)
    cap.release()
    a.movies.append(seq)
import ctypes as ct
cl=ct.CDLL(str(Path('clash.dll').resolve()))
cl.clash.argtypes=[ct.c_void_p,ct.c_float];cl.clash.restype=None
cl.shade.argtypes=[ct.c_void_p,ct.c_float,ct.c_int,ct.c_float];cl.shade.restype=None
def draw(j):
    i=max(k for k,q in enumerate(edit) if q[0]<=j)
    first,s,z0,z1,cy=edit[i]
    last=edit[i+1][0] if i+1<len(edit) else N
    u=(j-first)/(last-first);t=j/24
    zoom=z0+(z1-z0)*(.33*u+.67*smooth(u))
    if s in ('K','A','talk','child','ring'):
        k={'K':0,'A':1,'talk':0,'child':3,'ring':2}[s]
        blink=math.exp(-((u-.64)*(last-first)/1.7)**2) if k<2 else 0
        mouth=amp[j] if s=='talk' else 0
        im=a.acting(k,t,mouth,.13*(u-.53)+.018*math.sin(t*4),.046*math.sin(t*2.7)+mouth*.04,zoom,[407,317,360,366][k],cy,blink,.6*math.cos(t*2),.26,mouth*.52)
    elif s=='impact':
        im=cv.convertScaleAbs(cv.imread('cast/3.jpg'),alpha=.62)
        cl.clash(im.ctypes.data,float(u*52))
    elif isinstance(s,str):
        n={'arrow':3,'last':3,'bow0':0,'bow1':1,'wheel':2,'strain':2}[s]
        f={'arrow':(0,24),'last':(3,48),'bow0':(0,64),'bow1':(0,64),'wheel':(0,32),'strain':(28,64)}[s]
        im=a.movie(n,float(f[0]+u*(f[1]-f[0])))
        if s=='last':im=cv.flip(im,1)
        if s=='wheel':im=a.crop(im,1.17,382,593)
    else:
        x=360+min(60,(zoom-1)*259)*math.sin(t*.83)
        y=max(640/zoom+15,min(cy,1260-640/zoom))
        if s==1 and zoom>1.7:x=468
        if s==6:y-=85*(u-.5)
        if s==3:y+=math.sin(u*81)*18*math.exp(-10*u)
        v=np.array([t,0,0,0,0,.27*(u-.5),.14*math.sin(t*1.32),zoom,x,y,0],np.float32)
        im=np.empty((1280,720,3),np.uint8)
        a.project(a.tex[s+6].ctypes.data,a.dep[s+6].ctypes.data,im.ctypes.data,a.z.ctypes.data,5,v.ctypes.data)
        if (a.z==-500).any():im=a.crop(a.tex[s+6],zoom,x,y)
    cl.shade(im.ctypes.data,t,int(s=='A'),.2)
    atmosphere(im,t,.29+.18*math.sin(t*3))
    if s in (7,8):
        # A rising mote travels from the breastplate into the setting sun.
        x=int(360+26*math.sin(t*4))
        y=int(593-660*smooth((u-.25)/.85)) if s==7 else int(1120-690*smooth(u*1.6))
        for b in range(50):
            q=(t*1.4+b*.138)%1
            cv.circle(im,(int(x+math.sin(9*b+t)*130*q),int(y+268*q)),1+b%3,(133,221,255),-1,cv.LINE_AA)
        x0,x1=max(0,x-123),min(720,x+124); y0,y1=max(0,y-123),min(1280,y+124)
        yy,xx=np.ogrid[y0:y1,x0:x1]
        light=np.exp(-((xx-x)**2+(yy-y)**2)/1700)
        roi=im[y0:y1,x0:x1]
        cv.add(roi,np.clip(light[:,:,None]*[220,290,430],0,255).astype('uint8'),dst=roi)
    if s in (3,7,5) and j-first<6:cv.convertScaleAbs(im,dst=im,beta=130*(1-(j-first)/6)**2)
    if j>N-16:cv.convertScaleAbs(im,dst=im,alpha=1-.8*smooth((j-N+16)/16))
    return im
def render():
    args=[ff,'-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','720x1280','-r','24','-i','-','-i','karna.wav','-vf','ass=karna.ass','-af','loudnorm=I=-16:TP=-2:LRA=9','-ar','48000','-c:a','aac','-b:a','160k','-c:v','libx264','-preset','veryfast','-crf','16','-threads','4','-pix_fmt','yuv420p','-movflags','+faststart','Karna-Final-Battle.mp4']
    with sp.Popen(args,stdin=sp.PIPE) as enc:
        for j in range(N):
            enc.stdin.write(draw(j).tobytes())
            if j%240==0:print(j,flush=True)
        enc.stdin.close()
        if enc.wait():raise RuntimeError("encoder failed")
if __name__=='__main__':
    if 'review' in sys.argv:
        frames=[cv.resize(draw((cut[0]+stop)//2),(126,224),interpolation=cv.INTER_AREA) for cut,stop in zip(edit,[r[0] for r in edit[1:]]+[N])]
        frames.extend([frames[0]*0]*(-len(frames)%6))
        cv.imwrite('storyboard.jpg',np.vstack([np.hstack(frames[i:i+6]) for i in range(0,len(frames),6)]))
    else:render()
