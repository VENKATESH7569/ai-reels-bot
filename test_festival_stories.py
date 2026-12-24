import unittest
from unittest.mock import patch

from devotional import slot_episode
from episode_library import extend, grounded, RESERVE
from festival_stories import CALENDAR, RESERVED


class Calendar(unittest.TestCase):
    def test_exact_day_and_retries(self):
        for day, (name, ref, *_) in CALENDAR.items():
            tag = "reels-slots/" + day
            am = slot_episode([], tag + "-morning")
            pm = slot_episode([], tag + "-evening")
            self.assertEqual(am["occasion"], name)
            self.assertEqual(am["episode_id"], ref)
            self.assertIs(grounded(am), am)
            self.assertNotEqual(am["title"], pm["title"])
            history = [
                dict(slot_tag=tag + "-morning", topic=am["title"], episode_id=ref)
            ]
            self.assertEqual(pm, slot_episode(history, tag + "-evening"))
            self.assertEqual(am, slot_episode(history, tag + "-morning"))

    def test_dasara_and_normal_days(self):
        self.assertEqual(slot_episode([], "2027-10-09-morning")["episode_id"], "v6.108")
        for tag in (
            "2027-10-08-morning",
            "2027-10-10-morning",
            "2028-10-09-morning",
            None,
        ):
            self.assertNotIn("occasion", slot_episode([], tag))
        self.assertNotIn(
            "occasion", slot_episode([{"episode_id": "v6.108"}], "2027-10-09-morning")
        )

    def test_rank_without_spending_festival_stories(self):
        history = [dict(episode_id=x[0]) for x in RESERVE]
        while len(history) % 3:
            history.append({})
        with patch(
            "episode_library.passage",
            side_effect=[("A journey to the city", ""), ("The rescue of a friend", "")],
        ) as source:
            self.assertEqual(extend(history)["title"], "The rescue of a friend")
            self.assertFalse(
                RESERVED.intersection(c.args[0] for c in source.call_args_list)
            )
