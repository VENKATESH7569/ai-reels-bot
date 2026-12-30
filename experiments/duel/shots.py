import math,cv2 as cv,numpy as np,wave
W,H=720,1280
def smooth(x):
 x=max(0,min(1,x));return x*x*(3-2*x)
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

def read():
    with wave.open('duel.wav','rb') as a:
        assert (a.getframerate(),a.getnchannels())==(24000,1)
        return np.frombuffer(a.readframes(a.getnframes()),'<i2').astype(np.float32)/32768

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
