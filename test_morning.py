import os
import unittest
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
import morning
import batch

import release_morning
import uploaders


class MorningTests(unittest.TestCase):
    tag = "reels-slots/2026-12-15-morning"

    def test_batch(self):
        local = datetime(2026,12,14,22,tzinfo=morning.IST)
        start = local.replace(day=15,hour=5)
        self.assertEqual(morning.batch_time(local),start)
        self.assertEqual(morning.batch_time(start),start)
        self.assertIsNone(morning.batch_time(start.replace(hour=6)))
        for slot in ("morning", "evening"):
            self.assertEqual(morning.resolve(start,slot,"2026-12-15"),"2026-12-15 "+slot)
            for dt in [local,start.replace(hour=7,minute=30),start.replace(day=16)]:
                with self.assertRaises(ValueError):
                    morning.resolve(dt,slot,"2026-12-15")
        self.assertEqual(morning.target(self.tag),datetime(2026,12,15,2,15,tzinfo=timezone.utc))
        self.assertEqual(morning.target(self.tag.replace("morning","evening")),datetime(2026,12,15,14,tzinfo=timezone.utc))
        self.assertEqual(morning.current_slot(start.replace(hour=7,minute=44)),"")
        self.assertEqual(morning.current_slot(start.replace(hour=7,minute=45)),"2026-12-15 morning")

    def test_clock_wait(self):
        for minute in range(1441):
            name = batch.clock_timer(minute*60)
            hours = 0 if name.endswith("ready") else int(name.split("-")[-1][:-1])
            self.assertTrue(0 <= minute-hours*60 < 300)
            if hours:
                self.assertGreaterEqual(minute-hours*60,30)

    @patch.dict(os.environ, DAY="2026-12-16", GITHUB_REPOSITORY="sample/test", GITHUB_SHA="abc")
    @patch("batch.wait_until", lambda epoch: None)
    @patch("batch.datetime")
    @patch("batch.subprocess.run")
    def test_one_dispatch(self, cmd, clock):
        clock.now.return_value=datetime(2026,12,16,5,0,tzinfo=morning.IST)
        cmd.return_value.returncode=0
        batch.run("wake")
        self.assertIn("batch_day=2026-12-16",cmd.call_args_list[1].args[0])
        self.assertIn("day=2026-12-17",cmd.call_args_list[2].args[0])
        cmd.reset_mock()
        cmd.return_value.returncode=1
        batch.run("wake")
        self.assertTrue(all("workflow" not in c.args[0] for c in cmd.call_args_list))

    def test_timer_margin(self):
        for minute in range(1,751):
            name=morning.timer(minute*60)
            delay={"ist-release-12h":720,"ist-release-11h":660,"ist-release-10h":600,"ist-morning-ready":0,"ist-morning-8h":480,"ist-morning-5h":300,"ist-morning-2h":120}[name]
            self.assertTrue(0 < minute-delay < 300)
            if delay:
                self.assertGreaterEqual(minute-delay,30)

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

    @patch.dict(os.environ, PUBLISH_TAG=tag, GITHUB_REPOSITORY="sample/test", GITHUB_SHA="abc")
    @patch("uploaders.requests.get")
    @patch("uploaders.requests.post")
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
