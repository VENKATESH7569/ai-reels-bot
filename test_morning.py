import os
import unittest
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
import morning
from next_slot import following
import release_morning
import uploaders


class MorningTests(unittest.TestCase):
    tag = "reels-slots/2026-12-15-morning"

    def test_rollover_and_timezone(self):
        local = datetime(2026, 12, 14, 22, 0, tzinfo=morning.IST)
        self.assertEqual(morning.resolve(local, "next-morning", ""), "2026-12-15 morning")
        self.assertEqual(morning.target(self.tag), datetime(2026,12,15,2,30,tzinfo=timezone.utc))
        self.assertEqual(morning.resolve(local,"",""), "2026-12-14 evening")
        self.assertEqual(morning.resolve(local,"","13 22 * * *"), "")
        for h,m in [(3,43),(5,13),(6,42),(7,32)]:
            now=local.replace(day=15,hour=h,minute=m)
            self.assertEqual(morning.resolve(now,"","13 22 * * *"),"2026-12-15 morning")
            self.assertEqual(morning.resolve(now,"",""),"")

    def test_handoff(self):
        row=dict(slot_tag=self.tag,platforms=['youtube','instagram'],youtube_video_id='a',instagram_media_id='b')
        now=datetime(2026,12,15,8,1,tzinfo=morning.IST)
        self.assertEqual(following([row],self.tag,now),'next-evening')
        self.assertEqual(morning.resolve(now,'next-evening',''),'2026-12-15 evening')
        evening=self.tag.replace('morning','evening')
        self.assertEqual(morning.target(evening),datetime(2026,12,15,14,tzinfo=timezone.utc))
        second=dict(row,slot_tag=evening)
        self.assertIsNone(following([row,second],self.tag,now))
        self.assertIsNone(following([dict(row,platforms=['youtube'])],self.tag,now))
        now=now.replace(hour=19,minute=30)
        self.assertIsNone(following([row],self.tag,now))
        self.assertEqual(following([second],evening,now),'next-morning')
        self.assertEqual(morning.resolve(now,'next-morning',''),'2026-12-16 morning')
        with self.assertRaises(ValueError):
            morning.resolve(now,'next-evening','')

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
        uploaders.upload_youtube("test.mp4",script,"2026-12-15T02:30:00Z")
        status=insert.call_args.kwargs["body"]["status"]
        self.assertEqual(status["privacyStatus"],"private")
        self.assertEqual(status["publishAt"],"2026-12-15T02:30:00Z")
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
