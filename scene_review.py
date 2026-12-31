"""Review project-generated alternate shots against the source story."""
import base64
import json,hashlib
from pathlib import Path
import cv2 as cv
from epic_edit import review_art


def choose(script, sources, dest):
    dest.mkdir(exist_ok=True)
    for i, scene in enumerate(script['scenes']):
        parts=[]
        options=[]
        for folder in sources:
            src=folder/f'{i}.jpg'
            if not src.exists():
                continue
            if hashlib.sha256(src.read_bytes()).hexdigest() in set(script.get('rejected_art',[])):
                continue
            img=cv.imread(str(src))
            b=cv.imencode('.jpg',cv.resize(img,(450,800),interpolation=cv.INTER_AREA))[1]
            options.append(src)
            parts.extend([dict(text='Option '+str(len(options))),
                          dict(inlineData=dict(mimeType='image/jpeg',data=base64.b64encode(b).decode()))])
        if not options:
            continue
        question=("Select the strongest full shot and an optional different complementary closeup or setting for this story beat. "
                  "Reject incorrect limbs, weapons, clothing or cast and unrelated images. Do not invent an option. "
                  "A relevant detail like a face, place, or object can support the action. The main shot must show the central event or character. "
                  "If no main option fits return 0. Output JSON only, main and detail are INTEGER option numbers, 0 means unavailable. "
                  'Example {"main":1,"detail":0}. Story: '+script['topic_title']+'. '+scene['image_prompt']+' | '+scene['narration'])
        def valid(obj):
            return isinstance(obj,dict) and all(type(obj.get(k)) is int and 0<=obj[k]<=len(options) for k in ('main','detail'))
        try:
            result=review_art(question,valid,0,parts)
        except Exception as exc:
            print(i,type(exc).__name__)
            continue
        print(i,result)
        for key in ('main','detail'):
            j=result[key]
            if not j or (key=='detail' and j==result['main']):
                continue
            (dest/f'{key}{i}.jpg').write_bytes(options[j-1].read_bytes())


if __name__=='__main__':
    script=json.loads(Path('sample/script.json').read_text(encoding='utf8'))
    script['rejected_art']=json.loads(Path('review_exclusions.json').read_text())
    choose(script,
           [Path('art'),Path('angles')],Path('picked'))
