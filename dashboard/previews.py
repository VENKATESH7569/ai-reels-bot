"""Prepare owner-only metadata and authenticated encrypted media for the schedule."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from uploaders import caption

def artifact(repo, run):
    root = f'repos/{repo}/actions/runs/{run}'
    def read(path):
        return subprocess.check_output(['gh','api',path],timeout=70,stderr=subprocess.DEVNULL)
    meta = json.loads(read(root))
    if (meta['head_repository']['full_name'] != repo or meta['head_branch'] != 'main'
        or meta['path'] not in ('.github/workflows/reels.yml','.github/workflows/replace-review.yml','.github/workflows/assemble.yml')
        or meta['event'] not in ('schedule','workflow_dispatch')):
        raise ValueError('Unexpected source')
    files = json.loads(read(root+'/artifacts'))['artifacts']
    item = next(a for a in files if a['name']=='reel' and not a['expired'] and a['size_in_bytes']<100_000_000)
    with zipfile.ZipFile(io.BytesIO(read(f"repos/{repo}/actions/artifacts/{item['id']}/zip"))) as archive:
        result={}
        for name,limit in [('script.json',500_000),('cover.jpg',5_000_000),('reel.mp4',100_000_000)]:
            if name=='cover.jpg' and name not in archive.namelist():continue
            if not 0<archive.getinfo(name).file_size<=limit:raise ValueError(name)
            result[name]=archive.read(name)
        return result

def seal(content, previous, assets):
    digest=hashlib.sha256(content).hexdigest()
    # Reproduce identical ciphertext across site rebuilds only for identical input.
    if previous and previous.get('digest')==digest:
        key=base64.b64decode(previous['key'])
        iv=base64.b64decode(previous['iv'])
    else:
        key=AESGCM.generate_key(bit_length=256)
        iv=os.urandom(12)
    encrypted=AESGCM(key).encrypt(iv,content,None)
    name=hashlib.sha256(encrypted).hexdigest()+'.bin'
    assets[name]=encrypted
    return dict(file=name,key=base64.b64encode(key).decode(),iv=base64.b64encode(iv).decode(),digest=digest)

def prepare(files, prior, assets):
    script=json.loads(files['script.json'])
    movie=files['reel.mp4']
    if movie[4:8]!=b'ftyp':raise ValueError('Invalid MP4')
    title=script.get('display_title') or script['title']
    script['display_title']=title
    result=dict(topic=script.get('topic_title') or title,title=title,source=script.get('source'),
                scenes=len(script.get('scenes',[])),captions={p:caption(script,p) for p in ('youtube','instagram')})
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'preview.mp4'
        path.write_bytes(movie)
        try:
            info=subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration',
                                          '-of','csv=p=0',str(path)],timeout=12)
            seconds=round(float(info))
            result['length']=f'{seconds//60:02d}:{seconds%60:02d}'
        except (OSError,subprocess.SubprocessError,ValueError):
            pass
    result['video']=seal(movie,prior.get('video'),assets)
    if files.get('cover.jpg'):
        result['poster']=seal(files['cover.jpg'],prior.get('poster'),assets)
    return result

def schedule(repo,history,rows,previous,now,build_site):
    entries={}
    slot=os.getenv('PREPARED_SLOT','')
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}-(morning|evening)',slot):
        when=slot[:10]+('T07:45:00' if slot.endswith('morning') else 'T19:30:00')+'+05:30'
        if datetime.fromisoformat(when)>now and not any(r['slot']==slot for r in rows):
            entries[slot]=dict(date=when,topic='Prepared video',run=os.getenv('PREPARED_REEL_RUN'))
    for raw in history:
        slot=(raw.get('slot_tag') or '').split('/')[-1]
        when=raw.get('youtube_publish_at')
        if when and datetime.fromisoformat(when)>now and slot:
            entries[slot]=dict(date=when,topic=raw.get('topic'),title=raw.get('title'),
                               run=str(raw.get('run_id')),staged=True)
    prior={(r['slot'],r['run']):r for r in previous.get('upcoming',[])}
    if any(not prior.get((s,r['run']),{}).get('video') for s,r in entries.items()):
        build_site=True
    upcoming=[]
    assets={}
    for slot,record in sorted(entries.items(),key=lambda pair:pair[1]['date'])[:2]:
        run=record['run']
        item=dict(record,slot=slot,platforms=[])
        old=prior.get((slot,run),{})
        if old.get('video') and not build_site:
            item={**old,**{k:v for k,v in item.items() if k!='topic'}}
        elif re.fullmatch(r'[0-9]+',run or ''):
            try:
                files=artifact(repo,run)
                receipt=next((r for r in history if str(r.get('run_id'))==run and
                              (r.get('slot_tag') or '').split('/')[-1]==slot),{})
                expected=receipt.get('video_sha256')
                if expected and hashlib.sha256(files['reel.mp4']).hexdigest()!=expected:
                    raise ValueError('Preview does not match the queued video')
                item.update(prepare(files,old,assets))
                if not old.get('video'):build_site=True
            except Exception as exc:
                print('::warning::Preview unavailable',type(exc).__name__)
                if old.get('video') and build_site:
                    raise RuntimeError('Keep previous working deployment') from None
        upcoming.append(item)
    return upcoming,assets,build_site

def generation_status(repo, previous):
    if not os.getenv("GH_TOKEN"):
        return {}
    try:
        raw = subprocess.check_output(["gh","api",f"repos/{repo}/actions/workflows/reels.yml/runs?branch=main&per_page=30"],
                                      timeout=15,stderr=subprocess.DEVNULL)
        state = {}
        legacy = json.loads(os.getenv("LEGACY_BATCH_RUNS") or "{}")
        for run in json.loads(raw)["workflow_runs"]:
            match = re.fullmatch(r"Reel (\d{4}-\d\d-\d\d) (morning|evening) (?:0[456]:00|manual|recovery) publish",run["display_title"])
            slot = "-".join(match.groups()) if match else legacy.get(str(run["id"]))
            if not slot:
                continue
            if slot in state:
                continue
            status = run["status"]
            if status=="completed":
                status = run["conclusion"]
            state[slot] = {"state":status,"run":str(run["id"])}
        return state
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        return previous.get("generation",{})
