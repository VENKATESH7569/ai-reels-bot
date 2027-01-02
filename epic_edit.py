"""Review and cache a full set of painted scenes before encoding."""
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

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
    # Restore only approvals bound to this exact slot, script and renderer.
    accepted = [i for i in ranked if (root/f'main{i}.jpg').is_file()]
    for i in accepted:
        model.remember(scenes[i],root/f'main{i}.jpg')
    ranked = [i for i in ranked if i not in accepted]
    notes=root/"redraw.json"
    script["_redraw"]=json.loads(notes.read_text(encoding="utf8")) if notes.exists() else {}
    # Spend remaining calls on rejected story beats before optional angles.
    for retry in range(3):
        if not ranked or (retry and model.left<=0):
            break
        for pos in range(0,len(ranked),2):
            group=[]
            for i in ranked[pos:pos+2]:
                sc=scenes[i]
                if not paths[i].exists():
                    seed=int(hashlib.sha256(sc['image_prompt'].encode()).hexdigest()[:7],16)
                    tmp=root/f'drawing{i}.jpg'
                    brief=prompt(script,sc,i)
                    repair=script["_redraw"].get(str(i))
                    if repair:
                        brief="Historical Indian action anime, painterly light and ink details. "+repair+" Original action: "+sc["image_prompt"]+". Portrait, no text."
                    elif retry:
                        # Keep cast descriptions but drop image conditioning on the last redraw.
                        angle="Side view" if retry==1 else "Wide composition"
                        brief=f"{angle}. Show this action clearly, hands and props visible. "+brief
                    if not model.draw(sc if retry<2 and not repair else {},brief,str(tmp),seed+int(script['_art_pass'])*173+retry*47):
                        continue
                    tmp.replace(paths[i])
                group.append(i)
            if not group:
                continue
            approved=images.reviewed(script, group, paths, review=review_art)
            notes.write_text(json.dumps(script["_redraw"]),encoding="utf8")
            for i in group:
                if i not in approved:
                    paths[i].unlink(missing_ok=True)
                    continue
                model.remember(scenes[i],paths[i])
                paths[i].replace(root/f'main{i}.jpg')
                accepted.append(i)
        ranked=[i for i in ranked if i not in accepted]
        if ranked:
            print('[edit] pending scenes', [i+1 for i in ranked], 'after pass', retry+1)
    if len(accepted)!=len(scenes):
        return
    # Complete the full story first. Spend only remaining artwork calls on
    # secondary angles for the longest passages. Never replace an approval.
    extras=[]
    for i in sorted(accepted,key=lambda j:-timings[j]):
        if timings[i]<7 or model.left<=0 or len(extras)>=2:
            break
        if (root/f'detail{i}.jpg').exists():
            continue
        sc=scenes[i]
        alt=root/f'angle{i}.jpg'
        view=('Alternate angle on the very same action and cast. Emphasize the decisive '
              'gesture or reaction with the face and hands within frame. ')
        if model.draw(sc,view+prompt(script,sc,i),str(alt),2713+i*67):
            paths[i]=alt
            extras.append(i)
    if extras:
        try:
            for i in images.reviewed(script, extras, paths, review=review_art):
                if paths[i].read_bytes()!=(root/f'main{i}.jpg').read_bytes():
                    paths[i].replace(root/f'detail{i}.jpg')
        except Exception as exc:
            print('[edit] optional alternate review unavailable',type(exc).__name__)
    wan = True
    for i in accepted:
        if any((root/f'{k}{i}.mp4').exists() for k in ('wan','rig')):
            continue
        art=root/f'main{i}.jpg'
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


def review_cache(script):
    import checkpoint
    key = dict(style='painted-v1',title=script['topic_title'],characters=script.get('characters'),
               scenes=[(s['narration'],s['image_prompt'],s.get('characters')) for s in script['scenes']])
    return checkpoint.art(key)


def collect(script, timings, folder):
    tmp = review_cache(script) or folder/'painted-inputs'
    tmp.mkdir(exist_ok=True,parents=True)
    if not os.getenv('CF_ACCOUNT_ID') or not os.getenv('CF_API_TOKEN'):
        raise RuntimeError('Painted story needs Cloudflare artwork credentials')
    state=tmp/'attempt.txt'
    attempt=int(state.read_text())+1 if state.exists() else 0
    state.write_text(str(attempt))
    (tmp/'brief.json').write_text(json.dumps([dict(script,_art_pass=attempt),timings]),encoding='utf8')
    try:
        # Keep channel and publishing credentials out of the artwork process.
        env = {k:v for k,v in os.environ.items() if k in {
            'PATH','HOME','USERPROFILE','SYSTEMROOT','TEMP','TMP','TMPDIR','PYTHONPATH',
            'PYTHONUTF8','LANG','LANGUAGE','CF_ACCOUNT_ID','CF_API_TOKEN','GEMINI_API_KEY',
            'GEMINI_API_KEY_2','GEMINI_API_KEY_3','AUTO_CHARACTER_MOTION','STAGE_RELEASE',
            'SAVE_IMAGE_QUOTA','GITHUB_ACTIONS','RUNNER_ENVIRONMENT','XDG_CACHE_HOME'}}
        subprocess.run([sys.executable, '-u', str(Path(__file__).resolve()), str(tmp)],
                       timeout=660, check=True, env=env)
    except (subprocess.SubprocessError, OSError) as exc:
        print('[edit] using completed takes only',type(exc).__name__)
    return tmp


if __name__ == '__main__':
    gather(Path(sys.argv[1]))
