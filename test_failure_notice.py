import unittest
from unittest.mock import patch
import failure_notice as notice


class Alerts(unittest.TestCase):
    @patch.dict("os.environ",GITHUB_RUN_ID="100")
    @patch("failure_notice.alert")
    @patch("failure_notice.gh")
    def test_failure_details(self,gh,alert):
        gh.side_effect=['{"jobs":[{"name":"make-and-post","conclusion":"failure","id":1}]}',
                        'private text\nRuntimeError: Could not verify illustrations for scenes 2, 4']
        notice.notify("owner/repo","morning")
        _,title,body=alert.call_args.args
        self.assertIn("Posting failed",title)
        self.assertIn("2, 4",body)
        self.assertNotIn("private text",body)

    def test_instagram(self):
        self.assertIn("blocked",notice.reason("5258005"))
        self.assertIn("duplicate",notice.reason("Unmatched Reel"))
        self.assertIn("not confirmed",notice.reason("execute_action"))

    @patch.dict("os.environ",GITHUB_RUN_ID="100")
    @patch("failure_notice.alert")
    @patch("failure_notice.gh")
    def test_changed_clip_failure_subject(self,gh,alert):
        gh.side_effect=['{"jobs":[{"name":"make-and-post","conclusion":"failure","id":1}]}',
                        'RuntimeError: No matching motion clip for scene 1']
        notice.notify("owner/repo","morning")
        self.assertIn("scene 1",alert.call_args.args[1])

    def test_quota_preserved_before_cleanup(self):
        msg=notice.reason("[clips] scene 2\nRuntimeError: GPU quota unavailable\n"+"artifact "*2000)
        self.assertIn("quota",msg)
        self.assertIn("scene 2",msg)

    @patch.dict("os.environ",GITHUB_RUN_ID="100")
    @patch("failure_notice.notify")
    @patch("failure_notice.gh")
    def test_replay(self,gh,notify):
        import json
        run=dict(display_title="Reel  morning manual publish",path=".github/workflows/reels.yml",
                 head_branch="main",event="workflow_dispatch",conclusion="failure",created_at="2026-12-17T22:30:00Z")
        gh.return_value=json.dumps(run)
        notice.replay("owner/project","102")
        notify.assert_called_once_with("owner/project","2026-12-18 morning")
        gh.return_value=json.dumps(dict(run,conclusion="success"))
        with self.assertRaises(ValueError):
            notice.replay("owner/project","103")
