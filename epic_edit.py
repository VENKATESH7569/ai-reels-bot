"""Optional cutaways over a complete, validated performance. Never publishes."""
import base64
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import cv2 as cv
import numpy as np


def order(n):
    # Cover, climax, reaction, then fill in intervening beats.
    return list(dict.fromkeys([0, n-2, n//2, n-1, *range(n)]))


def prompt(script, scene, i):
    from images import cast_details
    view = ("Low-angle medium action shot", "Wide establishing shot",
            "Intimate reaction with the decisive object visible")[i % 3]
    return ("Hand-painted epic Indian historical anime. Intricate ink linework, believable "
            "anatomy, bronze rim light, deep indigo shadows, rich fabric and atmospheric depth. "
            f"{view}. {script['topic_title']}. {scene['image_prompt']}. "
            f"{cast_details(script, scene)}. Keep faces and gestures in the central two thirds. "
            "Single vertical composition, no lettering, borders, gore or modern objects.")


def gather(root):
    # Isolated process with a hard deadline. Only completed, reviewed files are promoted.
    import images
    import motion_clips as mc
    import story_motion
    from portrait_model import PortraitModel
    script, timings = json.loads((root/'brief.json').read_text(encoding='utf8'))
    scenes = script['scenes']
    model = PortraitModel(os.environ['CF_ACCOUNT_ID'], os.environ['CF_API_TOKEN'])
    paths = [root/f'art{i}.jpg' for i in range(len(scenes))]
    ranked = order(len(scenes))
    accepted = []
    for pos in range(0, len(ranked), 2):
        group = []
        for i in ranked[pos:pos+2]:
            sc = scenes[i]
            seed = int(hashlib.sha256(sc['image_prompt'].encode()).hexdigest()[:7], 16)
            if model.draw(sc, prompt(script, sc, i), str(paths[i]), seed):
                group.append(i)
        if not group:
            break
        try:
            approved = images.reviewed(script, group, paths)
        except Exception as exc:
            print('[edit] illustration review unavailable', type(exc).__name__)
            break
        for i in group:
            if i in approved:
                model.remember(scenes[i], paths[i])
                paths[i].replace(root/f'approved{i}.jpg')
                accepted.append(i)
    wan = True
    for i in accepted:
        art = root/f'approved{i}.jpg'
        work = root/f'take{i}.mp4'
        seconds = min(4, int(timings[i]))
        if seconds < 2:
            continue
        sc = scenes[i]
        for engine in (['wan', 'rig'] if wan else ['rig']):
            try:
                if engine == 'wan':
                    data = 'data:image/jpeg;base64,'+base64.b64encode(art.read_bytes()).decode()
                    mc.wan_segment(data, mc.animate_prompt(script, sc)['image_prompt']+
                                   '. '+mc.direction(sc), seconds, str(work))
                elif not story_motion.render(str(art), str(work), sc.copy(), seconds*24, 24):
                    continue
                parts = mc.sample(work, seconds, root/f'sample{i}.jpg')
                if not mc.stationary(parts) and mc.verify(script, sc, parts):
                    work.replace(root/f'{engine}{i}.mp4')
                    break
            except Exception as exc:
                print('[edit]', engine, i, type(exc).__name__)
                if engine == 'wan':
                    wan = False


def read_frame(cap):
    ok, frame = cap.read()
    if not ok:
        raise ValueError('short video')
    return frame


def insert(root, i, src, dst, count, total, start, duration):
    """Keep the base action unless an independently verified take covers the beat."""
    from cloud_animation import inspect
    from studio_finish import finish
    import skia as sk
    art = cv.imread(str(root/f'approved{i}.jpg'))
    if art is None:
        raise ValueError('missing art')
    kind = next((k for k in ('wan','rig') if (root/f'{k}{i}.mp4').exists()), 'detail')
    base = cv.VideoCapture(str(src))
    moving = None
    length = min(round(count*.34), 54)
    if kind != 'detail':
        moving = cv.VideoCapture(str(root/f'{kind}{i}.mp4'))
        frames = int(moving.get(cv.CAP_PROP_FRAME_COUNT))
        fps = moving.get(cv.CAP_PROP_FPS)
        if frames < 12 or fps < 1 or frames/fps > 6:
            raise ValueError('invalid shot')
        length = min(count, round(24*frames/fps))
        if count-length < 24:
            length = count
    if length < 18:
        raise ValueError('cut too brief')
    begin = 0 if i % 2 == 0 else count-length
    exe = shutil.which('ffmpeg')
    if not exe:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [exe,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','720x1280',
           '-r','24','-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','16',
           '-pix_fmt','yuv420p',str(dst)]
    art = cv.resize(art,(720,1280), interpolation=cv.INTER_LANCZOS4)
    try:
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
            cursor = -1
            for j in range(count):
                frame = read_frame(base)
                if begin <= j < begin+length:
                    u = (j-begin)/(length-1)
                    if moving is not None:
                        position = u*(frames-1)
                        while cursor < math.floor(position):
                            first = second if cursor >= 0 else read_frame(moving)
                            cursor += 1
                            second = read_frame(moving) if cursor+1 < frames else first
                        t = position-cursor
                        frame = cv.addWeighted(first,1-t,second,t,0)
                        h,w = frame.shape[:2]
                        cw,ch = min(w,round(h*9/16)),min(h,round(w*16/9))
                        frame = cv.resize(frame[(h-ch)//2:(h-ch)//2+ch,(w-cw)//2:(w-cw)//2+cw],
                                          (720,1280),interpolation=cv.INTER_CUBIC)
                    else:
                        # Short detail insert only. The animated stage performs the action.
                        scale = 1+.075*(u if i%2==0 else 1-u)
                        mat = cv.getRotationMatrix2D((360,510), 0, scale)
                        frame = cv.warpAffine(art, mat, (720,1280))
                    im = sk.Image.fromarray(cv.cvtColor(frame,cv.COLOR_BGR2BGRA),colorType=sk.kBGRA_8888_ColorType)
                    finished = finish(im, start+duration*j/count, total)
                    frame = finished.toarray(colorType=sk.kBGRA_8888_ColorType)[:,:,:3]
                enc.stdin.write(frame.tobytes())
            enc.stdin.close()
            if enc.wait():
                raise RuntimeError('edit encode failed')
    finally:
        base.release()
        if moving is not None:
            moving.release()
    inspect(dst, root/f'check{i}.jpg', count)
    return kind


def enhance(script, timings, folder, posters):
    root = Path(folder)
    if not os.getenv('CF_ACCOUNT_ID') or not os.getenv('CF_API_TOKEN'):
        return
    with tempfile.TemporaryDirectory(dir=root) as d:
        tmp = Path(d)
        (tmp/'brief.json').write_text(json.dumps([script,timings]), encoding='utf8')
        try:
            # Keep channel and publishing credentials out of the artwork process.
            env = {k:v for k,v in os.environ.items() if k in {
                'PATH','HOME','USERPROFILE','SYSTEMROOT','TEMP','TMP','TMPDIR','PYTHONPATH',
                'PYTHONUTF8','LANG','LANGUAGE','CF_ACCOUNT_ID','CF_API_TOKEN','GEMINI_API_KEY',
                'GEMINI_API_KEY_2','GEMINI_API_KEY_3','AUTO_CHARACTER_MOTION','STAGE_RELEASE',
                'SAVE_IMAGE_QUOTA','RUNNER_ENVIRONMENT','XDG_CACHE_HOME'}}
            subprocess.run([sys.executable, '-u', str(Path(__file__).resolve()), str(tmp)],
                           timeout=390, check=True, env=env)
        except (subprocess.SubprocessError, OSError) as exc:
            print('[edit] using completed takes only',type(exc).__name__)
        for i,scene in enumerate(script['scenes']):
            art = tmp/f'approved{i}.jpg'
            if not art.exists():
                continue
            path = root/f'source-{i}.mp4'
            temp = tmp/f'edited{i}.mp4'
            receipt = scene['clip_source']
            try:
                kind = insert(tmp, i, path, temp, receipt['frames'], sum(timings),
                              sum(timings[:i]), timings[i])
                digest = hashlib.sha256(temp.read_bytes()).hexdigest()
                key = root/f'key-{i}.jpg'
                art.replace(key)
                temp.replace(path)
            except Exception as exc:
                print('[edit] kept stage',i,type(exc).__name__)
                continue
            receipt.update(sha256=digest, edit=kind, url='project:epic_edit.py')
            scene['edit'] = kind
            if kind == 'detail':
                scene['edit'] = 'animated-stage-with-detail'
            print('[edit] scene',i,kind)
            posters[i] = str(key)


if __name__ == '__main__':
    gather(Path(sys.argv[1]))

