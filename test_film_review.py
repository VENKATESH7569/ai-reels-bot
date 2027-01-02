import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np

import film_review as f


class FinalReview(unittest.TestCase):
    def setUp(self):
        self.s=dict(topic_title="Test",narrator="Achird",animated_scene_count=2,animation_style="painted-epic",
                    scenes=[dict(image_prompt="test",narration="draw the bow",edit="painted-depth",
                                 camera_renderer="verified-motion",captions=[
                                     dict(text="draw the bow",startMs=t,endMs=t+40000)]) for t in [0,40000]])
        self.frames=[[np.zeros((8,8,3),np.uint8)]*2]*2

    def test_captions(self):
        self.assertEqual(f.timeline(self.s,80),[(0,40000),(40000,80000)])
        cue=self.s["scenes"][1]["captions"][0]
        for bad in [dict(startMs=39999),dict(startMs=50000),dict(text="wrong"),dict(endMs=78000)]:
            with patch.dict(cue,bad),self.assertRaises(ValueError):
                f.timeline(self.s,80)

    def test_narrator_runtime_and_style(self):
        for bad in [dict(narrator="Other"),dict(animated_scene_count=1),dict(animation_style="mixed")]:
            with patch.dict(self.s,bad),self.assertRaises(ValueError):
                f.timeline(self.s,80)
        with self.assertRaises(ValueError):
            f.timeline(self.s,73)

    def test_rejection_only_evicts_failed_scene(self):
        with tempfile.TemporaryDirectory() as d,patch("epic_edit.review_cache",return_value=Path(d)):
            for name in ("main0.jpg","main1.jpg","wan1.mp4"):
                (Path(d)/name).touch()
            with self.assertRaises(ValueError):
                f.visual(self.s,self.frames,unittest.mock.Mock(side_effect=[dict(approved=[1]),dict(approved=[])]))
            self.assertEqual([p.name for p in Path(d).iterdir()],["main0.jpg"])

    def test_unknown_verdict_cannot_pass(self):
        for reply in [None,{},dict(approved=[True,2]),dict(approved=[2,2]),dict(approved=[3])]:
            with self.assertRaises(ValueError):
                f.visual(self.s,self.frames,lambda *a:reply)
        f.visual(self.s,self.frames,unittest.mock.Mock(side_effect=[dict(approved=[1]),dict(approved=[2])]))

    @patch("audio_mix.measure",return_value=(-16,-2))
    @patch("film_review.subprocess.check_output")
    def test_silent_second_scene(self,read,level):
        read.return_value=np.r_[np.ones(16000)*.1,np.zeros(16000)].astype("<f4").tobytes()
        with self.assertRaisesRegex(ValueError,"scene 2"):
            f.speech("test",[(0,1000),(1000,2000)],2,"ffmpeg")

    def test_failed_review_blocks_release(self):
        from release_morning import verify_approval
        with self.assertRaises(RuntimeError):
            verify_approval({"slot_tag":"future","run_id":"1"},"abc")
        with self.assertRaises(RuntimeError):
            verify_approval({"final_review_sha256":"bad"},"abc")
        verify_approval({"final_review_sha256":"abc"},"abc")

    def test_missing_or_unreachable_reviewer(self):
        with self.assertRaises(RuntimeError):
            f.visual(self.s,self.frames,unittest.mock.Mock(side_effect=RuntimeError("offline")))
        with self.assertRaises(ValueError):
            f.visual(self.s,[[],[]],None)

    def test_color_transfer_in_lower_frame(self):
        scene=dict(characters=["Krishna","King"],image_prompt="King lying on the floor")
        self.s["characters"]={"Krishna":"blue skin","King":"golden crown"}
        def verdict(count,prone):
            def judge(prompt,valid,t,parts):
                self.assertNotIn("Krishna",prompt)
                self.assertEqual(len(parts),2)
                return dict(blue_count=count,blue_prone=prone)
            return f.skin_check(self.s,scene,self.frames[0],judge)
        self.assertTrue(verdict(2,False))
        self.assertTrue(verdict(1,True))
        self.assertFalse(verdict(1,False))
        with self.assertRaises(RuntimeError):
            f.skin_check(self.s,scene,self.frames[0],lambda *a: {})

    def test_file_change_after_review(self):
        with tempfile.TemporaryDirectory() as d, patch("publication.check"), patch("film_review.inspect"):
            path=Path(d)/"movie.mp4"
            path.write_bytes(b"original")
            with patch("film_review.visual",side_effect=lambda *a:path.write_bytes(b"changed")):
                with self.assertRaisesRegex(ValueError,"changed"):
                    f.check(path,self.s)
