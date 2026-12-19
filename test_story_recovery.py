import unittest
from unittest.mock import patch
import scriptgen, runner_ai, failure_notice, checkpoint
from pathlib import Path


class StoryRecovery(unittest.TestCase):
    @patch.dict("os.environ", PUBLISH_TAG="reels-slots/2026-12-19-morning")
    @patch.object(scriptgen, "LANGUAGE", "te")
    @patch("scriptgen.gemini_json", side_effect=AssertionError)
    @patch("cloud_animation.render", return_value=["verified"])
    def test_matsya_recovery(self, render, api):
        import motion_clips, matsya_story, devotional
        row = next(r for r in devotional.EPISODES if r[0] == matsya_story.TITLE)
        episode = dict(zip(("title","deity","source","beats"), row))
        script = scriptgen.write_standalone("mythology", episode, [])
        self.assertEqual(len(script["scenes"]), 10)
        self.assertEqual(motion_clips.prepare(script, [8]*10, "."), ["verified"])
        render.assert_called_once()
        api.assert_not_called()

    @patch.dict("os.environ", RUNNER_ENVIRONMENT="github-hosted",SAVE_IMAGE_QUOTA="1")
    @patch.object(scriptgen,"GEMINI_API_KEY","")
    @patch("runner_ai.start")
    @patch("runner_ai.ask")
    @patch("backup_ai.generate")
    def test_outage(self,cloud,ask,start):
        call = lambda provider:provider("Central deity: Hanuman. Story",lambda o:o.get("valid"),.55)
        cloud.return_value={"valid":True}
        self.assertTrue(scriptgen.gemini_json("prompt",None,backup=call)["valid"])
        ask.assert_not_called()
        cloud.side_effect=RuntimeError("quota")
        ask.side_effect=[dict(scenes=[{"narration":"one"}]),dict(valid=True)]
        self.assertTrue(scriptgen.gemini_json("prompt",None,backup=call)["valid"])
        self.assertIn("1 words",ask.call_args.args[0])
        self.assertEqual(ask.call_args.args[1]["properties"]["characters"]["required"],["Hanuman"])
        ask.side_effect=[{},{}]
        with self.assertRaisesRegex(RuntimeError,"failed validation"):
            scriptgen.gemini_json("prompt",None,backup=call)

    def test_error(self):
        msg=failure_notice.reason("[gemini] HTTP 503\nprivate data\nwrite_standalone\nRunner model output failed validation")
        self.assertIn("503",msg)
        self.assertIn("story",msg)
        self.assertNotIn("private data",msg)

    @patch.dict("os.environ",SAVE_SLOT_PROGRESS="1",STAGE_RELEASE="",PUBLISH_TAG="reels-slots/2026-12-18-morning")
    def test_late_checkpoint(self):
        self.assertEqual(checkpoint.folder(),Path("render-progress"))
