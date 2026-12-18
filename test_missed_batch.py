from datetime import timedelta
from unittest import TestCase
from unittest.mock import patch

import batch
import checks


class MissedBatchTests(TestCase):
    date = "2026-12-18"

    def test_actual_delay(self):
        now = checks.instant(self.date, "07:09")
        day, slots = batch.plan(now, "")
        self.assertEqual(day, self.date)
        self.assertEqual(slots, [{"at":"07:25", "timer":"ist-morning-ready"}])

    def test_every_minute_has_a_plan(self):
        for minute in range(1440):
            now = checks.instant(self.date, "00:00") + timedelta(minutes=minute)
            day, slots = batch.plan(now, "")
            self.assertEqual(day, "2026-12-19" if minute >= 1200 else self.date)
            self.assertEqual(slots[-1]["at"], "07:25")
            if minute < 240 or minute >= 1200:
                self.assertEqual([s["at"] for s in slots], list(checks.TIMES))
            if minute >= 420 and minute < 1200:
                self.assertEqual(len(slots), 1)

    @patch("checks.gh",return_value="0")
    @patch("checks.alert")
    def test_missing_timer_email(self, alert, gh):
        checks.audit("owner/project", checks.instant(self.date, "07:24"), [])
        alert.assert_not_called()
        checks.audit("owner/project", checks.instant(self.date, "10:15"), [])
        alert.assert_called_once()
        _, title, reason = alert.call_args.args
        self.assertIn("Posting failed",title)
        self.assertIn("morning video missing",reason)
        self.assertIn("No 04:00",reason)

    @patch("checks.alert")
    def test_catchup_receipts_and_stalled_release(self, alert):
        rows = [dict(slot_tag=f"reels-slots/{self.date}-{slot}",youtube_video_id="test",
                     instagram_media_id="ig",platforms=["youtube","instagram"])
                for slot in ("morning","evening")]
        now = checks.instant(self.date,"10:15")
        checks.audit("owner/project",now,rows)
        alert.assert_not_called()
        rows[0].update(instagram_media_id="",instagram_queued=True, video_sha256="abc",
                       youtube_publish_at=checks.target(rows[0]["slot_tag"]).isoformat())
        checks.audit("owner/project",now,rows)
        alert.assert_called_once()
        self.assertIn("Instagram",alert.call_args.args[2])

    @patch("checks.alert")
    def test_evening_grace_period(self, alert):
        day = "2026-12-19"
        rows = [dict(slot_tag=f"reels-slots/{day}-{slot}",youtube_video_id="test",
                     instagram_media_id="ig",platforms=["youtube","instagram"])
                for slot in ("morning","evening")]
        rows[1].update(instagram_media_id="",instagram_queued=True, video_sha256="abc",
                       youtube_publish_at=checks.target(rows[1]["slot_tag"]).isoformat())
        for clock in ["19:50", "20:00", "20:19"]:
            checks.audit("owner/project",checks.instant(day,clock),rows)
        alert.assert_not_called()
        checks.audit("owner/project",checks.instant(day,"20:20"),rows)
        alert.assert_called_once()
