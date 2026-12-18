"""Replace an unpublished, reviewed Mithila slot without starting another Instagram job."""
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

TAG = 'reels-slots/2026-12-18-evening'
TARGET = '2026-12-18T14:00:00Z'
OLD_ID = '1B6NRWUQEEY'
OLD_HASH = '37b4974c05270868f2bced88226b87bcdfbc3535b309068b652fb6c73ca33c66'


def pending(rows, now):
    matches = [r for r in rows if r.get('slot_tag') == TAG]
    if len(matches) != 1 or not '2026-12-18T13:00' <= now < '2026-12-18T13:45':
        raise RuntimeError('Slot missing, ambiguous or too close to release')
    r = matches[0]
    if (r.get('youtube_video_id') != OLD_ID or r.get('video_sha256') != OLD_HASH
            or r.get('youtube_publish_at') != TARGET or r.get('platforms') != ['youtube']
            or r.get('instagram_provider') != 'windsor' or not r.get('instagram_queued')
            or r.get('instagram_media_id') or r.get('instagram_container')
            or str(r.get('run_id')) != '50266981066'):
        raise RuntimeError('Original reservation changed')
    return r


def replace():
    import publication, publishing_state, release_morning, uploaders, video
    repo = os.environ['GITHUB_REPOSITORY']
    run = os.environ['REVIEW_RUN']
    def api(path, *args):
        return json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/'+path,*args]))
    if not run.isdecimal() or not publishing_state.enabled() or os.environ['GITHUB_REF'] != 'refs/heads/main':
        raise RuntimeError('Invalid source')
    meta = api('actions/runs/'+run)
    if (meta['head_branch'] != 'main' or meta['head_sha'] != os.environ['GITHUB_SHA']
            or meta['path'] != '.github/workflows/assemble.yml' or meta['conclusion'] != 'success'
            or meta['head_repository']['full_name'] != repo):
        raise RuntimeError('Untrusted preview')
    path = Path('output/reel.mp4')
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    s = json.loads(path.with_name('script.json').read_text())
    if digest != os.environ['REVIEW_HASH'] or digest == OLD_HASH or s['review_slot'] != TAG:
        raise RuntimeError('Review mismatch')
    video.check_picture(str(path))
    video.check_runtime(video.duration(str(path)))
    publishing_state.load()
    rows, _ = release_morning.record(TAG)
    row = pending(rows, datetime.now(timezone.utc).isoformat())
    if s['topic_title'] != row['topic'] or release_morning.released(TAG):
        raise RuntimeError('Release changed')
    jobs = api('actions/runs/'+row['run_id']+'/jobs')['jobs']
    if not any(j['name']=='morning-release' and j['status']=='in_progress' for j in jobs):
        raise RuntimeError('Missing active Instagram delivery')
    tokens = publication.check(s, rows, rendered=True)
    publishing_state.save(checkpoint=True)
    if os.environ.get('PRIVATE_CONFIRMED') != OLD_ID:
        print('Preflight passed. No schedule changed.')
        return
    # A rerun or concurrent dispatch cannot acquire the same replacement twice.
    pending(rows, datetime.now(timezone.utc).isoformat())
    api('git/refs','-X','POST','-f','ref=refs/tags/reviewed-replacement/'+TAG,
        '-f','sha='+os.environ['GITHUB_SHA'])
    response = uploaders.upload_youtube(str(path), s, TARGET)
    status = response['status']
    if status['privacyStatus'] != 'private' or status.get('publishAt') != TARGET:
        raise RuntimeError('Check Studio before attempting any recovery')
    row.update(superseded_youtube_id=OLD_ID, youtube_video_id=response['id'], run_id=run,
               title=s['display_title'], video_sha256=digest, frame_hashes=s['frame_hashes'],
               narration_hashes=tokens, release_run_id=row['run_id'])
    Path('posted.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf8')
    publishing_state.save()


if __name__ == '__main__':
    replace()

