from pathlib import Path
import tempfile, os, unittest
from unittest.mock import patch, Mock
import motion_clips as mc, failure_notice, publication


class MotionTests(unittest.TestCase):
    def setUp(self):
        self.scene = dict(
            image_prompt="Hanuman leaps", narration="a true test of a video"
        )
        self.s = dict(
            topic_title="Hanuman meets Surasa",
            characters={"Hanuman": "golden fur"},
            scenes=[self.scene],
        )

    def test_remote_safety(self):
        for url in [
            "file:///etc/passwd",
            "https://example.org.evil/clip",
            "http://example.org/a",
        ]:
            with self.assertRaises(ValueError):
                mc.download(url, "example.org", "unused")
        self.assertIn(
            "golden fur", mc.animate_prompt(self.s, self.scene)["image_prompt"]
        )

    @patch("motion_clips.requests.get")
    def test_licensed_only(self, get):
        info = dict(
            extmetadata={"LicenseShortName": {"value": "CC0"}},
            url="test",
            descriptionurl="source",
            size=20345,
            height=1080,
            mime="video/webm",
        )
        bad = dict(info, extmetadata={"LicenseShortName": {"value": "CC BY-NC"}})
        get.return_value.json.return_value = {
            "query": {"pages": [{"imageinfo": [bad, info]}]}
        }
        self.assertEqual(len(list(mc.commons("hanuman"))), 1)

    @patch("scriptgen.discover_models", return_value=["mock"])
    @patch("scriptgen._call",autospec=True)
    def test_motion_guard(self, call, models):
        import json

        fields = dict.fromkeys(
            (
                "identity",
                "action",
                "body_motion",
                "anatomy",
                "composition",
                "original_animation",
            ),
            True,
        )
        for val in [True, False, "true"]:
            fields["body_motion"] = val
            call.return_value.json.return_value = {
                "candidates": [{"content": {"parts": [{"text": json.dumps(fields)}]}}]
            }
            if isinstance(val, bool):
                self.assertEqual(mc.verify(self.s, self.scene, []), val)
            else:
                with self.assertRaisesRegex(RuntimeError, "review unavailable"):
                    mc.verify(self.s, self.scene, [])

    @patch("motion_clips.stationary", new=lambda p: False)
    @patch("motion_clips.search", return_value=[])
    @patch("motion_clips.subprocess.check_output", return_value=b"5.1")
    @patch("motion_clips.sample", return_value=[{}])
    @patch("motion_clips.verify", return_value=True)
    @patch("motion_clips.wan", side_effect=ValueError("unavailable"))
    @patch("motion_clips.generate")
    def test_generated_and_cached(self, generate, wan, verify, sample, probe, search):
        generate.side_effect = lambda scene, t, path: Path(path).write_bytes(b"test")
        with tempfile.TemporaryDirectory() as tmp, patch(
            "checkpoint.folder", return_value=Path(tmp)
        ):
            for _ in range(2):
                self.assertEqual(len(mc.prepare(self.s, [5], tmp)), 1)
            generate.assert_called_once()
            self.assertEqual(verify.call_count, 2)
            verify.return_value = False
            with self.assertRaisesRegex(RuntimeError, "No matching motion clip"):
                mc.prepare(self.s, [5], tmp)

    @patch.dict(os.environ, REQUIRE_MOTION_CLIPS="1")
    def test_hold(self):
        self.scene["narration"] = " ".join(map(str, range(50)))
        self.s.update(display_title="test", source="test")
        with self.assertRaisesRegex(ValueError, "Unverified motion"):
            publication.check(self.s, [], rendered=True)
        self.assertIn(
            "scene 2", failure_notice.reason("No matching motion clip for scene 2")
        )
        self.assertIn("quota", failure_notice.reason("GPU quota unavailable"))

    @patch("scriptgen.discover_models", return_value=[])
    @patch("backup_ai.CF_ACCOUNT_ID", "mock")
    @patch("backup_ai.CF_API_TOKEN", "mock")
    @patch("backup_ai.generate")
    def test_cloud_backup(self, cloud, models):
        fields = dict.fromkeys(
            (
                "identity",
                "action",
                "body_motion",
                "anatomy",
                "composition",
                "original_animation",
            ),
            True,
        )

        def review(prompt, validator, temp, parts):
            self.assertTrue(validator(fields))
            self.assertFalse(validator({"identity": True}))
            return fields

        cloud.side_effect = review
        self.assertTrue(mc.verify(self.s, self.scene, [{}]))
        fields["body_motion"] = False
        self.assertFalse(mc.verify(self.s, self.scene, [{}]))

    def test_camera_only_and_wrist_action(self):
        import numpy as np

        pose = np.zeros((33, 3))
        pose[[11, 23, 13, 15]] = [[80, 60, 1], [80, 200, 1], [40, 130, 1], [30, 190, 1]]
        frames = []
        for i in range(5):
            f = pose.copy()
            f[:, :2] = pose[:, :2] * (1 + 0.08 * i) + [12 * i, 20 * i]
            frames.append(f)
        self.assertLess(mc.pose_motion(frames), 0.01)
        for i, f in enumerate(frames):
            f[15, 1] -= i * 25
        self.assertGreater(mc.pose_motion(frames), 0.18)
        self.assertIsNone(mc.pose_motion([]))

    @patch("motion_clips.job", return_value=[{"url": mc.FLUX + "/frame.png"}])
    @patch("motion_clips.requests.get")
    @patch("motion_clips.wan_segment")
    @patch("motion_clips.ff")
    def test_continuation(self, ff, segment, get, job):
        get.return_value.content = b"first"
        get.return_value.headers = {"Content-Type": "image/png"}
        ff.return_value = b"last"
        mc.wan(self.s, self.scene, 9, "out.mp4")
        self.assertEqual(segment.call_count, 2)
        self.assertEqual(segment.call_args_list[0].args[2], 4.5)
        self.assertTrue(segment.call_args_list[1].args[0].endswith("bGFzdA=="))
        self.assertIn("concat=n=2", str(ff.call_args))

    @patch("backup_ai.CF_ACCOUNT_ID","configured")
    @patch("backup_ai.CF_API_TOKEN","configured")
    @patch("scriptgen.discover_models",return_value=["example"])
    @patch("scriptgen.requests.post")
    def test_real_review_adapter(self,post,models):
        import json
        fields=dict.fromkeys(("identity","action","body_motion","anatomy","composition","original_animation"),True)
        post.return_value.status_code=200
        post.return_value.json.return_value={"candidates":[{"content":{"parts":[{"text":json.dumps(fields)}]}}]}
        self.assertTrue(mc.verify(self.s,self.scene,[{}]))
        self.assertEqual(post.call_args.kwargs["timeout"],(10,25))
