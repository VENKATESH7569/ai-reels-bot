import base64
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock,patch
from PIL import Image
import images
import portrait_model
import voice


class MediaTests(unittest.TestCase):
    @patch("portrait_model.requests.post")
    def test_match_references_to_cast(self,post):
        model=portrait_model.PortraitModel("account","key")
        cast={"characters":["Krishna"]}
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"a.jpg"
            Image.linear_gradient("L").resize((720,1280)).save(path)
            model.remember(cast,path)
            post.return_value=Mock(status_code=200,headers={},json=lambda:{"result":{
                "image":base64.b64encode(path.read_bytes()).decode()}})
            self.assertTrue(model.draw({"characters":["Krishna","Kaliya"]},"dance",path,42))
            ref=post.call_args.kwargs["files"]["input_image_0"]
            with Image.open(io.BytesIO(ref[1])) as im:
                self.assertLess(max(im.size),512)
            self.assertTrue(model.draw({},"river",path,43))
            self.assertNotIn("input_image_0",post.call_args.kwargs["files"])

    @patch("portrait_model.requests.post",return_value=Mock(status_code=429))
    def test_one_call_when_exhausted(self,post):
        model=portrait_model.PortraitModel("account","key")
        for _ in range(5):
            self.assertFalse(model.draw({},"pose","unused",0))
        post.assert_called_once()

    @patch("images.CF_ACCOUNT_ID","account")
    @patch("images.CF_API_TOKEN","key")
    @patch("images.reviewed",return_value={0})
    @patch("images.cloudflare")
    @patch("portrait_model.requests.post",return_value=Mock(status_code=429))
    def test_cloudflare_fallback(self,post,provider,review):
        def draw(script,paths,seed):
            Image.linear_gradient("L").resize((720,1280)).save(paths[0])
        provider.side_effect=draw
        with tempfile.TemporaryDirectory() as root:
            paths=images.generate_all({"scenes":[{"image_prompt":"river"}]},10,root)
            self.assertTrue(paths[0].endswith("cloudflare_0.jpg"))
            review.assert_called_once()

    @patch("voice.GEMINI_API_KEY","key")
    @patch("voice.TTS_MODELS",["flash","lite","third"])
    @patch("voice.requests.post",return_value=Mock(status_code=429))
    def test_voice_limit(self,post):
        self.assertFalse(voice.gemini_tts("test","warm","male","unused"))
        self.assertEqual(post.call_count,2)
        self.assertIn("lite",post.call_args.args[0])

    @patch("images.requests.get",return_value=Mock(status_code=402,ok=False))
    @patch("images.time.sleep")
    def test_payment_required_immediately_falls_back(self,sleep,get):
        images.pollinations({"scenes":[{"image_prompt":"temple"}]*3},["unused"]*3,99)
        get.assert_called_once()
        sleep.assert_not_called()

    @patch("images.gemini_json")
    def test_repair_only_rewrites_missing_shots(self,generate):
        story={"scenes":[{"image_prompt":"palace"},{"image_prompt":"child praying at temple"}]}
        def plan(prompt,validate,temp):
            result={"1":"A child folds both hands before a temple."}
            self.assertTrue(validate(result))
            self.assertFalse(validate({"0":result["1"]}))
            self.assertFalse(validate({"1":"wrong"}))
            return result
        generate.side_effect=plan
        shots=images.repair_shots(story,[1])
        self.assertEqual(set(shots),{"1"})
        self.assertEqual(story["scenes"][1],{"image_prompt":"child praying at temple"})
        self.assertIn("folds both hands",images.short_prompt(story,dict(story["scenes"][1],_shot=shots["1"])))

    def test_sudama_retries_change_composition(self):
        story={"topic_title":"Krishna welcomes Sudama"}
        for action in ("gates","washing","taking","eating","mansion"):
            scene={"image_prompt":action}
            self.assertNotEqual(images.short_prompt(story,scene),images.short_prompt(story,dict(scene,_variant=1)))
            self.assertIsNone(images.action_prompt({},scene))

    @patch("portrait_model.requests.post")
    def test_invalid_reference_does_not_disable_next_shot(self,post):
        post.return_value=Mock(status_code=400,json=lambda:{"errors":[{"code":1001}]})
        model=portrait_model.PortraitModel("account","key")
        model.draw({},"pose","unused",0)
        model.draw({},"palace","unused",1)
        self.assertEqual(post.call_count,2)

    @patch("images.reviewed",side_effect=[set(),{0}])
    @patch("portrait_model.PortraitModel")
    def test_second_portrait_uses_text_without_locking_pose(self,model,review):
        def draw(cast,prompt,path,seed,**kwargs):
            Image.linear_gradient("L").resize((720,1280)).save(path)
            return True
        m=model.return_value
        m.left=2
        m.failures=0
        m.draw.side_effect=draw
        scene={"image_prompt":"Krishna eating rice","characters":["Krishna"]}
        story={"topic_title":"Krishna welcomes Sudama","scenes":[scene]}
        with tempfile.TemporaryDirectory() as root:
            images.generate_all(story,42,root)
        self.assertEqual(m.draw.call_args_list[0].args[0],scene)
        self.assertEqual(m.draw.call_args_list[1].args[0],{})
        self.assertIn("Krishna",m.draw.call_args_list[1].args[1])
        self.assertIs(review.call_args.args[0],story)
