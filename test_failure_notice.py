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
