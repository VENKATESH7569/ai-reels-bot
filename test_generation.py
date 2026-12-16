import unittest
from unittest.mock import patch
from devotional import EPISODES
import scriptgen
import backup_ai


class GenerationTests(unittest.TestCase):
    @patch.object(scriptgen, "LANGUAGE", "te")
    @patch.object(scriptgen, "gemini_json")
    def test_every_episode_uses_gemini_and_new_images(self, api):
        for title, deity, source, beats in EPISODES:
            episode = dict(title=title, deity=deity, source=source, beats=beats)
            with self.subTest(title=title):
                def generate(prompt, validate, **kwargs):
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

    @patch.object(scriptgen, "_cooldown", 0)
    @patch.object(scriptgen, "GEMINI_API_KEY", "test")
    @patch.object(scriptgen, "MODEL_OVERRIDE", "gemini-test")
    @patch.object(scriptgen, "_call", return_value=None)
    @patch.object(backup_ai, "CF_ACCOUNT_ID", "account")
    @patch.object(backup_ai, "CF_API_TOKEN", "token")
    @patch("backup_ai.requests.post")
    def test_outage_and_visual_review(self, post, primary):
        response = post.return_value
        response.ok = True
        response.json.return_value={"result":{"choices":[{"message":{"content":'{"approved":[1]}'}}]}}
        parts=[{"inlineData":{"mimeType":"image/jpeg","data":"test"}}]
        result=scriptgen.gemini_json("review",lambda obj: obj["approved"]==[1],0,parts)
        self.assertEqual(result,{"approved":[1]})
        content=post.call_args.kwargs["json"]["messages"][0]["content"]
        self.assertEqual(content[1]["image_url"]["url"],"data:image/jpeg;base64,test")
        with self.assertRaises(RuntimeError):
            scriptgen.gemini_json("review",lambda obj:False)
        primary.assert_called_once()
