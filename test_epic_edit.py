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

    def test_valid_rejection_is_final(self):
        with patch('backup_ai.generate',return_value={'approved':[]}), patch('scriptgen.gemini_json') as backup:
            self.assertEqual(edit.review_art('review', bool, 0, []),{'approved':[]})
            backup.assert_not_called()

    def test_vision_outage_falls_back_with_identical_inputs(self):
        parts=[{'text':'Scene 1: Arjuna'}]
        with patch('backup_ai.generate',side_effect=RuntimeError('quota')), patch(
                'scriptgen.gemini_json',return_value={'approved':[1]}) as backup:
            self.assertEqual(edit.review_art('review', bool, 0, parts),{'approved':[1]})
            backup.assert_called_once_with('review',bool,temperature=0,image_parts=parts)

    def test_runner_environment_isolated(self):
        with patch.dict(os.environ,GITHUB_ACTIONS='true',RUNNER_ENVIRONMENT='github-hosted',
                        YT_REFRESH_TOKEN='unused',GH_TOKEN='unused',IG_ACCESS_TOKEN='unused'), patch.object(
                        subprocess,'run') as run:
            self.edit()
        worker=run.call_args.kwargs['env']
        self.assertEqual(worker['GITHUB_ACTIONS'],'true')
        self.assertEqual(worker['RUNNER_ENVIRONMENT'],'github-hosted')
        self.assertFalse({'GH_TOKEN','YT_REFRESH_TOKEN','IG_ACCESS_TOKEN'} & worker.keys())

    def test_extra_hand_and_uncertain_review_rejected(self):
        for hands, anomaly, uncertain, ok in [
                ([2,2,3,3,3], False, False, False),
                ([2,2,2,2,2], True, False, False),
                ([2,2,2,2,2], False, True, False),
                ([4,4,4,4,4], False, False, True)]:
            verdict=dict(hands=hands,anomaly=anomaly,uncertain=uncertain)
            with patch('backup_ai.generate',return_value=verdict):
                self.assertEqual(edit.stable_anatomy([{}]*5),ok)

    def test_no_anatomy_verdict_falls_back(self):
        with patch('backup_ai.generate',side_effect=RuntimeError('invalid verdict')):
            self.assertFalse(edit.stable_anatomy([{}]*5))
