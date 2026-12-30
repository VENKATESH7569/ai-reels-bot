"""Optional free motion renderer for the existing project's Duel cast."""
import sys,base64,cv2,os
from pathlib import Path
import motion_clips as mc
jobs=[
(0,0,4,"Cinematic Japanese anime shot. The adult warrior Karna turns his head to the right, brows narrow with anger, looks down and raises his enormous curved gold longbow before him. Fine strands of brown hair flowing powerfully across his temple. Retain his sun emblem, mature anatomy and original face"),
(1,1,4,"Cinematic hand drawn historical anime. The adult archer Arjuna with white vertical tilak looks left with grief turning to determination. His black hair flies behind him. As the camera pulls out he raises a bow and draws an arrow to his cheek aiming left"),
(2,0,4,"Adult warrior Karna SPEAKS a short taunting question to his opponent, moving his lips articulately, one eyebrow lifts. His chin turns slightly, he ends with a grim half smile. He looks right the entire shot, his loose hair streams to the left. Shoulder-up intense Japanese anime character acting, elegant ink lines. Keep the golden sun headband and stubble."),
(3,1,5,"Grieving adult male Indian archer talks, speaking quietly with clear lip movements, his gaze briefly lowers. He then lifts his eyes to the left in fierce resolve, breathing in. Hair streams over his shoulder. Keep white tilak. Dramatic hand drawn cinematic anime cut, subtle camera arc."),
(4,0,5,"Close on the dark haired warrior with golden sun headband, he looks shocked, his eyes widen, he turns halfway away in regret, then speaks a pained question with his lips moving. An angry melancholy gaze to the right, a lock of hair whips across his forehead. Camera eases away revealing his shoulders. Hand drawn historical anime."),
(5,1,5,"Adult Indian warrior steps forward with blazing angry eyes and shouts a full sentence at the rival on his left. Clearly moving mouth and jaw, furrowed brows, eyes narrowing. Blue scarf and long dark hair streaming back. Camera tracks in to his furious face. High quality dramatic Japanese anime. Maintain his white tilak."),
(6,0,4,"Karna the stern male warrior in bronze armor speaks a defiant challenge with his mouth moving. Throws his shoulders back, long hair and crimson fabric flying wildly, camera sweeps slowly to a strong near profile looking to the right. Keep the golden sun crown. Cinematic anime."),
(7,1,4,"The young adult archer turns his gaze straight at his rival on the left and SPEAKS with fierce conviction, teeth bared then shouts a loud order with his mouth open. Intense wind in the black hair and blue fabric. His eyes narrow as he lunges forward. Japanese historical anime, retain white tilak."),
(8,4,3,"High speed tracking an ornate bronze arrow flying horizontally to the right through a fiery sunset sky, air rushing around it, clouds streaking past rapidly. Heroic Japanese anime action cut, keep arrow rigid, tip always at the right, smooth velocity."),
(9,3,3,"Two incredibly fast arrows shoot into frame from opposite sides and collide in midair just above the setting sun bursting into a spectacular shower of molten golden sparks. A shockwave blows sand outward. Epic war anime, vibrant streaking light trails, slow motion impact.")]

def generate(folder,ids):
    for k,n,seconds,prompt in jobs:
        if k not in ids:continue
        dst=folder/f"move{k}.mp4"
        if dst.exists():continue
        data="data:image/jpeg;base64,"+base64.b64encode((folder/f"cast/{n}.jpg").read_bytes()).decode()
        print(k,flush=True)
        tmp=folder/f"pending{k}.mp4"
        mc.wan_segment(data,prompt,seconds,str(tmp))
        cap=cv2.VideoCapture(str(tmp))
        assert cap.isOpened() and cap.get(7)/cap.get(5)>=seconds-.15
        cap.release()
        os.replace(tmp,dst)
if __name__=="__main__": generate(Path(sys.argv[1]),list(map(int,sys.argv[2:])) or range(10))
