"""Regression tests for publishing checks, with no external services."""
import unittest
import devotional
import publication
import soundtrack


class PublicationChecks(unittest.TestCase):
    def setUp(self):
        self.script = dict(display_title="Hanuman crosses the ocean", source="Sundara Kanda",
                           topic_title="Hanuman crosses the ocean", audio_mix={"gap_lu":22},
                           music_selection={"track":"original"},frame_hashes=list(range(12)),
                           scenes=[{"narration":" ".join(f"word{i*5+j}" for j in range(5))} for i in range(12)])

    def test_catalog(self):
        history=[]
        for _ in range(16):
            topic=devotional.select_episode(history)["title"]
            self.assertIn(topic, soundtrack.THEMES)
            history.append({"topic":topic})
        self.assertEqual(len({r["topic"] for r in history}),16)
        fraction = sum(r["topic"] in devotional.REVEALS for r in history) / len(history)
        self.assertTrue(.60 <= fraction <= .70)

    def test_reworded_title_and_reused_script(self):
        sig = publication.check(self.script, [], True)
        with self.assertRaisesRegex(ValueError,"narration|Narration"):
            publication.check(self.script,[{"title":"Completely different", "narration_hashes":sig}],True)
        with self.assertRaisesRegex(ValueError,"title"):
            publication.check(self.script,[{"title":"HANUMAN crosses the ocean!"}],True)

    def test_reused_images(self):
        with self.assertRaisesRegex(ValueError,"illustrations"):
            publication.check(self.script,[{"frame_hashes":list(range(6))}],True)

    def test_loud_or_uncredited_music(self):
        with self.assertRaisesRegex(ValueError,"speech mix"):
            publication.check(dict(self.script,audio_mix={"gap_lu":10}), [], True)
        with self.assertRaisesRegex(ValueError,"Music"):
            publication.check(dict(self.script,music_selection={"track":"wilds"}), [], True)
