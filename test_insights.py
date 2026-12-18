import unittest
from unittest.mock import patch
from datetime import datetime, timezone
from dashboard import insights as api

now = datetime.now(timezone.utc)


class Insights(unittest.TestCase):
    def test_age(self):
        self.assertEqual(api.ages([("age18-24", 1), ("25-34", 3), ("unknown", 5)]),
                         {"18-24": 25, "25-34": 75})
        self.assertEqual(api.ages([]), {})

    @patch.dict("os.environ", {}, clear=True)
    @patch("windsor_publish.Windsor")
    def test_instagram(self, client):
        client.return_value.tool.return_value = dict(status="done", data=[
            dict(media_id=2, media_reel_skip_rate=63, media_reel_total_watch_time=9750, media_saved=0),
            dict(media_id=3, media_reel_skip_rate=33)])
        r = dict(igMediaId="2", platforms=["instagram"])
        api.read_instagram([r], {}, now, None)
        client.return_value.verify_profile.assert_called_once()
        self.assertEqual(r["igStats"]["skip"], 63)
        self.assertEqual(r["igStats"]["seconds"], 9.75)
        self.assertEqual(r["saves"], 0)

    @patch.dict("os.environ", {"YT_ANALYTICS_REFRESH_TOKEN":"test", "YT_CHANNEL_ID":"mine"})
    @patch("requests.post")
    def test_channel(self, oauth):
        oauth.return_value.json.return_value = dict(access_token="test")
        summary = {}
        row = dict(platforms=["youtube"], yt="video", date=now.isoformat())
        api.read_youtube([row], summary, now, lambda *_: {"items":[{"id":"other"}]})
        self.assertEqual(summary["youtubeStatus"], "channel")
        def get(url, args, token):
            if "mine" in args:
                return {"items":[{"id":"mine"}]}
            return dict(columnHeaders=[], rows={
                "ageGroup": [["age18-24", 100]],
                "video": [["video", 2, 12, 50, 1, 3]],
                "elapsedVideoTimeRatio": [[i/10, 1-i/10] for i in range(1,11)]
            }[args["dimensions"]])
        api.read_youtube([row], summary, now, get)
        self.assertEqual(row["ytStats"]["seconds"], 120)
        self.assertEqual(len(row["ytStats"]["curve"]), 10)
