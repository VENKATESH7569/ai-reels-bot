import unittest
from unittest.mock import patch
import dhruva_preview as preview
from test_stage3d import PROMPTS


class PreviewTests(unittest.TestCase):
    def test_each_scene_has_a_line(self):
        self.assertEqual(len(preview.LINES), len(PROMPTS))
        self.assertTrue(all(line.strip() for line in preview.LINES))

    def test_reject_missing_speech(self):
        with self.assertRaisesRegex(ValueError, "Missing Achird"):
            preview.assemble({}, [])
        with patch.object(preview, "wav_length", return_value=8), patch.object(
            preview.audio_mix, "measure", return_value=(-63, -57)
        ), self.assertRaisesRegex(ValueError, "Missing scene speech"):
            preview.assemble({"narrator": "Achird"}, ["voice.wav"] * 10)

    def test_preview_uses_one_take(self):
        script = {"scenes": [dict(narration=s) for s in preview.LINES]}
        with patch.object(
            preview.voice, "gemini_tts", return_value=True
        ) as speak, patch.object(
            preview.voice, "split_by_scenes", return_value=["ok"] * 10
        ):
            self.assertEqual(len(preview.record(script)), 10)
            self.assertEqual(speak.call_args.kwargs["target"], 75)
            self.assertEqual(script["narrator"], "Achird")

    def test_keep_continuous_speech_when_no_clean_cuts(self):
        script = {"scenes": [dict(narration=s) for s in preview.LINES]}
        with patch.object(preview.voice, "gemini_tts", return_value=True), patch.object(
            preview.voice, "split_by_scenes", return_value=None
        ), patch.object(preview, "wav_length", return_value=70), patch.object(
            preview, "run"
        ) as cut:
            self.assertEqual(len(preview.record(script)), 10)
            self.assertEqual(cut.call_count, 10)
            self.assertEqual(script["continuous_take"], "dhruva.wav")
