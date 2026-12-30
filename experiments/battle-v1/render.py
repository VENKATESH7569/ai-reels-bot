import json,subprocess as sp
from pathlib import Path
from imageio_ffmpeg import get_ffmpeg_exe
def stamp(ms):
 n=round(ms/10)
 return f"0:{n//6000:02}:{n//100%60:02}.{n%100:02}"
s=json.loads(Path("input/script.json").read_text(encoding="utf8"))
header="""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 0
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Spoken,Nirmala UI,51,&H00F4FAFF,&H00000000,&H30140710,&H66190F28,-1,0,0,0,100,100,0,0,3,9,0,2,55,55,216,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
with open("speech.ass","w",encoding="utf-8-sig") as f:
 f.write(header)
 last=0
 for scene in s["scenes"]:
  for p in scene["captions"]:
   a,b=p["startMs"],p["endMs"]
   assert a>=last-40 and a<b
   last=b
   f.write(f"Dialogue: 0,{stamp(a)},{stamp(b)},Spoken,,0,0,0,,{p['text']}\n")
assert abs(last-75960)<100
with sp.Popen(["Battle.exe"],stdout=sp.PIPE) as p:
 sp.run([get_ffmpeg_exe(),"-hide_banner","-loglevel","error","-y","-f","rawvideo","-s","432x768","-pix_fmt","rgb24","-r","24","-i","pipe:0","-i","input/reel.mp4","-map","0:v","-map","1:a:0","-vf","scale=720:1280:flags=lanczos,ass=speech.ass","-c:v","libx264","-crf","18","-threads","4","-preset","veryfast","-pix_fmt","yuv420p","-c:a","copy","-t","75.96","-movflags","+faststart","Abhimanyu.mp4"],stdin=p.stdout,check=True)
 assert p.wait()==0

