import unittest

import images


class SceneFramingTests(unittest.TestCase):
    def test_walk_keeps_feet_in_frame_for_every_retry(self):
        scene = dict(image_prompt="Close-up of Sudama walking home", characters=["Sudama"])
        script = dict(topic_title="Krishna welcomes Sudama")
        for prompt in [images.full_prompt(script, scene)] + [
            images.short_prompt(script, dict(scene, _variant=i)) for i in range(4)
        ]:
            self.assertIn("both feet", prompt)
            self.assertNotIn("Close", prompt)
            self.assertIn("white topknot", prompt)

    def test_gestures_and_foot_contact(self):
        for shot, detail in [
            ("Krishna embraces Sudama", "wrists"),
            ("Krishna dances on Kaliya", "supporting foot"),
            ("Hanuman leaps across the sea", "gap"),
            ("Vishnu holds the lotus", "fingers"),
        ]:
            self.assertIn(detail, images.framing({"image_prompt": shot}))
        self.assertEqual(images.framing({"image_prompt":"running water in the forest"}), "")

    def test_distinct_ages_and_crowns(self):
        scene = dict(image_prompt="Krishna offers food", characters=["Krishna"])
        adult = images.full_prompt(dict(topic_title="Krishna welcomes Sudama"), scene)
        boy = images.full_prompt(dict(topic_title="Krishna subdues Kaliya"), scene)
        self.assertIn("peacock feather crown", adult)
        self.assertIn("young blue-skinned boy", boy)
        self.assertNotIn("adult,", boy)
