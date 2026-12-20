import unittest
from unittest.mock import patch
from devotional import EPISODES
import scriptgen
import backup_ai
import ganga_story
import ring_story


class GenerationTests(unittest.TestCase):
    @patch.object(scriptgen, "LANGUAGE", "te")
    @patch.object(scriptgen, "gemini_json")
    def test_generated_versions_use_gemini_and_new_images(self, api):
        for title, deity, source, beats in EPISODES:
            episode = dict(title=title, deity=deity, source=source, beats=beats)
            with self.subTest(title=title):
                def generate(prompt, validate, **kwargs):
                    self.assertIn(title, prompt)
                    result = dict(title="New title", characters={deity:"description"},
                                  scenes=[dict(narration="Opening supplied by the model here",
                                               characters=[deity], image_prompt="action", art_id=1)
                                          for _ in range(10)])
                    self.assertIn(scriptgen.OPENING, prompt)
                    self.assertFalse(validate(result))
                    result["scenes"][0]["narration"] = "The ocean turns black!"
                    self.assertFalse(validate(result))  # old 58-word version is too short
                    for scene in result["scenes"][2:]:
                        scene["narration"] = " ".join(["word"] * 15)
                    self.assertTrue(validate(result))
                    return result
                api.reset_mock()
                api.side_effect = generate
                # These two first editions have reviewed Telugu scripts. Verify
                # those paths as well as a fresh generation for a later edition.
                if title in (ganga_story.TITLE, ring_story.TITLE):
                    prepared = scriptgen.write_standalone("mythology", episode, [])
                    api.assert_not_called()
                    self.assertEqual(prepared["topic_title"], title)
                    self.assertEqual(len(prepared["scenes"]), 10)
                    episode["appearances"] = 1
                result = scriptgen.write_standalone("mythology", episode, [])
                api.assert_called_once()
                self.assertEqual(result["scenes"][0]["narration"],"The ocean turns black!")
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

    def test_rotation_and_reveals(self):
        from devotional import select_episode, REVEALS
        rows=[]
        for _ in EPISODES:
            episode=select_episode(rows)
            self.assertNotIn(episode["title"],[r["topic"] for r in rows])
            rows.append(dict(topic=episode["title"]))
        fraction=sum(r["topic"] in REVEALS for r in rows)/len(rows)
        self.assertTrue(.6 <= fraction <= .7)
        self.assertTrue(all(1 < scene < 10 for scene,_ in REVEALS.values()))

    def test_checkpoint_isolation(self):
        import checkpoint, tempfile, os
        from pathlib import Path
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as path, patch.object(checkpoint,"folder",return_value=Path(path)), patch.dict(os.environ,PUBLISH_TAG="morning"):
            episode={"title":"A"}
            make=Mock(return_value={"topic_title":"A"})
            a=checkpoint.story(episode,"te",make)
            b=checkpoint.story(episode,"te",make)
            make.assert_called_once()
            self.assertEqual(checkpoint.art(a),checkpoint.art(b))
            self.assertNotEqual(checkpoint.art(a),checkpoint.art(dict(b,title="New")))
            os.environ["PUBLISH_TAG"]="evening"
            checkpoint.story(episode,"te",make)
            self.assertEqual(make.call_count,2)

    @patch("scriptgen.time.sleep")
    @patch("scriptgen.requests.post")
    def test_backoff(self,post,sleep):
        from unittest.mock import Mock
        busy=Mock(status_code=503,headers={})
        post.side_effect=[busy,busy,Mock(status_code=200)]
        self.assertEqual(scriptgen._call("example",{}).status_code,200)
        self.assertEqual(sleep.call_count,2)
        self.assertLess(sleep.call_args_list[0].args[0],sleep.call_args_list[1].args[0])
        limited=Mock(status_code=429,headers={"Retry-After":"20"})
        limited.json.return_value={"error":{"details":[{"violations":[{"quotaId":"RequestsPerDay"}]}]}}
        post.side_effect=[limited]
        self.assertIs(scriptgen._call("example",{}),limited)

    def test_backup_json(self):
        self.assertEqual(backup_ai.decode('Here is the answer: {"approved":[1]}'),{"approved":[1]})
        with self.assertRaises(ValueError):
            backup_ai.decode('{"approved":[]} {"approved":[2]}')

    @patch("runner_ai.start")
    @patch("runner_ai.ask")
    def test_runner_does_not_approve_rejected_frames(self,ask,start):
        import runner_ai
        parts=[]
        for i in (3,8):
            parts.extend([{"text":f"Scene {i}: narrated action"},{"inlineData":{"data":"test"}}])
        ok=dict(visible="boy leaps into river",cast=True,composition=True,action=True)
        ask.side_effect=[dict(ok,action=False),ok]
        self.assertEqual(runner_ai.generate("review",lambda r: True,0,parts),{"approved":[8]})
        ask.side_effect=[dict(ok,cast=False),dict(ok,composition=False)]
        self.assertEqual(runner_ai.generate("review",lambda r: True,0,parts),{"approved":[]})

    def test_portrait_dimensions(self):
        from PIL import Image
        import images, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"art.jpg"
            for size in [(512,896),(1024,1024),(512,640)]:
                Image.linear_gradient("L").resize(size).save(path)
                self.assertEqual(images.portrait_candidate(path),size[1]>=700)
                with Image.open(path) as art:
                    if size[1]>=700:
                        self.assertAlmostEqual(art.width/art.height,9/16,places=3)

    def test_child_krishna_only_in_childhood_episode(self):
        import images
        scene=dict(characters=["Krishna","Kaliya"],image_prompt="Krishna dances on Kaliya")
        prompt=images.short_prompt(dict(topic_title="Krishna subdues Kaliya"),scene)
        self.assertIn("peacock feather",prompt)
        self.assertIn("cobra",prompt)
        self.assertNotIn("young blue-skinned boy",images.short_prompt(dict(topic_title="Krishna welcomes Sudama"),scene))

    @patch.object(backup_ai,"exhausted",False)
    @patch.object(backup_ai,"CF_ACCOUNT_ID","test")
    @patch.object(backup_ai,"CF_API_TOKEN","test")
    @patch("backup_ai.requests.post")
    def test_daily_limit_stops_further_requests(self,post):
        post.return_value.ok=False
        post.return_value.status_code=429
        post.return_value.json.return_value={"errors":[{"code":4006,"message":"daily limit reached"}]}
        for _ in range(2):
            with self.assertRaises(RuntimeError):
                backup_ai.generate("test",lambda obj:True)
        post.assert_called_once()

    def test_slot_selection_survives_partial_success(self):
        from devotional import slot_episode
        prefix="reels-slots/2026-12-16-"
        am,pm=prefix+"morning",prefix+"evening"
        morning=slot_episode([],am)["title"]
        evening=slot_episode([],pm)["title"]
        self.assertNotEqual(morning,evening)
        self.assertEqual(slot_episode([dict(topic=morning,slot_tag=am)],pm)["title"],evening)
        self.assertEqual(slot_episode([dict(topic=evening,slot_tag=pm)],am)["title"],morning)
