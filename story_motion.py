"""Offline inference and joint animation on the GitHub CPU runner."""
import hashlib
import math
import os
from functools import lru_cache
from pathlib import Path
import re
import subprocess

import cv2 as cv
import numpy as np
import requests

WEIGHTS={
    "pose.task":("https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task","5134a3aad27a58b93da0088d431f366da362b44e3ccfbe3462b3827a839011b1"),
    "seg.onnx":("https://huggingface.co/BritishWerewolf/U-2-Netp/resolve/7112208dbac3a3642496c8d54e2f0f9bb3dc1dc8/onnx/model.onnx","309c8469258dda742793dce0ebea8e6dd393174f89934733ecc8b14c76f4ddd8"),
    "animal.tflite":("https://huggingface.co/litert-community/RTMPose-Animal-AP10K-LiteRT/resolve/1daee634c9db6889268124735374e6a9c1c2fc7b/rtm_animal_fp16.tflite","7fbfc03239cebc1f657efab722849bc9b30d36d3d4371118aed2aaf4041e742f")
}

@lru_cache(None)
def weight(name):
    url,digest=WEIGHTS[name]
    file=Path(os.getenv("MOTION_MODELS",Path.home()/".cache/story-motion"))/name
    file.parent.mkdir(parents=True,exist_ok=True)
    if not file.exists() or hashlib.sha256(file.read_bytes()).hexdigest()!=digest:
        r=requests.get(url,timeout=(10,60))
        r.raise_for_status()
        if hashlib.sha256(r.content).hexdigest()!=digest:
            raise ValueError("Invalid pose model checksum")
        file.write_bytes(r.content)
    return str(file)

@lru_cache(None)
def people():
    import mediapipe as mp
    v=mp.tasks.vision
    options=v.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=weight("pose.task")),
            num_poses=3,min_pose_detection_confidence=.32,min_pose_presence_confidence=.4,output_segmentation_masks=True)
    return v.PoseLandmarker.create_from_options(options)

@lru_cache(None)
def animals():
    from ai_edge_litert.interpreter import Interpreter
    import onnxruntime as ort
    opt=ort.SessionOptions()
    opt.intra_op_num_threads=2
    seg=ort.InferenceSession(weight("seg.onnx"),opt,providers=["CPUExecutionProvider"])
    net=Interpreter(model_path=weight("animal.tflite"),num_threads=2)
    net.allocate_tensors()
    return seg,net

def human_pose(rgb):
    import mediapipe as mp
    result=people().detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(rgb)))
    h,w=rgb.shape[:2]
    for pts,m in zip(result.pose_landmarks,result.segmentation_masks or []):
        yield np.array([(p.x*w,p.y*h,min(p.visibility,p.presence)) for p in pts]),m.numpy_view().squeeze().copy()

def animal_pose(rgb):
    seg,net=animals()
    h,w=rgb.shape[:2]
    a=((cv.resize(rgb,(320,320))/255-[.485,.456,.406])/[.229,.224,.225]).astype("float32")
    m=seg.run(None,{seg.get_inputs()[0].name:a.transpose(2,0,1)[None]})[0].squeeze()
    mask=cv.resize(m,(w,h))
    x,y,b,c=cv.boundingRect((mask>.55).astype("uint8"))
    if min(b,c)<60 or b*c>.92*w*h:
        return
    x0,y0=max(0,x-18),max(0,y-18)
    crop=rgb[y0:y+c+18,x0:x+b+18]
    a=((cv.resize(crop,(256,256))-[123.675,116.28,103.53])/[58.395,57.12,57.375]).astype("float32")
    net.set_tensor(net.get_input_details()[0]["index"],a.transpose(2,0,1)[None])
    net.invoke()
    sx,sy=[net.get_tensor(q["index"])[0] for q in net.get_output_details()]
    pts=np.column_stack((x0+sx.argmax(1)*crop.shape[1]/512,y0+sy.argmax(1)*crop.shape[0]/512,
                         np.minimum(sx.max(1),sy.max(1))))
    yield pts,mask

def action(scene):
    text=scene.get("image_prompt","").lower()
    for name,pat in [
        ("dance","danc|tandav"),("jump","leap|jump|fly|flying|soar|dives|spring"),
        ("lift","lift|rais|pull|rescue|reach|break|expand|draws"),
        ("bow","bowing|praying|prayer|kneel|folded hands|blessing|surrender")]:
        if re.search(pat,text):
            return name
    return "gesture"

def bones(pts,mask,animal,act):
    h,w=mask.shape
    def visible(i):
        x,y,s=pts[i]
        return s>=(.37 if animal else .59) and 0<x<w and 0<y<h
    def inside(p):
        x,y=np.rint(p).astype(int)
        return 0<x<w and 0<y<h and mask[y,x]>.38
    if animal:
        if visible(3) and visible(0) and visible(1):
            yield "head",pts[3,:2],(pts[0,:2]+pts[1,:2])/2
        if act not in ("jump","dance"):return
        pairs=[("leg",6,7),("leg",9,10)]
    else:
        if visible(11) and visible(12) and visible(0):
            neck=(pts[11,:2]+pts[12,:2])/2
            nose=pts[0,:2]
            if nose[1]<neck[1]-15:
                yield "head",neck*.75+nose*.25,nose
        pairs=[("arm",13,15),("arm",14,16)]
        if act in ("jump","dance"):
            pairs.extend([("leg",25,27),("leg",26,28)])
    for name,i,j in pairs:
        if visible(i) and visible(j) and all(inside(k) for k in np.linspace(pts[i,:2],pts[j,:2],5)):
            yield name,pts[i,:2],pts[j,:2]

def make_rig(rgb,scene):
    h,w=rgb.shape[:2]
    act=action(scene)
    is_animal=bool(re.search(r"\b(elephants?|gajendra|boar|varaha|cows?|cattle|deer|tortoise|lion|horses?)\b",scene.get("image_prompt",""),re.I))
    if not scene.get("characters") and not is_animal and not re.search("krishna|hanuman|shiva|vishnu|rama|deity|boy|girl|man |woman|sage|king|goddess|child",scene.get("image_prompt",""),re.I):
        return []
    for animal in ([True,False] if is_animal else [False]):
        parts=[]
        occupied=np.zeros((h,w),np.uint8)
        for pts,mask in (animal_pose(rgb) if animal else human_pose(rgb)):
            for name,p,q in bones(pts,mask,animal,act):
                length=np.linalg.norm(q-p)
                if not .045*w<length<.53*w:continue
                radius=int(length*(.85 if name=="head" else .33))
                region=np.zeros_like(occupied)
                end=q+(q-p)*(.55 if name=="head" else .23)
                base=p+(q-p)*(.60 if name=="head" else .1)
                cv.line(region,tuple(base.astype(int)),tuple(end.astype(int)),255,2*radius)
                region[mask<.57]=0
                region=cv.morphologyEx(region,cv.MORPH_CLOSE,np.ones((5,5),np.uint8))
                area=cv.countNonZero(region)
                if area<.002*w*h or area>.26*w*h or cv.countNonZero(region&occupied)>.14*area:continue
                # Keep only the connected segment containing the detected endpoint.
                _,labels=cv.connectedComponents(region)
                k=labels[int(q[1]),int(q[0])]
                if not k:continue
                region[labels!=k]=0
                if cv.countNonZero(region)<.002*w*h:continue
                occupied|=region
                parts.append((name,p,q,region))
        if parts:return parts
    return []

def prepare(rgb,parts):
    layers=[]
    bg=rgb.copy()
    for name,p,q,region in parts:
        x,y,w,h=cv.boundingRect(region)
        pad=int(.17*max(w,h))+8
        x0,y0=max(0,x-pad),max(0,y-pad)
        roi=np.s_[y0:y+h+pad,x0:x+w+pad]
        mask=region[roi]
        # Inpaint the thin area that becomes exposed as a rigid segment rotates.
        ring=cv.dilate(mask,np.ones((5,5),'uint8'))-cv.erode(mask,np.ones((pad*2+1,pad*2+1),'uint8'))
        bg[roi]=cv.inpaint(bg[roi],ring,4,cv.INPAINT_TELEA)
        alpha=cv.GaussianBlur(mask,(9,9),2)
        layers.append((name,tuple((p-[x0,y0]).tolist()),1 if q[0]>p[0] else -1,roi,rgb[roi].copy(),alpha))
    return bg,layers

def pose(bg,layers,act,u,seconds):
    frame=bg.copy()
    phase=seconds*2*math.pi
    curve=math.sin(math.pi*u)**2
    beat=math.sin(phase*1.25)
    for name,p,direction,roi,part,alpha in layers:
        if name=="head":
            angle={"bow":-7*curve,"lift":5*curve,"jump":4*curve,"dance":4*beat}.get(act,3*math.sin(phase*.46))*direction
        else:
            angle={"lift":10*curve,"bow":-3*curve,"dance":10*beat,"jump":11*curve}.get(act,6*math.sin(phase*.38))*direction
            if name=="leg":angle*=-.85
        mat=cv.getRotationMatrix2D(p,angle,1)
        size=(part.shape[1],part.shape[0])
        a=cv.warpAffine(alpha,mat,size).astype("float32")/255
        frame[roi]=cv.blendLinear(cv.warpAffine(part,mat,size),frame[roi],a,1-a)
    return frame

def render(source,target,scene,frames,fps,ffmpeg="ffmpeg"):
    if os.getenv("AUTO_CHARACTER_MOTION")!="1":return False
    from PIL import Image
    with Image.open(source) as im:
        rgb=np.asarray(im.convert("RGB").resize((720,1280),Image.Resampling.LANCZOS))
    parts=make_rig(rgb,scene)
    if not parts:return False
    bg,layers=prepare(rgb,parts)
    act=action(scene)
    cmd=[ffmpeg,"-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","720x1280","-r",str(fps),
         "-i","pipe:0","-an","-c:v","libx264","-preset","veryfast","-crf","15","-pix_fmt","yuv420p",str(target)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for frame in range(frames):
            p.stdin.write(pose(bg,layers,act,frame/max(1,frames-1),frame/fps).tobytes())
        p.stdin.close()
        if p.wait():raise RuntimeError("Automatic animation encode failed")
    scene["motion"]={"action":act,"joints":[b[0] for b in parts]}
    print("[motion]",act,scene["motion"]["joints"])
    return True


def require_motion(scenes,cache=None):
    count=sum(scene.get("camera_renderer") in ("articulated","auto-articulated") for scene in scenes)
    print("[motion] articulated scenes",count,"of",len(scenes))
    if count:
        return count
    # Leave the story and establishing shots intact, but don't loop over the
    # same unriggable poses when the next IST attempt restores its checkpoint.
    order=sorted(range(len(scenes)),key=lambda i:(not scenes[i].get("characters"),action(scenes[i])=="gesture"))
    if cache:
        for i in order[:3]:
            (cache/f"{i}.retry").touch()
    raise RuntimeError("No usable character joints. Retry with fresh character artwork.")
