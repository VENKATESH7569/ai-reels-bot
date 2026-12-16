"""Local Depth Anything V2 Small. Translate a camera past two depth planes."""
import hashlib
import os
from pathlib import Path
import subprocess
import requests

URL="https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/4472b7362082ad9968fee890ca0f1e5aca36b93d/onnx/model.onnx"
DIGEST="afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c"
_session=None
_disabled=False


def model():
    global _session
    if _session is None:
        import onnxruntime as ort
        path=Path(os.getenv("DEPTH_MODEL",str(Path.home()/".cache/reel-depth/small.onnx")))
        if not path.exists():
            path.parent.mkdir(parents=True,exist_ok=True)
            response=requests.get(URL,timeout=(8,45))
            response.raise_for_status()
            if hashlib.sha256(response.content).hexdigest()!=DIGEST:
                raise ValueError("Unexpected depth weights")
            path.write_bytes(response.content)
        if hashlib.sha256(path.read_bytes()).hexdigest()!=DIGEST:
            raise ValueError("Depth checksum mismatch")
        opts=ort.SessionOptions()
        opts.intra_op_num_threads=3
        _session=ort.InferenceSession(str(path),opts,providers=["CPUExecutionProvider"])
    return _session


def layers(rgb):
    import cv2 as cv
    import numpy as np
    session=model()
    resized=cv.resize(rgb,(294,518),interpolation=cv.INTER_AREA)/255.
    tensor=((resized-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype("float32")
    depth=session.run(None,{session.get_inputs()[0].name:tensor})[0].squeeze()
    lo,hi=np.percentile(depth,[3,97])
    if not np.isfinite(depth).all() or hi-lo<1e-5:
        return None
    z=np.clip((depth-lo)/(hi-lo)*255,0,255).astype("uint8")
    _,mask=cv.threshold(z,0,255,cv.THRESH_OTSU)
    if not .12 < mask.mean()/255 < .85:
        return None
    mask=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((5,5),np.uint8))
    h,w=rgb.shape[:2]
    mask=cv.resize(mask,(w,h),interpolation=cv.INTER_LINEAR)
    # Only a narrow strip can be revealed behind the foreground as the camera moves.
    ring=cv.dilate(mask,np.ones((5,5),np.uint8))-cv.erode(mask,np.ones((27,27),np.uint8))
    bg=cv.inpaint(rgb,ring,3,cv.INPAINT_NS)
    alpha=cv.GaussianBlur(mask,(9,9),2)
    return bg,alpha


def render(source,target,move,frames,fps,ffmpeg="ffmpeg"):
    global _disabled
    if _disabled or os.getenv("DEPTH_CAMERA","1")=="0":
        return False
    try:
        import cv2 as cv
        import numpy as np
        from PIL import Image
        with Image.open(source) as im:
            rgb=np.asarray(im.convert("RGB"))
        planes=layers(rgb)
        if planes is None:
            return False
        bg,mask=planes
        h,w=rgb.shape[:2]
        cmd=[ffmpeg,"-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}",
             "-r",str(fps),"-i","pipe:0","-an","-c:v","libx264","-preset","veryfast","-crf","15",
             "-pix_fmt","yuv420p",str(target)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
            for i in range(frames):
                t=i/max(1,frames-1)
                u=t*t*(3-2*t)
                if move in ("pan_left","zoom_out"):
                    u=1-u
                pan=move in ("pan_left","pan_right")
                def project(plane,near):
                    # Same translation and focal length, reduced displacement for distant objects.
                    scale=1.04+(0 if pan else .035*u)
                    shift=(u-.5)*w*(.030 if pan else .014)*(1 if near else .55)
                    mat=np.array([[scale,0,w*(1-scale)/2-shift],[0,scale,h*(1-scale)/2]])
                    return cv.warpAffine(plane,mat,(w,h),flags=cv.INTER_LINEAR)
                a=project(mask,True).astype("float32")/255
                frame=cv.blendLinear(project(rgb,True),project(bg,False),a,1-a)
                process.stdin.write(frame.tobytes())
            process.stdin.close()
            if process.wait(timeout=45):
                raise RuntimeError("Depth encode failed")
        print("[camera] depth render",move,frames)
        return True
    except Exception as exc:
        print("[camera] standard movement fallback:",type(exc).__name__)
        _disabled=True
        return False
