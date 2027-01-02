"""Replace an unpublished, reviewed painted slot without starting another Instagram job."""
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from morning import target


def pending(rows, tag, old, now=None):
    now=now or datetime.now(timezone.utc)
    matches=[r for r in rows if r.get('slot_tag')==tag]
    if not old or len(matches)!=1 or (target(tag)-now).total_seconds()<1800:
        raise ValueError('Missing reservation or too close to release')
    row=matches[0]
    if (row.get('youtube_video_id')!=old or row.get('youtube_publish_at')!=target(tag).strftime('%Y-%m-%dT%H:%M:%SZ')
            or row.get('platforms')!=['youtube'] or not row.get('instagram_queued')
            or row.get('instagram_provider')!='windsor' or row.get('instagram_media_id')
            or row.get('superseded_youtube_id') or not str(row.get('run_id','')).isdigit()):
        raise ValueError('Reservation changed')
    return row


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
    TAG=s['review_slot']
    TARGET=target(TAG).strftime('%Y-%m-%dT%H:%M:%SZ')
    OLD_ID=os.environ['REPLACE_ID']
    os.environ['PUBLISH_TAG']=TAG
    if digest != os.environ['REVIEW_HASH'] or s.get('replace_only') != OLD_ID or s.get('narrator')!='Achird' or s.get('animation_style')!='painted-epic':
        raise RuntimeError('Review mismatch')
    video.check_picture(str(path))
    video.check_runtime(video.duration(str(path)))
    publishing_state.load()
    rows, _ = release_morning.record(TAG)
    row = pending(rows, TAG, OLD_ID)
    if s['topic_title'] != row['topic'] or release_morning.released(TAG):
        raise RuntimeError('Release changed')
    jobs = api('actions/runs/'+row['run_id']+'/jobs')['jobs']
    if not any(j['name']=='morning-release' and j['status'] in ('in_progress','waiting','queued') for j in jobs):
        raise RuntimeError('Missing active Instagram delivery')
    tokens = publication.check(s,[r for r in rows if r is not row],rendered=True)
    if tokens!=row['narration_hashes'] or digest==row['video_sha256']:
        raise RuntimeError('Expected new illustrations of the same story')
    import film_review
    if film_review.check(path,s)!=digest:
        raise RuntimeError("Changed replacement")
    publishing_state.save(checkpoint=True)
    if os.environ.get('PRIVATE_CONFIRMED') != OLD_ID:
        print('Preflight passed. No schedule changed.')
        return
    # A rerun or concurrent dispatch cannot acquire the same replacement twice.
    pending(rows, TAG, OLD_ID)
    api('git/refs','-X','POST','-f','ref=refs/tags/reviewed-replacement/'+TAG,
        '-f','sha='+os.environ['GITHUB_SHA'])
    response = uploaders.upload_youtube(str(path), s, TARGET)
    status = response['status']
    if status['privacyStatus'] != 'private' or status.get('publishAt') != TARGET:
        raise RuntimeError('Check Studio before attempting any recovery')
    row.update(superseded_youtube_id=OLD_ID, youtube_video_id=response['id'], run_id=run,
               title=s['display_title'], video_sha256=digest, final_review_sha256=digest, frame_hashes=s['frame_hashes'],
               narration_hashes=tokens, release_run_id=row['run_id'])
    Path('posted.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf8')
    publishing_state.save()


if __name__ == '__main__':
    replace()

