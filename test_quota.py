import unittest
from unittest.mock import patch,Mock
from pathlib import Path
import tempfile,os,json
from contextlib import chdir
import workers_budget as quota
import scriptgen
import kaliya_pipeline


class BudgetTests(unittest.TestCase):
    @patch.dict(os.environ,STAGE_RELEASE="1")
    def test_restart_and_reset(self):
        with tempfile.TemporaryDirectory() as folder,chdir(folder):
            self.assertTrue(quota.reserve())
            response=Mock()
            response.json.return_value={"errors":[{"code":4006}]}
            self.assertTrue(quota.quota_response(response))
            self.assertFalse(quota.reserve())
            file,data=quota.state()
            data["day"]="2000-01-01"
            file.write_text(json.dumps(data))
            self.assertTrue(all(quota.reserve() for _ in range(12)))
            self.assertFalse(quota.reserve())

    @patch.dict(os.environ,SAVE_IMAGE_QUOTA="1",RUNNER_ENVIRONMENT="github-hosted")
    @patch.object(scriptgen,"GEMINI_API_KEY","")
    @patch("runner_ai.generate",return_value={"approved":[1]})
    @patch("backup_ai.generate")
    def test_review_avoids_workers(self,cloud,local):
        self.assertEqual(scriptgen.gemini_json("review",lambda r:True,image_parts=[{}]),{"approved":[1]})
        cloud.assert_not_called()
        local.assert_called_once()

    def test_story_boundary(self):
        self.assertIsNone(kaliya_pipeline.plan({"topic_title":"Hanuman crosses the ocean"}))
        with patch.object(Path,"is_file",return_value=True):
            self.assertIsNone(kaliya_pipeline.plan(dict(topic_title="Krishna subdues Kaliya",scenes=[{"image_prompt":"unrelated"}])))
            scenes=[{"image_prompt":p} for p in ("Krishna jumps","Krishna dancing","mercy")]
            got=kaliya_pipeline.plan(dict(topic_title="Krishna subdues Kaliya",scenes=scenes))
            self.assertEqual(got[1],["jump","dance","mercy"])
