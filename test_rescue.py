import unittest
from datetime import timedelta
from unittest.mock import patch
import release_morning as r
from replace_pending import pending


class Recovery(unittest.TestCase):
    def setUp(self):
        self.tag="reels-slots/2027-01-02-evening"
        self.now=r.target(self.tag)-timedelta(hours=2)
        self.row=dict(slot_tag=self.tag,run_id="99",instagram_queued=True,instagram_provider="windsor",
                      video_sha256="digest",youtube_video_id="original",platforms=["youtube"],
                      youtube_publish_at="2027-01-02T14:30:00Z")

    @patch("release_morning.released",return_value=False)
    def test_eligible(self,marker):
        self.assertEqual(r.recoverable([self.row],99,self.now),self.tag)
        self.assertIs(pending([self.row],self.tag,"original",self.now),self.row)
        changed=dict(self.row,run_id="101",release_run_id="99")
        self.assertEqual(r.recoverable([changed],99,self.now),self.tag)
        marker.return_value=True
        self.assertIsNone(r.recoverable([self.row],99,self.now))

    def test_ambiguous_or_already_sent(self):
        for rows in ([],[self.row,self.row],[dict(self.row,instagram_media_id="1")],
                     [dict(self.row,instagram_queued=False)],[dict(self.row,platforms=["youtube","instagram"])]):
            self.assertIsNone(r.recoverable(rows,99,self.now))
            with self.assertRaises(ValueError):
                pending(rows,self.tag,"original",self.now)
        with self.assertRaises(ValueError):
            pending([self.row],self.tag,"wrong",self.now)
        with self.assertRaises(ValueError):
            pending([self.row],self.tag,"original",r.target(self.tag))
        self.assertIsNone(r.recoverable([self.row],100,self.now))
        self.assertIsNone(r.recoverable([self.row],99,self.now+timedelta(days=1)))
        with self.assertRaises(RuntimeError):
            r.recoverable([self.row],99,self.now+timedelta(hours=4))
