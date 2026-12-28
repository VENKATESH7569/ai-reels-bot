import unittest
from devotional import EPISODES, slot_episode
from epic_rotation import INDEX, STORIES, pick
from episode_library import grounded
from discovery import keywords
from live_stage import compose


class Rotation(unittest.TestCase):
    def setUp(self):
        self.h = [dict(topic=x[0]) for x in EPISODES] + [
            dict(slot_tag="reels-slots/2026-12-28-" + s, episode_id=e)
            for s, e in (("evening", "v5.7"), ("morning", "sb10.45"))
        ]

    def test_retry(self):
        am, pm = ["reels-slots/2026-12-29-" + s for s in ("morning", "evening")]
        evening = slot_episode(self.h, pm)
        self.assertEqual(evening["deity"], "Indra")
        self.h.append(
            dict(slot_tag=pm, episode_id=evening["episode_id"], topic=evening["title"])
        )
        morning = slot_episode(self.h, am)
        self.assertEqual(morning["deity"], "Karna")
        self.assertEqual(grounded(morning), morning)
        self.assertEqual(
            keywords(morning, "te", "instagram")[:2], ["Karna", "Mahabharata"]
        )

    def test_cycle(self):
        eras = []
        leads = []
        for i in range(len(STORIES)):
            e = pick(self.h)
            ref = e["episode_id"]
            self.assertNotIn(ref, [r.get("episode_id") for r in self.h])
            self.assertNotIn(INDEX[ref][1], eras[-1:])
            self.assertNotIn(e["deity"], leads[-4:])
            leads.append(e["deity"])
            eras.append(INDEX[ref][1])
            self.h.append(
                dict(
                    slot_tag=f"reels-slots/2027-01-{i + 1:02}-morning",
                    episode_id=ref,
                    topic=e["title"],
                )
            )
        self.assertIsNone(pick(self.h))

    def test_motion(self):
        for _, _, lead, *_ in STORIES:
            self.assertIn(lead.lower(), compose(lead + " raises a bow", lead).cast)
        self.assertEqual(
            compose("Abhimanyu lifts a chariot wheel", "Abhimanyu").prop, "wheel"
        )
        self.assertEqual(compose("Indra strikes Vritra", "Indra").gesture, "duel")
        self.assertEqual(compose("Angada stands", "Angada").prop, "")
