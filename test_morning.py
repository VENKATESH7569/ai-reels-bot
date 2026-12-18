import os
import unittest
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
import morning
import batch
import checks
import json

import release_morning
import uploaders


class MorningTests(unittest.TestCase):
    tag = "reels-slots/2026-12-15-morning"

    def test_batch(self):
        local = datetime(2026,12,14,22,tzinfo=morning.IST)
        start = local.replace(day=15,hour=4)
        self.assertEqual(list(dict(checks.eligible(local,"2026-12-15"))),list(checks.TIMES))
        for hour in (4,5,6):
            self.assertEqual(list(checks.eligible(start.replace(hour=hour),"")),[(f"0{hour}:00",0)])
        self.assertFalse(list(checks.eligible(start.replace(hour=7),"")))
        for slot in ("morning", "evening"):
            self.assertEqual(morning.resolve(start,slot,"2026-12-15"),"2026-12-15 "+slot)
            for dt in [local,start.replace(hour=8 if slot=="evening" else 7,minute=30),start.replace(day=16)]:
                with self.assertRaises(ValueError):
                    morning.resolve(dt,slot,"2026-12-15")
        self.assertEqual(morning.target("reels-slots/2026-12-19-evening"),datetime(2026,12,19,14,30,tzinfo=timezone.utc))
        self.assertEqual(morning.target(self.tag),datetime(2026,12,15,2,15,tzinfo=timezone.utc))
        self.assertEqual(morning.target(self.tag.replace("morning","evening")),datetime(2026,12,15,14,tzinfo=timezone.utc))
        self.assertEqual(morning.current_slot(start.replace(hour=7,minute=44)),"")
        self.assertEqual(morning.current_slot(start.replace(hour=7,minute=45)),"2026-12-15 morning")

    def test_manual_deadline(self):
        now = datetime(2026,12,15,7,10,tzinfo=morning.IST)
        with self.assertRaises(ValueError):
            morning.resolve(now,"morning","2026-12-15")
        self.assertEqual(morning.resolve(now,"morning","2026-12-15",True),"2026-12-15 morning")
        with self.assertRaises(ValueError):
            morning.resolve(now.replace(minute=15),"morning","2026-12-15",True)

    def test_clock_wait(self):
        for minute in range(1681):
            name = batch.clock_timer(minute*60)
            hours = 0 if name.endswith("ready") else int(name.split("-")[-1][:-1])
            self.assertTrue(0 <= minute-hours*60 < 300)
            if hours:
                self.assertGreaterEqual(minute-hours*60,30)

    @patch("checks.alert")
    @patch("checks.wait_until")
    @patch("checks.claim")
    @patch("checks.gh")
    def test_retry_only_missing(self,gh,claim,wait,alert):
        day="2026-12-15"
        rows=[]
        for slot in ("morning","evening"):
            tag=f"reels-slots/{day}-{slot}"
            rows.append(dict(slot_tag=tag,youtube_video_id="id",youtube_publish_at=morning.target(tag).isoformat(),instagram_container="cid"))
        def run(at,history):
            gh.reset_mock()
            gh.return_value=json.dumps(history)
            with patch("checks.datetime",wraps=datetime) as clock:
                clock.now.return_value=checks.instant(day,at)
                checks.wake("owner/repo",day,at)
            return [c.args for c in gh.call_args_list if "reels.yml" in c.args]
        self.assertIn("follow_evening=true",run("04:00",[])[0])
        self.assertFalse(run("05:00",rows))
        self.assertFalse(run("06:00",rows))
        self.assertIn("slot=evening",run("05:00",rows[:1])[0])
        self.assertIn("follow_evening=false",run("06:00",rows[1:])[0])
        self.assertFalse(run("07:25",rows))
        alert.assert_not_called()
        with self.assertRaises(RuntimeError):
            run("07:25",[])
        alert.assert_called_once()
        claim.return_value=False
        self.assertFalse(run("04:00",[]))

    def test_release_timers(self):
        for minute in range(1,931):
            name = morning.timer(minute*60)
            hours = 0 if name.endswith("ready") else int(name.split("-")[-1][:-1])
            self.assertTrue(0 < minute-hours*60 < 300)
            if hours:
                self.assertGreaterEqual(minute-hours*60,30)

    @patch("googleapiclient.http.MediaFileUpload")
    @patch("googleapiclient.discovery.build")
    def test_youtube_private_schedule(self, build, media):
        insert=build.return_value.videos.return_value.insert
        insert.return_value.next_chunk.return_value=(None,{"id":"test","status":{}})
        script={"display_title":"Test", "hashtags":[]}
        uploaders.upload_youtube("test.mp4",script,"2026-12-15T02:15:00Z")
        status=insert.call_args.kwargs["body"]["status"]
        self.assertEqual(status["privacyStatus"],"private")
        self.assertEqual(status["publishAt"],"2026-12-15T02:15:00Z")
        self.assertTrue(status["containsSyntheticMedia"])
        uploaders.upload_youtube("test.mp4",script)
        self.assertNotIn("publishAt",insert.call_args.kwargs["body"]["status"])

    @patch("publishing_slot.datetime",new=MagicMock(now=lambda tz: __import__("datetime").datetime.fromisoformat("2026-12-15T07:45:00+05:30")))
    @patch.dict(os.environ, PUBLISH_TAG=tag, GITHUB_REPOSITORY="sample/test", GITHUB_SHA="abc")
    @patch("uploaders.requests.get")
    @patch("uploaders.requests.post")
    @patch("uploaders.reservation_sha", new=lambda:"current")
    @patch("uploaders.subprocess.run")
    def test_instagram_waits_and_deduplicates(self, reserve, post, get):
        clock=[morning.target(self.tag).timestamp()-8]
        deadline=clock[0]+8
        post.return_value.json.return_value={"id":"stub"}
        def sleep(seconds):
            self.assertFalse(post.called)
            clock[0]+=seconds
        with patch("time.time",side_effect=lambda:clock[0]), patch("time.sleep",side_effect=sleep):
            uploaders.publish_instagram("https://example.invalid","account",{},"stub",deadline)
        self.assertEqual(clock[0],deadline)
        post.assert_called_once()
        reserve.side_effect=RuntimeError("already claimed")
        with self.assertRaises(RuntimeError):
            uploaders.publish_instagram("https://example.invalid","account",{},"stub",deadline)
        post.assert_called_once()

    @patch.dict(os.environ, PUBLISH_TAG=tag)
    @patch("release_morning.released",return_value=True)
    @patch("uploaders.publish_instagram")
    def test_previously_claimed_slot(self,publish,claimed):
        with patch("time.time",return_value=morning.target(self.tag).timestamp()-3600):
            release_morning.release()
        publish.assert_not_called()
