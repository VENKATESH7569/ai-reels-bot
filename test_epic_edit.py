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
        self.scene = dict(narration='test',image_prompt='Arjuna draws the bow', characters=['Arjuna'],
                          clip_source=dict(frames=120, sha256=hashlib.sha256(b'base').hexdigest()))
        self.script = dict(scenes=[self.scene], topic_title='Arjuna at Kurukshetra')
        self.posters = ['original']
        env = patch.dict(os.environ,CF_ACCOUNT_ID='test',CF_API_TOKEN='test')
        env.start()
        self.addCleanup(env.stop)

    def edit(self):
        edit.collect(self.script,[5],self.folder)

    def test_order(self):
        for n in [10,11,12]:
            self.assertEqual(sorted(edit.order(n)),list(range(n)))
            self.assertEqual(edit.order(n)[:2],[0,n-2])

    def test_missing_art_blocks_film(self):
        import painted
        with self.assertRaisesRegex(RuntimeError,'Missing'):
            painted.validate(self.folder,1)

    def test_duplicate_art_blocks_film(self):
        import painted,cv2,numpy as np
        for i in range(2):
            cv2.imwrite(str(self.folder/f'main{i}.jpg'),np.full((1280,720,3),170,np.uint8))
        with self.assertRaisesRegex(RuntimeError,'duplicate'):
            painted.validate(self.folder,2)

    def test_worker_timeout_holds_before_any_shadow_output(self):
        import painted
        self.scene['narration']='test'
        with patch.object(subprocess,'run',side_effect=subprocess.TimeoutExpired('gather',660)):
            with self.assertRaisesRegex(RuntimeError,'Painted story held'):
                painted.render(self.script,[5],self.folder)
        self.assertEqual(self.path.read_bytes(),b'base')

    def test_painted_only_dispatch(self):
        import motion_clips
        with patch.dict(os.environ,EPIC_CUT='1',SHADOW_THEATRE='0'),patch('painted.render',return_value=['poster']) as draw:
            self.assertEqual(motion_clips.prepare(self.script,[5],self.folder),['poster'])
            draw.assert_called_once()

    def test_missing_service_holds(self):
        with patch.dict(os.environ,CF_API_TOKEN=''),patch.object(subprocess,'run') as run:
            with self.assertRaisesRegex(RuntimeError,'credentials'):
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

    def test_reviewed_scene_cache_and_spare_angles(self):
        import json
        import images
        from portrait_model import PortraitModel
        root=self.folder
        self.script['_art_pass']=0
        self.script['scenes']=[dict(self.scene) for _ in range(10)]
        (root/'brief.json').write_text(json.dumps([self.script,[8]*10]))
        for i in range(10):
            (root/f'main{i}.jpg').write_bytes(b'approved')
            (root/f'wan{i}.mp4').write_bytes(b'cached')
        def draw(sc,prompt,path,seed):
            Path(path).write_bytes(b'angle')
            return True
        with patch.object(PortraitModel,'remember'),patch.object(PortraitModel,'draw',side_effect=draw) as gen,patch.object(
                images,'reviewed',side_effect=lambda script,group,paths,review:group[:1]):
            edit.gather(root)
        self.assertEqual(gen.call_count,2)
        self.assertEqual(len(list(root.glob('detail*.jpg'))),1)
        self.assertTrue(all(p.read_bytes()==b'approved' for p in root.glob('main*.jpg')))

    def test_rejected_scene_retries_without_redrawing_approved_art(self):
        import images,json
        from portrait_model import PortraitModel
        root=self.folder
        self.script.update(_art_pass=0, scenes=[self.scene]*10)
        (root/'brief.json').write_text(json.dumps([self.script,[1]*10]))
        for i in range(10):
            if i!=6:
                (root/f'main{i}.jpg').write_bytes(b'approved')
        def draw(sc,prompt,path,seed):
            Path(path).write_bytes(str(seed).encode())
            return True
        def review(script,group,paths,review):
            script['_redraw']['6']='Show only the two arrows colliding'
            return [6] if gen.call_count==3 else []
        with patch.dict(os.environ,CF_ACCOUNT_ID='test',CF_API_TOKEN='test'),patch.object(
                PortraitModel,'remember'),patch.object(PortraitModel,'draw',side_effect=draw) as gen,patch.object(
                images,'reviewed',side_effect=review):
            edit.gather(root)
        self.assertIn('two arrows colliding',gen.call_args_list[1].args[1])
        self.assertEqual(gen.call_args_list[1].args[0],{})
        self.assertEqual(len({c.args[3] for c in gen.call_args_list}),3)
        self.assertEqual(len(list(root.glob('main*.jpg'))),10)
        self.assertEqual((root/'main5.jpg').read_bytes(),b'approved')
