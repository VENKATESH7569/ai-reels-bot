"""Re-time a saved captioned reel to a new performance. Never publish."""
import json
from pathlib import Path
import voice, music, audio_mix

def preview():
    script=json.loads(Path("saved/script.json").read_text(encoding="utf8"))
    work=Path("takes")
    work.mkdir(exist_ok=True)
    audio=voice.make_voice(script,str(work))
    starts=[]
    elapsed=0
    cut=0
    clips=[]
    for i,(sc,path) in enumerate(zip(script["scenes"],audio,strict=True)):
        if audio_mix.measure(path)[0] < -50:
            raise ValueError("Silent scene")
        end=sc["captions"][-1]["endMs"]/1000
        length=voice.duration(path)
        if end<=cut or length<0.65:
            raise ValueError("Invalid scene boundary")
        starts.append(elapsed)
        clip=f"takes/scene{i}.mp4"
        voice.run(["ffmpeg","-v","error","-y","-ss",str(cut),"-t",str(end-cut),"-i","saved/reel.mp4",
                   "-i",path,"-map","0:v","-map","1:a","-vf",f"setpts=(PTS-STARTPTS)*{length/(end-cut)},fps=30,tpad=stop_mode=clone:stop_duration=1",
                   "-t",str(length),"-c:v","libx264","-preset","veryfast","-crf","18","-c:a","aac","-b:a","192k",clip])
        clips.append("file 'scene%d.mp4'"%i)
        elapsed+=voice.duration(clip)
        cut=end
    Path("takes/concat.txt").write_text("\n".join(clips))
    voice.run(["ffmpeg","-v","error","-y","-f","concat","-i","takes/concat.txt","-c","copy","takes/joined.mp4"])
    music.compose(script,starts,elapsed,"takes/bed.wav",gentle=script["topic_title"] not in music.REVEALS)
    audio_mix.mix("takes/joined.mp4","takes/bed.wav","preview.mp4")
    level,peak=audio_mix.measure("preview.mp4")
    if not -21<=level<=-12 or peak>=0:
        raise ValueError("Invalid master levels")
    print("Preview",script["narrator"],len(audio),level,peak)

if __name__=="__main__":
    preview()
