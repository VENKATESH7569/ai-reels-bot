import tempfile
import unittest
from unittest.mock import patch
import voice


class VoiceTests(unittest.TestCase):
    @patch("voice.LANGUAGE", "te")
    @patch.dict("os.environ", GEMINI_NARRATOR="Aoede")
    def test_achird_for_telugu_devotion(self):
        for gender in ("male", "female"):
            self.assertEqual(voice.narrator("devotional", gender), "Achird")
        self.assertEqual(voice.narrator("warm", "female"), "Aoede")

    @patch("voice.LANGUAGE", "te")
    @patch("voice.VOICE_OVERRIDE", "te-IN-MohanNeural")
    @patch("voice.edge_tts_scene")
    @patch("voice.gemini_tts",return_value=False)
    def test_do_not_switch_voice_when_gemini_is_down(self,tts,edge):
        with self.assertRaisesRegex(RuntimeError, "Natural Telugu"):
            voice.make_voice(self.story(), "unused")
        edge.assert_not_called()

    def story(self):
        return dict(mood="devotional",voice_gender="male",
                    scenes=[{"narration":f"Line {i}."} for i in range(4)])

    @patch("voice.voice_fx")
    @patch("voice.split_by_scenes",side_effect=[None,["a","b","c"],["d"]])
    @patch("voice.gemini_tts",return_value=True)
    def test_retry_passages(self,tts,split,fx):
        with tempfile.TemporaryDirectory() as tmp:
            result=voice.make_voice(self.story(),tmp)
        self.assertEqual(len(result),4)
        self.assertEqual([c.args[0] for c in fx.call_args_list],list("abcd"))
        self.assertEqual([len(c.args[0].splitlines()) for c in tts.call_args_list],[4,3,1])

    @patch("voice.LANGUAGE","te")
    @patch("voice.VOICE_OVERRIDE","")
    @patch("voice.edge_tts_scene")
    @patch("voice.gemini_tts",return_value=False)
    def test_dont_publish_unrequested_fallback(self,tts,edge):
        with self.assertRaisesRegex(RuntimeError,"Natural Telugu"):
            voice.make_voice(self.story(),"unused")
        edge.assert_not_called()

    @patch("voice.run")
    def test_dry_voice(self,run):
        voice.voice_fx("in","out","devotional")
        self.assertNotIn("aecho"," ".join(run.call_args.args[0]))

    @patch("voice.duration",return_value=6)
    @patch("voice.run")
    @patch("voice.subprocess.run")
    def test_use_consistent_pause_path(self,detect,run,duration):
        detect.return_value.stderr="silence_start: 1.1 silence_end: 1.3 silence_start: 2.6 silence_end: 2.8"
        clips=voice.split_by_scenes("take",[dict(narration="a")]*3,"tmp")
        self.assertEqual(len(clips),3)
        self.assertEqual(run.call_count,3)

    @patch("voice.LANGUAGE","te")
    @patch("voice.voice_fx")
    @patch("voice.split_by_scenes")
    @patch("voice.gemini_tts")
    def test_timed_passage_fallback(self,tts,split,fx):
        tts.side_effect=[False,True,True,True,True]
        split.side_effect=lambda path,scenes,out:["line"]*len(scenes)
        story=self.story()
        story["scenes"]=[{"narration":"words "*(i+1)} for i in range(10)]
        with tempfile.TemporaryDirectory() as tmp:
            clips=voice.make_voice(story,tmp)
        self.assertEqual(len(clips),10)
        targets=[call.kwargs["target"] for call in tts.call_args_list]
        self.assertEqual(targets[0],79)
        self.assertAlmostEqual(sum(targets[1:]),79)
        self.assertLess(targets[1],targets[2])

    @patch("voice.GEMINI_API_KEY","stub")
    @patch("voice.TTS_MODELS",["first","second"])
    @patch("voice.duration",side_effect=[153,81])
    @patch("voice.requests.post")
    def test_reject_slow_take(self,post,duration):
        post.return_value.status_code=200
        post.return_value.json.return_value={"candidates":[{"content":{"parts":[{"inlineData":{"data":"AAAA"}}]}}]}
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(voice.gemini_tts("word "*130,"devotional","male",tmp+"/take.wav",target=79))
        self.assertEqual(post.call_count,2)
