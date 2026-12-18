import datetime as dt
import os
import subprocess
from datetime import timedelta
from unittest import TestCase
from unittest.mock import patch

import checks
import morning
import publishing_slot
from checks import IST, instant

DAY = "2026-12-19"


def row(slot, day=DAY):
    return dict(slot_tag=f"reels-slots/{day}-{slot}", youtube_video_id="yt", instagram_media_id="ig",
                platforms=["youtube", "instagram"])


def every_minute(day=DAY):
    start = instant(day, "00:00")
    for minute in range(1440):
        yield start + timedelta(minutes=minute)


def arguments(action):
    pairs = action["args"]
    assert pairs[0::2] == ["-f"] * (len(pairs) // 2)
    return dict(item.split("=", 1) for item in pairs[1::2])


class Infrastructure:
    """Stands in for the GitHub API: tags, workflow dispatch and the saved receipts."""

    def __init__(self, rows=(), renders_succeed=False):
        self.rows = list(rows)
        self.renders_succeed = renders_succeed
        self.claims = set()
        self.dispatched = []
        self.fail_dispatch = False
        self.released = []

    def gh(self, *args):
        if args[:2] == ("workflow", "run"):
            if self.fail_dispatch:
                raise subprocess.CalledProcessError(1, "gh")
            self.dispatched.append(args)
            if self.renders_succeed:   # the dispatched run finishes and saves its receipts
                values = dict(item.split("=", 1) for item in args if "=" in item)
                if values.get("slot"):
                    self.rows.append(row(values["slot"]))
            return "queued"
        if args[:3] == ("api", "-X", "DELETE"):
            name = args[3].split("tags/reels-batches/")[1]
            self.claims.discard(name)
            self.released.append(name)
            return ""
        if args[:2]==("run","list"):
            return "in_progress" if getattr(self,"busy",False) else ""
        if "matching-refs/tags/" in args[1]:
            return ""
        raise AssertionError(args)

    def claim(self, repo, name):
        if name in self.claims:
            return False
        self.claims.add(name)
        return True

    def patches(self):
        return (patch.object(checks, "gh", self.gh), patch.object(checks, "claim", self.claim))


def run_ticks(infra, ticks):
    patches = infra.patches()
    with patches[0], patches[1]:
        for tick in ticks:
            checks.catchup("owner/project", tick, infra.rows)


class DecisionTests(TestCase):
    def test_nothing_to_do_when_both_are_recorded(self):
        rows = [row("morning"), row("evening")]
        for now in every_minute():
            self.assertEqual(checks.decide(now, rows), [])

    def test_batch_window_repeats_the_original_04_05_06_attempts(self):
        for now in every_minute():
            minute = now.hour * 60 + now.minute
            both = checks.decide(now, [])
            only_evening = checks.decide(now, [row("morning")])
            if 240 <= minute < 420:
                attempt = f"{now.hour:02d}:00"
                self.assertEqual(len(both), 1)
                self.assertEqual(both[0]["claim"], f"{DAY}-{attempt.replace(':', '')}")
                self.assertEqual(arguments(both[0]), dict(batch_day=DAY, slot="morning", dry_run="false",
                                                          attempt=attempt, follow_evening="true"))
                self.assertEqual(arguments(only_evening[0])["slot"], "evening")
                self.assertEqual(arguments(only_evening[0])["follow_evening"], "false")

    def test_exact_window_edges(self):
        def first(clock, rows):
            plan = checks.decide(instant(DAY, clock), rows)
            return arguments(plan[0]) if plan else None
        self.assertIsNone(first("03:59", []))
        self.assertEqual(first("04:00", [])["attempt"], "04:00")
        self.assertEqual(first("06:59", [])["attempt"], "06:00")
        # The morning batch is refused from 07:00, so the evening is rebuilt instead.
        self.assertEqual(first("07:00", [])["attempt"], "recovery")
        self.assertEqual(first("07:00", [])["slot"], "evening")
        self.assertIsNone(first("07:44", [row("evening")]))
        # After the 07:45 release time a missed morning reel is published immediately.
        self.assertEqual(first("07:45", [row("evening")]), dict(slot="morning", dry_run="false",
                                                                 attempt="late", follow_evening="false"))
        self.assertIsNotNone(first("11:59", [row("evening")]))
        self.assertIsNone(first("12:00", [row("evening")]))
        self.assertEqual(first("17:59", [row("morning")])["attempt"], "recovery")
        self.assertIsNone(first("18:00", [row("morning")]))
        self.assertIsNone(first("19:59", [row("morning")]))
        self.assertEqual(first("20:00", [row("morning")]), dict(slot="evening", dry_run="false",
                                                                 attempt="late", follow_evening="false"))
        self.assertIsNotNone(first("21:19", [row("morning")]))
        self.assertIsNone(first("21:20", [row("morning")]))
        self.assertIsNone(first("22:00", [row("morning")]))

    def test_every_dispatch_is_accepted_by_the_reels_workflow_gate(self):
        """The scheduler must never dispatch a run that reels.yml refuses straight away."""
        states = ([], [row("morning")], [row("evening")])
        for rows in states:
            for now in every_minute():
                for action in checks.decide(now, rows):
                    values = arguments(action)
                    self.assertEqual(values["dry_run"], "false")
                    if values.get("batch_day"):
                        window = morning.resolve(now, values["slot"], values["batch_day"],
                                                 values["attempt"] == "recovery")
                        self.assertEqual(window, f"{DAY} {values['slot']}")
                    else:
                        self.assertEqual(publishing_slot.current_slot(now), f"{DAY} {values['slot']}")

    def test_slot_with_a_reservation_tag_is_not_dispatched(self):
        now = instant(DAY, "05:20")
        self.assertEqual(arguments(checks.decide(now, [], {"morning"})[0])["slot"], "evening")
        self.assertEqual(checks.decide(now, [], {"morning", "evening"}), [])

    def test_morning_is_listed_before_evening(self):
        plan = checks.decide(instant(DAY, "09:00"), [])
        self.assertEqual([arguments(a).get("slot") for a in plan], ["morning", "evening"])

    def test_late_publishing_can_be_limited_or_disabled(self):
        now = instant(DAY, "09:00")
        with patch.dict(os.environ, {"LATE_MORNING_UNTIL": "off"}):
            self.assertEqual([arguments(a)["slot"] for a in checks.decide(now, [])], ["evening"])
        with patch.dict(os.environ, {"LATE_MORNING_UNTIL": "08:30"}):
            self.assertEqual(len(checks.decide(instant(DAY, "09:00"), [row("evening")])), 0)
            self.assertEqual(len(checks.decide(instant(DAY, "08:00"), [row("evening")])), 1)
        with patch.dict(os.environ, {"LATE_EVENING_UNTIL": "off"}):
            self.assertEqual(checks.decide(instant(DAY, "20:00"), [row("morning")]), [])


class IdempotenceTests(TestCase):
    def test_repeated_ticks_dispatch_once(self):
        infra = Infrastructure()
        run_ticks(infra, [instant(DAY, "04:00") + timedelta(minutes=m) for m in range(0, 60, 5)])
        self.assertEqual(len(infra.dispatched), 1)

    def test_active_job_and_evening_cutoff(self):
        infra=Infrastructure([row("morning")])
        infra.busy=True
        run_ticks(infra,[instant(DAY,"20:00")])
        self.assertFalse(infra.dispatched)
        infra.busy=False
        run_ticks(infra,[instant(DAY,x) for x in ("19:42","19:52","20:01","20:39","21:02","21:20","21:45")])
        self.assertEqual(len(infra.dispatched),3)

    def test_each_attempt_is_claimed_once(self):
        infra = Infrastructure()
        run_ticks(infra, [instant(DAY, "04:07") + timedelta(minutes=10 * i) for i in range(18)])
        attempts = [dict(a.split("=", 1) for a in call if "=" in a)["attempt"] for call in infra.dispatched]
        self.assertEqual(attempts, ["04:00", "05:00", "06:00"])

    def test_wake_and_tick_share_one_claim(self):
        """An armed 04:00 timer and a catch-up tick for the same attempt must not both dispatch."""
        infra = Infrastructure()
        infra.claims.add(f"{DAY}-0400")
        run_ticks(infra, [instant(DAY, "04:30")])
        self.assertEqual(infra.dispatched, [])

    def test_failed_dispatch_releases_the_claim_so_the_next_tick_retries(self):
        infra = Infrastructure()
        infra.fail_dispatch = True
        with self.assertRaises(subprocess.CalledProcessError):
            run_ticks(infra, [instant(DAY, "04:07")])
        self.assertEqual(infra.claims, set())
        self.assertEqual(infra.released, [f"{DAY}-0400"])
        infra.fail_dispatch = False
        run_ticks(infra, [instant(DAY, "04:17")])
        self.assertEqual(len(infra.dispatched), 1)

    def test_claimed_morning_does_not_starve_the_evening(self):
        infra = Infrastructure()
        infra.claims.add(f"{DAY}-morning-late-03")
        run_ticks(infra, [instant(DAY, "09:15")])
        self.assertEqual(len(infra.dispatched), 1)
        self.assertEqual(dict(a.split("=", 1) for a in infra.dispatched[0] if "=" in a)["slot"], "evening")

    def test_dry_run_dispatches_and_claims_nothing(self):
        infra = Infrastructure()
        patches = infra.patches()
        with patches[0], patches[1]:
            plan = checks.catchup("owner/project", instant(DAY, "05:00"), [], dry_run=True)
        self.assertEqual(len(plan), 1)
        self.assertEqual((infra.claims, infra.dispatched), (set(), []))


class IncidentReplay(TestCase):
    """2026-12-18: the 04:00 and 05:00 IST cron events never arrived and the 06:00 one came at 07:08."""

    ticks = ([instant(DAY, "07:08")]
             + [instant(DAY, "07:17") + timedelta(minutes=10 * i) for i in range(6)]
             + [instant(DAY, "08:43") + timedelta(minutes=30 * i) for i in range(10)])

    def test_only_one_late_tick_still_recovers_both_reels(self):
        infra = Infrastructure(renders_succeed=True)
        run_ticks(infra, self.ticks)
        slots = [dict(a.split("=", 1) for a in call if "=" in a) for call in infra.dispatched]
        self.assertEqual([(s["slot"], s["attempt"]) for s in slots],
                         [("evening", "recovery"), ("morning", "late")])
        self.assertEqual({r["slot_tag"] for r in infra.rows},
                         {f"reels-slots/{DAY}-morning", f"reels-slots/{DAY}-evening"})

    def test_failing_renders_are_retried_once_per_three_hour_bucket_not_every_tick(self):
        infra = Infrastructure(renders_succeed=False)
        run_ticks(infra, self.ticks)
        claims = sorted(c for c in infra.claims)
        self.assertEqual(len(claims), len(set(claims)))
        # 07:08-13:13 spans four 3-hour buckets (06-08, 09-11, 12-14 for the evening, 07:45-12:00 for the morning)
        self.assertLessEqual(len(infra.dispatched), 6)
        self.assertGreater(len(infra.dispatched), 2)

    def test_old_behaviour_dispatched_nothing(self):
        import batch
        day, slots = batch.plan(instant(DAY, "07:08"), "")
        self.assertEqual([s["at"] for s in slots], ["07:25"])   # audit only, no generation timer left


class WakeTests(TestCase):
    """wake() must not burn an attempt when the history lookup fails before anything was dispatched."""

    def setUp(self):
        self.clock = instant(DAY, "04:00")
        outer = self

        class FakeDT(dt.datetime):
            @classmethod
            def now(cls, tz=None):
                return outer.clock.astimezone(tz) if tz else outer.clock

        self.fake = FakeDT

    def run_wake(self, infra, at="04:00", history=None):
        patches = infra.patches()
        with patches[0], patches[1], patch.object(checks, "datetime", self.fake), \
                patch.object(checks, "wait_until", lambda epoch: None), \
                patch.object(checks, "history", history or (lambda repo: infra.rows)):
            checks.wake("owner/project", DAY, at)

    def test_history_failure_releases_claim(self):
        infra = Infrastructure()

        def broken(repo):
            raise RuntimeError("API unavailable")
        with self.assertRaises(RuntimeError):
            self.run_wake(infra, history=broken)
        self.assertNotIn(f"{DAY}-0400", infra.claims)
        # A chain dispatch for tomorrow still happens, as before.
        self.assertTrue(any(c[:3] == ("workflow", "run", "daily.yml") for c in infra.dispatched))

    def test_successful_dispatch_keeps_claim(self):
        infra = Infrastructure()
        self.run_wake(infra)
        self.assertIn(f"{DAY}-0400", infra.claims)
        reels = [c for c in infra.dispatched if c[2] == "reels.yml"]
        self.assertEqual(len(reels), 1)
        self.assertIn("follow_evening=true", reels[0])


class DeadlineTests(TestCase):
    def test_prewrite_deadline(self):
        tag=f"reels-slots/{DAY}-evening"
        publishing_slot.guard_request(tag,instant(DAY,"21:19"))
        for clock in ("21:20","21:21","23:59"):
            with self.assertRaises(RuntimeError):
                publishing_slot.guard_request(tag,instant(DAY,clock))

    @patch("checks.gh")
    def test_resume_only_before_instagram_request(self,gh):
        tag=f"refs/tags/reels-slots/{DAY}-morning"
        record=dict(row("morning"),platforms=["youtube"],instagram_media_id=None,run_id="123")
        def check():
            return checks.resume_instagram("owner/project",instant(DAY,"09:30"),[record])
        gh.side_effect=["completed",tag,""]
        self.assertEqual(arguments(check()[0])["attempt"],"resume")
        gh.side_effect=["completed",tag,tag.replace("tags/","tags/instagram-publish/")]
        self.assertEqual(check(),[])
        gh.side_effect=["in_progress"]
        self.assertEqual(check(),[])
        gh.side_effect=["completed",""]
        self.assertEqual(check(),[])
