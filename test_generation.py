import unittest
from unittest.mock import patch
from devotional import EPISODES
import scriptgen


class GenerationTests(unittest.TestCase):
    @patch.object(scriptgen, "LANGUAGE", "te")
    @patch.object(scriptgen, "gemini_json")
    def test_every_episode_uses_gemini_and_new_images(self, api):
        for title, deity, source, beats in EPISODES:
            episode = dict(title=title, deity=deity, source=source, beats=beats)
            with self.subTest(title=title):
                def generate(prompt, validate):
                    self.assertIn(title, prompt)
                    result = dict(title="New title", characters={deity:"description"},
                                  scenes=[dict(narration="Opening supplied by the model here",
                                               characters=[deity], image_prompt="action", art_id=1)
                                          for _ in range(10)])
                    self.assertTrue(validate(result))
                    return result
                api.reset_mock()
                api.side_effect = generate
                result = scriptgen.write_standalone("mythology", episode, [])
                api.assert_called_once()
                self.assertEqual(result["scenes"][0]["narration"],"Opening supplied by the model here")
                self.assertTrue(all("art_id" not in scene for scene in result["scenes"]))
                api.side_effect = RuntimeError("Gemini unavailable")
                with self.assertRaises(RuntimeError):
                    scriptgen.write_standalone("mythology", episode, [])
