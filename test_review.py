import unittest
from unittest.mock import patch, Mock
import os
import uploaders
import assemble


@patch.dict(os.environ,YT_CHANNEL_ID="UCtest",YT_DATA_API_KEY="test")
@patch("uploaders.instagram_account",return_value=("https://example.invalid","account",{}))
class Review(unittest.TestCase):
    @patch("uploaders.requests.get")
    def test_previous_day_is_safe_and_current_short_blocks(self,get,account):
        ig=Mock(ok=True)
        ig.json.return_value={"data":[]}
        yt=Mock(ok=True)
        for day in ("15","16"):
            get.side_effect=[ig,yt]
            yt.json.return_value={"items":[{"contentDetails":{"videoPublishedAt":f"2026-12-{day}T02:30:00Z"}}]}
            if day=="15":
                uploaders.check_empty_slot("reels-slots/2026-12-16-morning")
            else:
                with self.assertRaises(RuntimeError):
                    uploaders.check_empty_slot("reels-slots/2026-12-16-morning")

    @patch("uploaders.requests.get")
    def test_instagram_blocks_both(self,get,account):
        get.return_value.json.return_value={"data":[{"media_product_type":"REELS","timestamp":"2026-12-16T02:30:00+0000"}]}
        with self.assertRaisesRegex(RuntimeError,"Instagram Reel"):
            uploaders.check_empty_slot("reels-slots/2026-12-16-morning")
        get.assert_called_once()

    def test_non_artifact_paths_rejected(self,account):
        with self.assertRaises(ValueError):
            assemble.selected(["../outside"])
