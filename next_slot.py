"""Hand off to exactly the next IST slot. Never publish from this job."""
import json
import os
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from publishing_slot import IST, current_slot


def following(rows, tag, now):
    day = now.astimezone(IST).date()
    active = current_slot(now)
    if not active or tag != 'reels-slots/' + active.replace(' ', '-'):
        return None
    matches = [r for r in rows if r.get('slot_tag') == tag]
    if len(matches) != 1:
        return None
    row = matches[0]
    if not (set(row.get('platforms', [])) == {'youtube', 'instagram'}
            and row.get('youtube_video_id') and row.get('instagram_media_id')):
        return None
    if tag.endswith('-evening'):
        day += timedelta(days=1)
        slot = 'morning'
    else:
        slot = 'evening'
    if any(r.get('slot_tag') == f'reels-slots/{day}-{slot}' for r in rows):
        return None
    return 'next-' + slot


if __name__ == '__main__':
    history = json.loads(Path('posted.json').read_text(encoding='utf8'))
    slot = following(history, os.environ['PUBLISHED_TAG'], datetime.now(IST))
    if slot:
        print('Queueing', slot)
        subprocess.run(['gh', 'workflow', 'run', 'reels.yml', '--ref', 'main',
                        '-R', os.environ['GITHUB_REPOSITORY'], '-f', 'slot='+slot,
                        '-f', 'language=te', '-f', 'dry_run=false'], check=True)
    else:
        print('No eligible confirmed handoff. No upload requested.')
