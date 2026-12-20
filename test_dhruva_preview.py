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
            preview.assemble({"narrator":"Achird"}, ["voice.wav"] * 10)
