"""Project-only screen test. Re-use validated project audio and dialogue timings."""
import ctypes as ct
from pathlib import Path
import numpy as np
import cv2 as cv, math, os, sys, subprocess, wave
from imageio_ffmpeg import get_ffmpeg_exe
cv.setNumThreads(1)
W,H,FPS=720,1280,24
def source(i):return cv.imread('cast/%s.jpg'%i)
textures=list(map(source,range(5)))
depths=[cv.imread('cast/%s.png'%i,0) for i in range(2)]
native=Path('relief.dll' if os.name=='nt' else 'relief.so')
if not native.exists(): native=Path('stage.dll' if os.name=='nt' else 'stage.so')
module=ct.CDLL(str(native.resolve()))
draw=module.portrait
draw.argtypes=[ct.c_void_p]*4+[ct.c_int,ct.c_void_p]
draw.restype=None
z=np.zeros((H,W),np.float32)
def smooth(x):
    v=max(0,min(1,x));return v*v*(3-2*v)
def face(k,t,u,mouth,rounding=0,blink=None):
    i=k%2
    cx,cy=[(420,495),(306,549)][i]
    # Hold the eye line on alternating sides of frame.
    scale=[1.32,1.17,1.21,1.39,1.16,1.21][k]
    scale+=.095*smooth(u)
    if k==0 and t<.88:
        scale=2.19-.13*t;cy=458
    if k==3 and u>.56:
        scale=1.71;cy=543
    if k==5 and u>.68:
        scale=1.56;cy=544
    cx=360+(cx-360)*.74+6*math.sin(t*1.83)
    nod=.04*math.sin(t*2.9)+.03*math.sin(t*5.3)+.036*mouth
    turn=.083*math.sin(t*1.76)+.025*math.sin(t*3.93)
    if blink is None:
        blink=max(math.exp(-((t-d)/.052)**2) for d in [2.37,5.74,9.15,12.31,16.71,21.4,23.72,25.81])
    params=np.array([t,mouth,rounding,blink,math.sin(t*2.2),turn,nod,scale,cx,cy+6*math.cos(t*2.5),mouth],np.float32)
    out=np.zeros_like(textures[i])
    draw(textures[i].ctypes.data,depths[i].ctypes.data,out.ctypes.data,z.ctypes.data,i,params.ctypes.data)
    return out
def review():
    board=[]
    for k in [0,1]:
        cells=[]
        for j in range(4):
            out=face(k,1+j*.42,.38,[0,.42,1,.03][j],j*.22,float(j==3))
            print(k,j,(z==-500).sum())
            cells.append(cv.resize(out[270:890],(360,310)))
        board.append(cv.hconcat(cells))
    cv.imwrite('poses.jpg',cv.vconcat(board),[cv.IMWRITE_JPEG_QUALITY,95])


def atmosphere(im,t,strength):
    # Wind-blown ash and distant sparks, with focus falloff
    for i in range(51):
        x=int((i*193+(49+i%11*4)*t+20*math.sin(t*1.7+i))%770)-23
        y=int((i*619-(28+i%12*6)*t)%1310)-15
        if 115<x<616 and 270<y<800:continue
        r=1+int(i%6==1)+int(i%9==1)
        color=(86,165+int(60*math.sin(i+t*4)),255)
        cv.line(im,(x,y),(x+2*r,y-r),color,r,cv.LINE_AA)
    if strength>0:
        cv.convertScaleAbs(im,dst=im,alpha=1+strength*.07,beta=strength*5)
    return im

def crop(img,zoom,x,y):
    m=np.float32([[zoom,0,W/2-x*zoom],[0,zoom,H/2-y*zoom]])
    return cv.warpAffine(img,m,(W,H),borderMode=cv.BORDER_REFLECT_101)
def release(j):
    if j<20:
        q=j/20
        return crop(textures[2],1.22+.32*q,384+38*q,549+24*q)
    if j<36:
        q=(j-20)/16
        f=crop(textures[4],1.49-.41*q,478-107*q,635+10*q)
        for h in range(42):
            x=(h*329+111*j)%1020-200
            y=(h*361)%H
            if 490<y<790:continue
            cv.line(f,(x,y),(x+93,y-16),(142,205,255),1,cv.LINE_AA)
        return cv.flip(f,1)
    q=(j-36)/38
    f=crop(textures[3],1.29-.20*q,360,670)
    h=int(638+55*q)
    burst=smooth((j-54)/16)
    for sign in (-1,1):
        x=int(360+sign*(515*max(0,1-(j-36)/18)+burst*110))
        def point(a,b):return (x+sign*a,h+int(.11*a)+b+int(burst*burst*a*.7))
        cv.line(f,point(22,0),point(480,0),(15,15,35),12,cv.LINE_AA)
        cv.line(f,point(35,-4),point(478,-4),(38,126,197),3,cv.LINE_AA)
        cv.fillConvexPoly(f,np.array([point(0,0),point(70,-15),point(57,0),point(70,15)]),(12,33,62),cv.LINE_AA)
        cv.fillConvexPoly(f,np.array([point(0,0),point(70,-15),point(57,0)]),(90,194,248),cv.LINE_AA)
    if j>=54:
        for k in range(120):
            a=k*2.4
            r=(52+k*5)*burst
            dx,dy=math.cos(a)*r,math.sin(a)*r
            x=int(360+dx);y=int(h+dy+70*burst*burst)
            cv.line(f,(x,y),(x-int(dx*.16),y-int(dy*.16)),(155,224,255),k%3+1,cv.LINE_AA)
        cv.convertScaleAbs(f,dst=f,alpha=1+.9*math.exp(-.38*(j-54)),beta=90*math.exp(-.31*(j-54)))
    return f

def render():
    with wave.open('duel.wav') as w:
        assert w.getframerate()==24000 and w.getnchannels()==1
        pcm=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(np.float32)/32768
    voice=pcm.reshape(-1,1000)
    rms=np.sqrt((voice*voice).mean(axis=1))
    env=np.convolve(rms,[.14,.62,.24],'same')
    freq=abs(np.fft.rfft(voice*np.hanning(1000)))
    rounding=np.convolve(freq[:,10:31].sum(axis=1)/(1+freq[:,10:150].sum(axis=1)),[.22,.56,.22],'same')
    stamp=lambda s:round(sum(float(v)*f for f,v in zip([3600,60,1],s.split(':')))*FPS)
    lines=Path("duel.ass").read_text(encoding="utf-8-sig").splitlines()
    cuts=[stamp(line.split(',')[1])-1 for line in lines if line.startswith("Dialogue:")]+[len(voice)-74]
    assert len(cuts)==7 and cuts[0]==0
    cmd=[get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pixel_format','bgr24','-s','720x1280','-r','24','-i','-','-i','duel.wav','-vf','ass=duel.ass','-af','loudnorm=I=-16:TP=-1.8:LRA=9','-ar','48000','-c:a','aac','-b:a','160k','-c:v','libx264','-preset','veryfast','-crf','15','-threads','4','-pix_fmt','yuv420p','-movflags','+faststart','Duel.mp4']
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as mov:
        for k,(start,end) in enumerate(zip(cuts,cuts[1:])):
            print(k,start,end,flush=True)
            volume=np.clip((env[start:end]-.008)/np.percentile(env[start:end],94),0,1)**.68
            for j,m in enumerate(volume):
                t=(start+j)/FPS
                f=face(k,t,j/(end-start),m,m*rounding[start+j])
                if np.sum(z==-500)>20:raise ValueError("Uncovered render pixels")
                mov.stdin.write(atmosphere(f,t,.5+.36*math.sin(t*4)+.14*math.sin(t*7)).tobytes())
        for j in range(74):mov.stdin.write(atmosphere(release(j),(cuts[-1]+j)/FPS,0).tobytes())
        mov.stdin.close()
        assert mov.wait()==0
if __name__=='__main__':
    if 'test' in sys.argv:review()
    else:render()
