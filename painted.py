"""Full-frame painted timeline. No shadow layers, no downloaded sound."""
from pathlib import Path
import ctypes as ct
import hashlib
import math
import os
import shutil
import subprocess as sp
import sys

import cv2 as cv
import numpy as np


def ffmpeg():
    if shutil.which('ffmpeg'):
        return 'ffmpeg'
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


class Stage:
    def __init__(self, root):
        src = str(Path(__file__).with_name('painted_stage.cpp').resolve())
        dll = (root/('paint.dll' if os.name=='nt' else 'paint.so')).resolve()
        compiler = [sys.executable,'-m','ziglang','c++','-nostdlib++'] if os.name=='nt' else ['g++','-fPIC']
        sp.run([*compiler,'-O3','-std=c++17','-shared',src,'-o',str(dll)],check=True)
        self.draw = ct.CDLL(str(dll)).portrait
        self.draw.argtypes = [ct.c_void_p]*4+[ct.c_int,ct.c_void_p]
        self.draw.restype = None
        self.z = np.empty((1280,720),np.float32)

    def load(self, path):
        from cinema_light import relight
        image=cv.resize(cv.imread(str(path)),(720,1280),interpolation=cv.INTER_LANCZOS4)
        self.depth=self.depth_map(image)
        self.image=relight(image,self.depth)

    @staticmethod
    def depth_map(image):
        import depth_camera
        session=depth_camera.model()
        q=cv.resize(image,(322,574),interpolation=cv.INTER_AREA)[:,:,::-1]/255
        q=((q-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype('float32')
        z=session.run(None,{session.get_inputs()[0].name:q})[0].squeeze()
        lo,hi=np.percentile(z,[.5,99.7])
        if not np.isfinite(z).all() or hi-lo<1e-5:
            raise ValueError('Invalid depth map')
        return cv.resize(np.uint8(np.clip((z-lo)/(hi-lo),0,1)*255),(720,1280))

    def frame(self, i, u, t):
        # Project the original art into the moving depth mesh. No portrait-specific facial rig.
        direction = 1 if i%2==0 else -1
        v = u*u*(3-2*u)
        arc=math.sin(math.pi*u)
        zoom=1.068+.105*(v if direction>0 else 1-v)+.014*arc
        args=np.array([t,0,0,0,0,direction*(.36*v-.18),.045*arc,
                       zoom,360+direction*(v-.5)*50,551-16*arc,0],np.float32)
        out=np.empty_like(self.image)
        self.draw(self.image.ctypes.data,self.depth.ctypes.data,out.ctypes.data,
                  self.z.ctypes.data,5,args.ctypes.data)
        mask=self.z==-500
        if mask.any():
            out[mask]=self.image[mask]
        return out


def portrait(im):
    h,w=im.shape[:2]
    cw,ch=min(w,round(h*9/16)),min(h,round(w*16/9))
    return cv.resize(im[(h-ch)//2:(h-ch)//2+ch,(w-cw)//2:(w-cw)//2+cw],(720,1280),interpolation=cv.INTER_CUBIC)


def sequence(stage, art, seconds, i, start, take=None, alternate=None, fps=24):
    n=round(seconds*fps)
    if n<2:
        raise ValueError('Empty segment')
    video=[]
    if take:
        cap=cv.VideoCapture(str(take))
        rate=cap.get(5)
        while len(video)<181:
            ok,f=cap.read()
            if not ok:
                break
            video.append(f)
        cap.release()
        if not 10<=rate<=60 or not 10<=len(video)<=180:
            raise ValueError('Incomplete reviewed take')
    moving=min(n,round(len(video)*fps/rate)) if video else 0
    if moving and n-moving<fps:
        moving=n
    remaining=n-moving
    use_alt=alternate is not None and remaining>=fps*4
    split=remaining//2 if use_alt else remaining
    if remaining:
        stage.load(art)
    previous=None
    if moving:
        from cinema_light import relight
        # Sample depth through the take, then interpolate between keyframes.
        step=max(1,round(rate/3))
        keys=sorted(set(range(0,len(video),step))|{len(video)-1})
        maps={k:stage.depth_map(portrait(video[k])) for k in keys}
        side=None
    for j in range(n):
        t=start+j/fps
        if j<moving:
            pos=j*(len(video)-1)/(moving-1)
            k=int(pos)
            b=min(len(video)-1,k+1)
            im=cv.addWeighted(video[k],1-(pos-k),video[b],pos-k,0)
            lo=max(q for q in keys if q<=pos)
            hi=min(q for q in keys if q>=pos)
            mix=(pos-lo)/max(1,hi-lo)
            depth=cv.addWeighted(maps[lo],1-mix,maps[hi],mix,0)
            im=portrait(im)
            if side is None:
                side=1 if im[:426,:360].mean()>im[:426,360:].mean() else -1
            im=relight(im,depth,side)
        else:
            at=j-moving
            if use_alt and at==split:
                stage.load(alternate)
            second=at>=split
            u=(at-split if second else at)/max(1,(remaining-split if second else split)-1)
            im=stage.frame(i+int(second),u,t)
        for k in range(35):
            x=int((k*199+math.sin(t*1.3+k)*24+t*(15+k%7))%720)
            y=int((k*517-t*(37+k%18))%1280)
            if x<130 or x>590 or y>890:
                cv.circle(im,(x,y),1+(k%9==0),(103,190,246),-1,cv.LINE_AA)
        im=cv.convertScaleAbs(im,alpha=1+.018*math.sin(t*3.2),beta=1)
        cut=j==moving or (use_alt and j==moving+split)
        yield im if previous is None or cut else cv.addWeighted(im,.84,previous,.16,0)
        previous=im


def encode(frames, dest, fps=24, extra=()):
    cmd=[ffmpeg(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','720x1280',
         '-r',str(fps),'-i','-',*extra,'-c:v','libx264','-preset','veryfast','-crf','16',
         '-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
    with sp.Popen(cmd,stdin=sp.PIPE) as p:
        try:
            for im in frames:
                p.stdin.write(im.tobytes())
        finally:
            p.stdin.close()
        if p.wait():
            raise RuntimeError('Painted render failed')

def validate(root, n):
    missing=[]
    import json
    exclusions=set(json.loads(Path(__file__).with_name('review_exclusions.json').read_text()))
    checks=set()
    for i in range(n):
        path=root/f'main{i}.jpg'
        if not path.is_file():
            missing.append(i+1)
            continue
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        image=cv.imread(str(path))
        if (image is None or image.shape[0]<896 or image.shape[1]<512 or
                abs(image.shape[1]/image.shape[0]-9/16)>.04 or digest in checks or digest in exclusions):
            missing.append(i+1)
        else:
            checks.add(digest)
    if missing:
        raise RuntimeError(f'Painted story held. Missing, invalid or duplicate scene artwork: {missing}. Retry before publishing.')


def shot(root, i):
    art=root/f'main{i}.jpg'
    alt=root/f'detail{i}.jpg'
    take=next((root/f'{kind}{i}.mp4' for kind in ('wan','rig')
               if (root/f'{kind}{i}.mp4').exists()),None)
    return art,take,alt if alt.is_file() else None


def render(script, timings, folder, reviewed_frames=None):
    import cloud_animation
    import epic_edit
    root=Path(folder)
    scenes=script['scenes']
    if len(timings)!=len(scenes) or not timings or any(not .4<=t<=30 for t in timings):
        raise ValueError('Invalid painted timeline')
    if reviewed_frames is None:
        cache=epic_edit.collect(script,timings,root)
    else:
        if len(reviewed_frames)!=len(scenes):
            raise ValueError("Missing reviewed scene")
        cache=root/'reviewed'
        cache.mkdir()
        for i,src in enumerate(reviewed_frames):
            shutil.copyfile(src,cache/f'main{i}.jpg')
    validate(cache,len(scenes))
    stage=Stage(root)
    posters=[]
    start=0
    for i,(scene,seconds) in enumerate(zip(scenes,timings)):
        art,take,alt=shot(cache,i)
        path=root/f'source-{i}.mp4'
        poster=root/f'clipref-{i}.jpg'
        fps=30
        n=round(seconds*fps)
        print('[painted]',i, 'motion' if take else 'depth',flush=True)
        try:
            encode(sequence(stage,art,seconds,i,start,take,alt,fps),path,fps)
            cloud_animation.inspect(path,poster,n)
        except (ValueError,RuntimeError,cv.error):
            if not take:
                raise
            take=None
            encode(sequence(stage,art,seconds,i,start,None,alt,fps),path,fps)
            cloud_animation.inspect(path,poster,n)
        scene['edit']='painted-'+('wan' if take and take.name.startswith('wan') else 'rig' if take else 'depth')
        scene['clip_source']=dict(url='project:painted.py',license='original',
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),seconds=seconds,
            frames=n,action=scene['image_prompt'],edit=scene['edit'])
        posters.append(str(poster))
        start+=seconds
    script['treatment']='cinema_light'
    script['animation_style']='painted-epic'
    script['animation_engine']='project-painted'
    return posters
