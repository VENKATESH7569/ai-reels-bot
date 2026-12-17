import tempfile
import unittest
from unittest.mock import patch
import voice


class VoiceTests(unittest.TestCase):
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
