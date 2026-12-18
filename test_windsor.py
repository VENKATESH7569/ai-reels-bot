import unittest
from unittest.mock import patch, MagicMock
import windsor_publish as w
import checks


class WindsorTests(unittest.TestCase):
    tag="reels-slots/2026-12-16-evening"

    def test_receipt(self):
        reply="Published video post (Reel) to Instagram account 123. Media id: 456."
        self.assertEqual(w.media_id(reply,"123"),"456")
        for value in [reply.replace("123","111"),"timeout",{},{"error":"fail","media_id":"456"}]:
            with self.assertRaises(RuntimeError):
                w.media_id(value,"123")

    def test_reconcile(self):
        other=[dict(slot_tag=self.tag.replace("evening","morning"),instagram_media_id="456")]
        feed=[dict(media_id="456",media_permalink="https://www.instagram.com/reel/test/",date="2026-12-16")]
        w.check_recent(feed,other,self.tag,"new")
        with self.assertRaises(RuntimeError):
            w.check_recent(feed,[],self.tag,"new")

    @patch("publishing_slot.datetime",new=MagicMock(now=lambda tz: __import__("datetime").datetime.fromisoformat("2026-12-16T19:30:00+05:30")))
    @patch("uploaders.reserve_instagram")
    @patch("uploaders.host_video",return_value="https://example.invalid")
    @patch("windsor_publish.requests.get")
    @patch("windsor_publish.Windsor")
    @patch("morning.wait_until")
    def test_single_write(self,wait,client,get,host,lock):
        get.return_value.__enter__.return_value.iter_content.return_value=iter([b"ftyp"])
        client.return_value.recent.return_value=[]
        client.return_value.publish.side_effect=TimeoutError()
        with self.assertRaises(TimeoutError):
            w.deliver("test.mp4",dict(display_title="story"),self.tag,[],1000)
        lock.assert_called_once_with(self.tag)
        client.return_value.publish.assert_called_once()
        self.assertEqual(wait.call_args.args[0],1000)
        with self.assertRaises(RuntimeError):
            w.deliver("x",{},self.tag,[dict(slot_tag=self.tag,platforms=["instagram"])],1000)
        self.assertEqual(client.return_value.publish.call_count,1)

    def test_queued(self):
        _,problems=checks.check("2026-12-16",[dict(slot_tag=self.tag,instagram_queued=True,
            video_sha256="hash",youtube_video_id="id",youtube_publish_at="2026-12-16T14:00:00Z")])
        self.assertEqual(problems,["morning video missing"])

    @patch("time.sleep")
    @patch("windsor_publish.Windsor")
    def test_read_retry_without_write(self,client,sleep):
        client.return_value.recent.side_effect=[w.requests.Timeout(),[]]
        w.preflight(self.tag,[],"test")
        self.assertEqual(client.return_value.recent.call_count,2)
        client.return_value.publish.assert_not_called()
