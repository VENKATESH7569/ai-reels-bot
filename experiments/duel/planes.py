import cv2 as cv, numpy as np, onnxruntime as ort
from pathlib import Path
session=ort.InferenceSession('depth.onnx',providers=['CPUExecutionProvider'])
for p in Path('memory').glob('*.jpg'):
    a=cv.imread(str(p))
    q=cv.resize(a,(322,574),interpolation=cv.INTER_AREA)[:,:,::-1]/255
    q=((q-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype('float32')
    d=session.run(None,{session.get_inputs()[0].name:q})[0].squeeze()
    lo,hi=np.percentile(d,[.5,99.7])
    d=cv.resize(np.clip((d-lo)/(hi-lo),0,1),(720,1280))
    cv.imwrite(str(p.with_suffix('.png')),np.uint8(d*255))
    print(p,d.min(),d.max())
