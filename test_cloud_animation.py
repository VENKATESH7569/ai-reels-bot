import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import devotional
import motion_clips
from storyboards import BOARDS, shot_order


class FallbackTests(unittest.TestCase):
    def setUp(self):
        self.story = dict(topic_title="Matsya guides the boat", scenes=[{} for _ in range(10)])

    def test_whole_catalogue(self):
        self.assertEqual(set(BOARDS), {row[0] for row in devotional.EPISODES})
        for title, steps in BOARDS.items():
            self.assertEqual(len(steps.split("|")), 10)
            self.assertIn("10. ", shot_order(title))

    def test_no_second_render_on_success(self):
        with patch.object(motion_clips, "remote_clips", return_value=["ok"] * 10), patch(
            "cloud_animation.render"
        ) as render:
            self.assertEqual(motion_clips.prepare(self.story, [8] * 10, "unused"), ["ok"] * 10)
            render.assert_not_called()

    def test_quota_timeout_and_review_errors(self):
        for error in [
            RuntimeError("GPU quota unavailable"),
            motion_clips.RemoteDeadline(),
            RuntimeError("Clip review unavailable"),
            ValueError("blank"),
        ]:
            with patch.object(motion_clips, "remote_clips", side_effect=error), patch(
                "cloud_animation.render"
            ) as render:
                motion_clips.prepare(self.story, [8] * 10, "unused")
                render.assert_called_once_with(self.story, [8] * 10, "unused")

    def test_unsupported_episode_holds(self):
        self.story["topic_title"] = "unmapped"
        with patch.object(motion_clips, "remote_clips", side_effect=RuntimeError("missing")):
            with self.assertRaisesRegex(RuntimeError, "missing"):
                motion_clips.prepare(self.story, [8] * 10, "unused")

    def test_incomplete_animation_stops(self):
        with patch.object(motion_clips, "remote_clips", side_effect=ValueError()), patch(
            "cloud_animation.encode", side_effect=ValueError("bad frames")
        ):
            with self.assertRaisesRegex(ValueError, "bad frames"):
                motion_clips.prepare(self.story, [8] * 10, "unused")

    def test_every_shot_draws_distinct_frames(self):
        import numpy as np
        from devotional_stage import frame

        for title in BOARDS:
            for i in range(10):
                pictures = [
                    np.asarray(frame(title, i, u, 8 * i + u * 8, 108))[:150, :, :3]
                    for u in (0.13, 0.50, 0.84)
                ]
                self.assertGreater(min(pic.std() for pic in pictures), 10, (title, i))
                self.assertGreater(np.mean(np.abs(pictures[0].astype(float) - pictures[-1])), 1, (title, i))

    def test_encode_ten_seconds_and_reject_truncation(self):
        import cloud_animation as c

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.mp4"
            poster = path.with_suffix(".jpg")
            frames = c.encode("Matsya guides the boat", 7, 0, 10, path, width=216)
            self.assertEqual(frames, 240)
            c.inspect(path, poster, frames)
            self.assertGreater(poster.stat().st_size, 4000)
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                c.inspect(path, poster, frames + 1)
