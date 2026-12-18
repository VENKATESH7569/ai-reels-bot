import unittest
from unittest.mock import patch
from pathlib import Path
import tempfile
import requests
from devotional import EPISODES, select_episode, slot_episode
from episode_library import RESERVE, grounded, passage
from live_stage import compose
from cloud_animation import encode, inspect


class Library(unittest.TestCase):
    def setUp(self):
        self.history = [{"topic": s[0]} for s in EPISODES]

    def test_library_extends_and_skips_aliases(self):
        self.history[6]["topic"] = "Narasimha Avatar and Prahlada"
        self.assertEqual(select_episode(self.history)["episode_id"], RESERVE[0][0])
        with patch("episode_library.passage", side_effect=lambda x: ("New " + x, "ancient narrative")):
            for i in range(40):
                plan = select_episode(self.history)
                self.assertNotIn(plan["episode_id"], [x.get("episode_id") for x in self.history])
                self.history.append(dict(topic=plan["title"], episode_id=plan["episode_id"]))

    def test_evening_first_and_offline(self):
        with patch("episode_library.passage", side_effect=requests.Timeout):
            am, pm = ["reels-slots/2026-12-21-" + s for s in ("morning", "evening")]
            a, b = [slot_episode(self.history, x) for x in (am, pm)]
            self.assertNotEqual(a["episode_id"], b["episode_id"])
            self.history.append(dict(topic=b["title"], slot_tag=pm, episode_id=b["episode_id"]))
            self.assertEqual(slot_episode(self.history, am)["episode_id"], a["episode_id"])

    def test_source_and_shots(self):
        with patch("episode_library.passage", return_value=("Title", "reference text")):
            self.assertIn("reference text", grounded(dict(episode_id="sb10.3", beats="start"))["beats"])
        self.assertEqual(compose("Hanuman leaps over the waves", "Hanuman").gesture, "leap")
        self.assertEqual(compose("Vishnu gives a conch to boy Dhruva", "Vishnu").cast, ("vishnu", "boy"))
        with tempfile.TemporaryDirectory() as tmp:
            for prompt in (
                "Hanuman leaps over a bridge",
                "Vishnu offers a conch to Dhruva",
                "Sita prays beside the fire",
                "Balarama lifts fruit in a grove",
                "Krishna carries the pot",
                "Rama lifts an arrow",
                "Bhagiratha prays to Shiva",
                "Vishnu throws a discus",
            ):
                movie = Path(tmp) / "shot.mp4"
                frames = encode(compose(prompt, "Vishnu"), 4, 2, 1, movie, width=216)
                inspect(movie, movie.with_suffix(".jpg"), frames)
