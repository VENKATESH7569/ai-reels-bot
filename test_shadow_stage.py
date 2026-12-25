import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

import cloud_animation
import motion_clips
import shadow_stage
import sudama_motion
from live_stage import compose
from storyboards import BOARDS


@patch.dict(os.environ, SHADOW_THEATRE="1", REQUIRE_MOTION_CLIPS="1")
class TheatreTest(unittest.TestCase):
    def test_catalogue(self):
        for title in BOARDS:
            for i in range(10):
                with self.subTest(title=title, beat=i):
                    frames = [
                        np.asarray(shadow_stage.frame(title, i, u, i * 6 + u * 6, 90))[
                            :120, :, :3
                        ].astype(float)
                        for u in (0.14, 0.81)
                    ]
                    self.assertGreater(min(f.std() for f in frames), 9)
                    self.assertGreater(np.abs(frames[0] - frames[1]).mean(), 0.2)
                    self.assertFalse(sudama_motion.SHADOW_MODE)

    def test_no_restart(self):
        for n in [10, 11, 12]:
            timings = list(range(2, n + 2))
            ends = [0] * 10
            for i in range(n):
                beat = round(i * 9 / (n - 1))
                part = shadow_stage.portion("story", i, timings, beat)
                self.assertAlmostEqual(part.offset, ends[beat])
                ends[beat] += part.span
            for end in ends:
                self.assertAlmostEqual(end, 1)

    @patch(
        "motion_clips.remote_clips",
        side_effect=AssertionError("unwanted remote generation"),
    )
    def test_fresh_episode_without_gpu(self, remote):
        prompts = [
            "Krishna walks into the grove",
            "boy prays at the river",
            "mother offers fruit to Krishna",
            "Krishna leaps over fire",
            "Krishna raises a pot",
        ] * 2
        story = dict(
            topic_title="A new devotional episode",
            episode_id="example",
            central_deity="Krishna",
            scenes=[dict(image_prompt=p) for p in prompts],
        )
        real = cloud_animation.encode
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(
                cloud_animation,
                "encode",
                side_effect=lambda *args, **kwargs: real(*args, width=144, **kwargs),
            ),
        ):
            posters = motion_clips.prepare(story, [1.2] * 10, folder)
            self.assertEqual(len(posters), 10)
            self.assertTrue(all(Path(p).exists() for p in posters))
            self.assertEqual(story["animation_style"], "shadow-theatre")
            self.assertTrue(
                all(s["clip_source"]["frames"] == 29 for s in story["scenes"])
            )
        remote.assert_not_called()

    def test_cloud_lion_without_private_assets(self):
        with tempfile.TemporaryDirectory() as folder:
            for beat in [3, 5, 6, 7, 9]:
                dest = Path(folder) / "test.mp4"
                n = cloud_animation.encode(
                    "Narasimha appears from the pillar", beat, 0, 2, dest, width=144
                )
                cloud_animation.inspect(dest, dest.with_suffix(".jpg"), n)

    def test_new_story_character_poses(self):
        for prompt in (
            "Shiva receives a gift",
            "Rama lifts a bow",
            "Hanuman leaps through the sky",
            "Sita walks in the grove",
            "Vishnu holds a conch",
            "Balarama lifts the fruit",
        ):
            shot = compose(prompt, prompt.split()[0])
            self.assertEqual(shot.cast[0], prompt.split()[0].lower())
            a, b = [
                np.asarray(shadow_stage.frame(shot, 0, u, 6 * u, 144))
                for u in [0.2, 0.7]
            ]
            self.assertFalse(np.array_equal(a, b))

class PreparedStoryTest(unittest.TestCase):
    def test_upcoming_scripts(self):
        import devotional
        import scriptgen
        import ganga_story
        import ring_story

        with patch.object(scriptgen, "LANGUAGE", "te"), patch.object(
            scriptgen, "gemini_json", side_effect=AssertionError("unexpected writer")
        ):
            for title in (ganga_story.TITLE, ring_story.TITLE):
                _, deity, source, beats = next(e for e in devotional.EPISODES if e[0] == title)
                episode = dict(title=title, deity=deity, source=source, beats=beats)
                story = scriptgen.write_standalone("mythology", episode, [])
                self.assertEqual(story["mood"], "devotional")
                self.assertEqual([sc["image_prompt"] for sc in story["scenes"]], BOARDS[title].split("|"))
                with self.assertRaises(ValueError):
                    scriptgen.write_standalone("mythology", episode, [story["title"]])
