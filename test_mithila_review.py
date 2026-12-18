import unittest
import replace_mithila as m


class ReplacementTests(unittest.TestCase):
    def test_pending_only(self):
        row = dict(slot_tag=m.TAG, youtube_video_id=m.OLD_ID, video_sha256=m.OLD_HASH,
                   youtube_publish_at=m.TARGET, platforms=['youtube'], instagram_provider='windsor',
                   instagram_queued=True, run_id='50266981066')
        now = '2026-12-18T13:35'
        self.assertIs(m.pending([row], now), row)
        for change in [dict(instagram_media_id='published'),dict(instagram_queued=False),
                       dict(youtube_video_id='replacement'),dict(video_sha256='different'),
                       dict(platforms=['youtube','instagram']), dict(run_id='unrelated')]:
            with self.assertRaises(RuntimeError):
                m.pending([{**row,**change}], now)
        for rows,t in [([],now),([row,row],now),([row],'2026-12-18T13:45')]:
            with self.assertRaises(RuntimeError):
                m.pending(rows,t)

    def test_grip_precedes_recoil(self):
        from motion_clips import direction
        self.assertIn('grip',direction(dict(image_prompt='Rama lifts the bow')))
        self.assertIn('recoils',direction(dict(image_prompt='Rama draws the bow and it snaps')))

