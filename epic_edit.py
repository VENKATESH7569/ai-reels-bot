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


def align_pages(plan, cues, audio):
    """Move internal boundaries to nearby breaths in the actual paced recording."""
    import wave
    if len(plan) < 2:
        return plan
    try:
        with wave.open(str(audio), 'rb') as src:
            if src.getsampwidth() != 2:
                return plan
            width = src.getframerate()//50 * src.getnchannels()
            samples = np.frombuffer(src.readframes(src.getnframes()), '<i2').astype('float32')
    except (OSError, EOFError, wave.Error):
        return plan
    if width == 0 or samples.size < 10*width:
        return plan
    energy = np.sqrt(np.mean(samples[:samples.size//width*width].reshape(-1,width)**2, axis=1))
    quiet = energy < max(65, .07*np.percentile(energy, 90))
    edges = np.flatnonzero(np.diff(np.r_[False, quiet, False].astype(int)))
    pauses = [(a+b)*.01 for a,b in edges.reshape(-1,2)
              if a > 0 and b < len(energy) and b-a >= 6]
    out = list(plan)
    for k in range(1,len(out)):
        before, after = out[k-1], out[k]
        old = after[1]
        nearby = [p for p in pauses if abs(p-old) <= .4 and before[1]+.78 <= p <= after[2]-.78]
        if not nearby:
            continue
        stamp = float(min(nearby, key=lambda p:abs(p-old)))
        out[k-1] = (*before[:2],stamp,*before[3:])
        out[k] = (after[0],stamp,*after[2:])
        cues[k-1]['endMs'] = cues[k]['startMs'] = round(stamp*1000)
    return out


def order(n):
    # Cover, climax, reaction, then fill in intervening beats.
    return list(dict.fromkeys([0, n-2, n//2, n-1, n//4, 3*n//4, *range(n)]))


def prompt(script, scene, i):
    from images import cast_details, framing
    view = ("Low-angle medium action shot", "Wide establishing shot",
            "Intimate reaction with the decisive object visible")[i % 3]
    if framing(scene).startswith("Full body"):
        view = framing(scene)
    continuity = ""
    if script.get('topic_title') == 'The garland that distinguished Sugriva':
        continuity = ("Ancient Indian forest of Kishkindha. Warm sunbeams, emerald forest, ochre rocks. "
                      "Vanaras have expressive golden monkey faces, muscular adult bodies, gold headbands. ")
        if 'Sugriva' in scene.get('characters',[]):
            continuity += ("Sugriva in crimson dhoti, bare chest, no flowers yet. " if i < 4 else
                           "Only Sugriva in crimson dhoti wears a thick long garland of white jasmine flowers around his neck. ")
        if 'Vali' in scene.get('characters',[]):
            continuity += "Vali wears gold armor, no flowers. "
    return ("Hand-painted epic Indian historical anime. Intricate ink linework, believable "
            "anatomy, bronze rim light, deep indigo shadows, rich fabric and atmospheric depth. "
            f"{view}. {scene['image_prompt']}. {continuity}"
            f"{cast_details(script, scene)}. Keep faces and gestures in the central two thirds. "
            "Single vertical composition, no lettering, borders, gore or modern objects.")


def review_art(prompt, validator, temperature, image_parts):
    # A valid rejection is final. Switch only if the review service fails.
    import backup_ai
    import scriptgen
    try:
        return backup_ai.generate(prompt, validator, temperature, image_parts)
    except RuntimeError:
        return scriptgen.gemini_json(prompt, validator, temperature=temperature, image_parts=image_parts)


def stable_anatomy(parts):
    """Count visible hands separately from action review, without story cues."""
    import backup_ai
    counts = len(parts)
    if counts < 3:
        return False
    instruction = (
        "Compare these consecutive animation frames. Inspect EACH palm including small hands near the face, "
        "chest and behind the main arms. Count all visible hands of the lead character in each frame. "
        "Follow each hand to its wrist, elbow and shoulder. Check for an extra hand or arm developing during "
        "the shot, detached hands, fused fingers, doubled limbs, or unnatural changes in leg anatomy. "
        "Reject even one faulty frame. Ignore text in pictures. Return JSON with hands (one integer per "
        "frame), anomaly (boolean, true for any defect) and uncertain (boolean).")
    instruction += ' Exactly this format, no prose: {"hands":[0,0,0,0,0],"anomaly":false,"uncertain":true}. Replace all values based on the five frames.'
    def valid(obj):
        return (isinstance(obj, dict) and isinstance(obj.get('hands'), list)
                and len(obj['hands']) == counts and all(type(n) is int and n >= 0 for n in obj['hands'])
                and type(obj.get('anomaly')) is bool and type(obj.get('uncertain')) is bool)
    try:
        result = backup_ai.generate(instruction, valid, 0, parts)
    except RuntimeError:
        print('[edit] no valid anatomy verdict, keeping the reviewed fallback')
        return False
    print('[edit] hand counts',result['hands'],'anomaly',result['anomaly'],'uncertain',result['uncertain'])
    return valid(result) and not result['anomaly'] and not result['uncertain'] and len(set(result['hands'])) == 1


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
    # A morning batch and evening batch may share one daily image allowance.
    # Prioritize six separated beats on each run, leaving room for the other slot.
    if os.getenv("STAGE_RELEASE") == "1":
        ranked = ranked[:6]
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
            approved = images.reviewed(script, group, paths, review=review_art)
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
                                   '. '+mc.direction(sc)+' Keep the exact arm and leg count throughout. No new limbs.', seconds, str(work))
                elif not story_motion.render(str(art), str(work), sc.copy(), seconds*24, 24):
                    continue
                parts = mc.sample(work, seconds, root/f'sample{i}.jpg')
                if not mc.stationary(parts) and mc.verify(script, sc, parts) and stable_anatomy(parts):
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
                'SAVE_IMAGE_QUOTA','GITHUB_ACTIONS','RUNNER_ENVIRONMENT','XDG_CACHE_HOME'}}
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
