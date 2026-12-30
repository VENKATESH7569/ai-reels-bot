import sys,base64,cv2,os
from pathlib import Path
import motion_clips as mc
shots={
2:"The adult warrior desperately tries to lift the huge wooden wheel out of the mud with both arms, his shoulders heave with strain but the wheel stays stuck, hair streams in the wind",
1:"The blue skinned charioteer Krishna pulls the reins of his galloping white horses. Dust billows. His yellow scarf and hair flutter",
4:"Two chariots pulled by teams of white horses race through the dust, arrows fly overhead",
6:"A torn red battle flag falls in slow motion fluttering as arrows streak past",
3:"Archer in gold armour with a blue scarf reels backwards under impact as sparks rain around him, arrow stays still, no blood",
0:"The heavy wheel strains and sinks deeper. Wet mud splashes, sunset dust swirls",
9:"Closeup of a solemn warrior lowering his head, eyes closing in anguish, long hair blowing in the wind",
8:"Camera tilts up from a lone chariot to the golden light of the sun, light rays pierce the clouds"}
if __name__=='__main__':
    root=Path(sys.argv[1])/'fall'
    for i,s in shots.items():
        dst=root/f'{i}.mp4'
        if dst.exists():continue
        data="data:image/jpeg;base64,"+base64.b64encode((root/f'{i}.jpg').read_bytes()).decode()
        tmp=root/'temp.mp4'
        print(i,flush=True)
        mc.wan_segment(data,s+". Historical anime, detailed painted shading. Keep the original designs.",4,str(tmp))
        v=cv2.VideoCapture(str(tmp))
        assert v.isOpened() and v.get(7)>=62
        v.release()
        os.replace(tmp,dst)
