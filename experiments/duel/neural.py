"""Run Ditto in CPU-only mode using the two fixed project cast crops."""
from pathlib import Path
import cv2 as cv, numpy as np, sys, subprocess as sp, wave
import onnxruntime as ort
import torch
from scipy.signal import resample_poly

torch.set_num_threads(2)
np.random.seed(113)
cv.setNumThreads(1)
native=ort.InferenceSession
def session(path,**kw):
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=3
    opts.inter_op_num_threads=1
    opts.graph_optimization_level=ort.GraphOptimizationLevel.ORT_ENABLE_EXTENDED
    return native(path,sess_options=opts,providers=['CPUExecutionProvider'])
ort.InferenceSession=session
REV='e4a2f60328ee7c32af585ac4b3cce299e4c8e254'
def model(name):
    p=Path(name+'.onnx')
    if not p.exists():
        sp.run(['curl','--retry','3','-fsSL','https://huggingface.co/digital-avatar/ditto-talkinghead/resolve/'+REV+'/ditto_onnx/'+p.name,'-o',str(p)],check=True)
    print(name,p.stat().st_size)
    return dict(model_path=str(p),device='cpu')
def crop(i):
    a=cv.imread(f'cast/{i%2}.jpg')
    top=[25,78][i%2]
    # Explicit portrait bounds so no photographic face detector is needed.
    return cv.resize(a[top:top+864],(256,256),interpolation=cv.INTER_AREA)[:,:,::-1].transpose(2,0,1).copy()[None].astype('float32')/255
def drive():
    from core.atomic_components.wav2feat import Wav2Feat
    from core.atomic_components.condition_handler import ConditionHandler
    from core.atomic_components.audio2motion import Audio2Motion
    from core.atomic_components.motion_stitch import MotionStitch
    from core.models.motion_extractor import MotionExtractor
    Path('poses').mkdir(exist_ok=True)
    hub=Wav2Feat(model('hubert'))
    extractor=MotionExtractor(**model('motion_extractor'))
    motion=Audio2Motion(dict(**model('lmdm_v0.4_hubert'),motion_feat_dim=265,audio_feat_dim=1103,seq_frames=80))
    for i in range(6):
        with wave.open(f'audio/takes/{i}.wav') as w:
            assert w.getnchannels()==1 and w.getsampwidth()==2
            rate=w.getframerate()
            pcm=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype('float32')/32768
        x=extractor(crop(i))
        info={'x_s_info_lst':[x],'sc':x['kp'].flatten(),'eye_open_lst':[np.full((1,2),.31,np.float32)],'eye_ball_lst':[np.zeros((1,6),np.float32)]}
        cond=ConditionHandler()
        cond.setup(info,[0,5,6,0,4,0][i])
        aud=hub.wav2feat(resample_poly(pcm,16000,rate).astype('float32'),sr=16000)
        motion.setup(x,sampling_timesteps=20,overlap_v2=10)
        seq=None
        for start in range(0,len(aud),70):
            a=aud[start:start+80]
            a=np.pad(a,((0,80-len(a)),(0,0)),mode='edge')
            seq=motion(cond(a,start)[None].astype('float32'),seq)
            if start+80>=len(aud):break
        ds=motion.cvt_fmt(seq[:,:len(aud)])
        stitch=MotionStitch(model('stitch_network'))
        stitch.setup(N_d=len(ds),x_s_info=x,d0=ds[0])
        pts=np.array([stitch(x,d) for d in ds])
        assert np.isfinite(pts).all() and np.std(pts[:,1],axis=0).max()>.0001
        np.savez(f'poses/{i}.npz',pts=pts,exp=seq[0,:len(aud),202:],energy=pcm)
        print(i,pts.shape)
def render():
    from core.models.warp_network import WarpNetwork
    from core.models.decoder import Decoder
    from core.models.appearance_extractor import AppearanceExtractor
    Path("film").mkdir(exist_ok=True)
    feature=AppearanceExtractor(**model('appearance_extractor'))
    try:warp=WarpNetwork(**model('warp_network_ori'))
    except Exception as e:
        print(str(e)[:300]);warp=WarpNetwork(**model('warp_network'))
    decode=Decoder(**model('decoder'))
    for i in range(6):
        f=feature(crop(i))
        pts=np.load(f'poses/{i}.npz')['pts']
        for j,(a,b) in enumerate(pts[::2]):
            if len(sys.argv)>2:
                if j%10!=int(sys.argv[2]):continue
            if Path(f"film/{i}-{j*2:03d}.jpg").is_file():continue
            im=decode(warp(f,a,b))
            assert cv.imwrite(f"film/{i}-{j*2:03d}.jpg",im[:,:,::-1].astype(np.uint8),[cv.IMWRITE_JPEG_QUALITY,96])
        print('Rendered',i,len(pts))
if __name__=='__main__':{'drive':drive,'render':render}[sys.argv[1]]()
