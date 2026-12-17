import tempfile
import unittest
from unittest.mock import patch

from PIL import ImageFont

import reel_cover
import scriptgen
import video


class OpeningTests(unittest.TestCase):
    def test_caption_starts_with_speech(self):
        timing = []
        with tempfile.TemporaryDirectory() as work, patch.object(video, "WORK", work), \
                patch.object(video, "_get_font", return_value=ImageFont.load_default()):
            plan = video.caption_plan(0, "The ocean turns black! The waves rise.", 3.25,
                                      "devotional", timing, bottom=1170)
        self.assertEqual(timing[0]["startMs"], 0)
        self.assertEqual(timing[-1]["endMs"], 3250)
        self.assertEqual(timing[0]["endMs"], timing[1]["startMs"])
        self.assertTrue(all(row[-1] == "1170-h" for row in plan))

    def test_child_below_adult(self):
        adult = (430, 430, 140, 140)
        self.assertEqual(video.caption_bottom([adult]), 1470)
        self.assertEqual(video.caption_bottom([adult, (450, 1330, 120, 120)]), 1170)

    def test_thumbnail_inside_short_deity_shot(self):
        script = dict(topic_title="Krishna lifts Govardhana", scenes=[
            dict(characters=[]),
            dict(characters=["Krishna"], captions=[dict(startMs=3100, endMs=3500)])])
        self.assertEqual(reel_cover.thumbnail_ms(script), 3300)
        self.assertEqual(reel_cover.thumbnail_ms({}), 600)

    def test_opening_requires_progress(self):
        first = dict(narration="The ocean turns black!")
        self.assertFalse(scriptgen.concise_opening([first, first]))
        self.assertFalse(scriptgen.concise_opening([first, dict(narration="one two three four five six seven")]))
        self.assertTrue(scriptgen.concise_opening([first, dict(narration="The gods step back.")]))
