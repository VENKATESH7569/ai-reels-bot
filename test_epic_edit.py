import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import epic_edit as edit


class DailyEditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.path = self.folder/'source-0.mp4'
        self.path.write_bytes(b'base')
        self.scene = dict(image_prompt='Arjuna draws the bow', characters=['Arjuna'],
                          clip_source=dict(frames=120, sha256=hashlib.sha256(b'base').hexdigest()))
        self.script = dict(scenes=[self.scene], topic_title='Arjuna at Kurukshetra')
        self.posters = ['original']
        env = patch.dict(os.environ,CF_ACCOUNT_ID='test',CF_API_TOKEN='test')
        env.start()
        self.addCleanup(env.stop)

    def edit(self):
        edit.enhance(self.script,[5],self.folder,self.posters)

    def fake_worker(self, args, **kwargs):
        root = Path(args[-1])
        (root/'approved0.jpg').write_bytes(b'key')

    def test_order(self):
        for n in [10,11,12]:
            self.assertEqual(sorted(edit.order(n)),list(range(n)))
            self.assertEqual(edit.order(n)[:2],[0,n-2])

    def test_review_timeout_does_not_change_stage(self):
        with patch.object(subprocess,'run',side_effect=subprocess.TimeoutExpired('gather',390)):
            self.edit()
        self.assertEqual(self.path.read_bytes(), b'base')
        self.assertEqual(self.posters,['original'])

    def test_rejected_insert_keeps_receipt(self):
        with patch.object(subprocess,'run',side_effect=self.fake_worker), patch.object(
                edit,'insert',side_effect=ValueError('bad motion')):
            self.edit()
        self.assertEqual(self.path.read_bytes(), b'base')
        self.assertEqual(self.scene['clip_source']['sha256'],hashlib.sha256(b'base').hexdigest())
        self.assertNotIn('edit',self.scene)

    def test_verified_take_updates_digest_and_poster(self):
        def insert(root,i,src,dst,*args):
            dst.write_bytes(b'complete')
            return 'wan'
        with patch.object(subprocess,'run',side_effect=self.fake_worker), patch.object(
                edit,'insert',side_effect=insert):
            self.edit()
        self.assertEqual(self.path.read_bytes(),b'complete')
        self.assertEqual(self.scene['clip_source']['sha256'],hashlib.sha256(b'complete').hexdigest())
        self.assertEqual(Path(self.posters[0]).read_bytes(),b'key')
        self.assertEqual(self.scene['edit'],'wan')

    def test_missing_service(self):
        with patch.dict(os.environ,CF_API_TOKEN=''),patch.object(subprocess,'run') as run:
            self.edit()
            run.assert_not_called()

    def test_captions_snap_to_breath_without_overlap(self):
        import wave
        import numpy as np
        f = self.folder/'speech.wav'
        samples = np.full(48000, 5500, dtype='<i2')
        samples[25600:28800] = 0
        with wave.open(str(f), 'wb') as w:
            w.setparams((1,2,16000,0,'NONE','NONE'))
            w.writeframes(samples.tobytes())
        cues = [{},{}]
        plan = [('a',0,1.5,0,0),('b',1.5,3,0,0)]
        out = edit.align_pages(plan,cues,f)
        self.assertAlmostEqual(out[0][2],1.7)
        self.assertEqual(out[0][2],out[1][1])
        self.assertEqual(cues,[dict(endMs=1700),dict(startMs=1700)])
        self.assertEqual(edit.align_pages(plan,cues,'missing.wav'),plan)
