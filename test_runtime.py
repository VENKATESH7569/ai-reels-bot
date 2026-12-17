import unittest
from unittest.mock import patch

import video


class RuntimeTests(unittest.TestCase):
    def test_fit_without_clipping(self):
        for length in (69, 75, 77, 80, 83, 86, 92):
            tempo = video.narration_tempo(length, 10)
            self.assertLessEqual(tempo, 1.12)
            self.assertGreaterEqual(tempo, .89)
            video.check_runtime(length / tempo + .5)
        self.assertEqual(video.narration_tempo(80, 10), 1)

    def test_bounds(self):
        for seconds in (75, 85):
            self.assertEqual(video.check_runtime(seconds), seconds)
        for seconds in (74.99, 85.01, float("nan")):
            with self.assertRaises(RuntimeError):
                video.check_runtime(seconds)

    @patch.object(video.voice, "make_voice", return_value=["voice.wav"])
    def test_new_take_instead_of_extreme_speed(self, make):
        with patch.object(video, "duration", side_effect=[45, 80]):
            self.assertEqual(video.paced_voice({}), ["voice.wav"])
            self.assertEqual(make.call_count, 2)
        with patch.object(video, "duration", return_value=115):
            with self.assertRaises(ValueError):
                video.paced_voice({})
