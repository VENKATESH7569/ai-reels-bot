import subprocess as sp
from imageio_ffmpeg import get_ffmpeg_exe as ff
p=sp.run([ff(),"-hide_banner","-i","Abhimanyu.mp4","-vf","blackdetect=d=0.09:pix_th=0.09,freezedetect=d=0.5:n=-49dB","-af","volumedetect","-f","null","-"],capture_output=True,text=True)
print([x for x in p.stderr.splitlines() if any(k in x for k in ["Duration","Video:","Audio:","black_start","freeze_start","max_volume"])][:9])
sp.run([ff(),"-y","-loglevel","error","-i","Abhimanyu.mp4","-vf","fps=1/6,scale=189:336,tile=4x3","-frames:v","1","final.jpg"],check=True)
