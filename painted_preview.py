"""Offline project re-edit from the saved source narration, timing and reviewed art."""
import argparse
import json
import os
from pathlib import Path

from painted import Stage, sequence, encode, shot, validate


def timestamp(ms):
    n=round(ms/10)
    return f'0:{n//6000:02}:{n//100%60:02}.{n%100:02}'


def subtitles(scenes):
    font='Nirmala UI' if os.name=='nt' else 'Noto Sans Telugu'
    data=f"""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: D,{font},52,&H00F1FAFF,&H00000000,&H25150410,&H55150710,-1,0,0,0,100,100,0,0,1,4,2,2,56,66,245,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    for sc in scenes:
        for cue in sc['captions']:
            text=cue['text'].replace('{','').replace('}','').replace('\n',' ')
            data+=f"Dialogue: 0,{timestamp(cue['startMs'])},{timestamp(cue['endMs'])},D,,0,0,0,,{text}\n"
    return data


def preview(work):
    os.chdir(work)
    data=json.loads(Path('script.json').read_text(encoding='utf8'))
    scenes=data['scenes']
    assets=Path('reviewed')
    validate(assets,len(scenes))
    stage=Stage(Path('.'))
    Path('painted.ass').write_text(subtitles(scenes),encoding='utf-8-sig')
    edges=[round(sc['captions'][0]['startMs']*.024) for sc in scenes]+[round(data['duration_seconds']*24)]
    edges[0]=0
    def frames():
        for i,(start,end) in enumerate(zip(edges,edges[1:])):
            art,take,alt=shot(assets,i)
            print(i,start,end,art,take,alt,flush=True)
            yield from sequence(stage,art,(end-start)/24,i,start/24,take,alt)
    encode(frames(),'Painted-Preview.mp4',extra=['-i','reel.mp4','-map','0:v','-map','1:a:0',
           '-c:a','copy','-vf','ass=painted.ass'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work')
    preview(parser.parse_args().work)
