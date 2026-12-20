"""Offline verification for the experimental Shiva–Ganga stage."""

import unittest
from unittest.mock import patch

import numpy as np
import skia

import cinematic_shadow as stage
import shadow_stage
import sudama_motion as g

TITLE = "Shiva receives the Ganga"


class ShadowPreviewTest(unittest.TestCase):
    def test_each_beat_has_a_distinct_set(self):
        images = [stage.backdrop(i, 90).tobytes() for i in range(10)]
        self.assertEqual(len(set(images)), 10)

    def test_split_beats_match_original_motion(self):
        p = shadow_stage.Portion(TITLE, 0.5, 0.5)
        expected = shadow_stage.frame(TITLE, 3, 0.75, 21, 90)
        actual = shadow_stage.frame(p, 3, 0.5, 21, 90)
        self.assertEqual(expected.tobytes(), actual.tobytes())

    def test_walk_support_foot_stays_planted_and_other_foot_lifts(self):
        surf = skia.Surface(32, 32)
        feet = []
        with patch.object(g, "C", surf.getCanvas(), create=True):

            def record(start, knee, end, size):
                if size == 33:
                    feet.append(tuple(g.C.getTotalMatrix().mapXY(*end)))

            with patch.object(stage, "limb", record):
                for d in (0, 17, 34, 51, 67):
                    stage.puppet(0.71 * d, 510, 0.71, 0, "walk", distance=d)
        np.testing.assert_allclose(feet[::2], [feet[0]] * 5, atol=0.01)
        self.assertLess(feet[5][1], feet[1][1] - 18)

    def test_pose_changes_without_camera(self):
        def capture(progress):
            surf = skia.Surface(270, 480)
            with patch.object(g, "C", surf.getCanvas(), create=True):
                stage.puppet(130, 300, 0.7, 1, "tree", progress, progress)
            return np.asarray(surf.makeImageSnapshot())

        start, end = capture(0), capture(1)
        for top, bottom in [(190, 280), (320, 430)]:
            self.assertGreater(
                np.count_nonzero(start[top:bottom] != end[top:bottom]), 500
            )
