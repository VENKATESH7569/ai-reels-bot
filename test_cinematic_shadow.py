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

    def test_new_scripts_get_distinct_reproducible_sets(self):
        from live_stage import compose

        shot = compose("Krishna walks near the river", "Krishna")

        def sample(i):
            surface = skia.Surface(90, 160)
            with patch.object(g, "C", surface.getCanvas(), create=True):
                g.C.scale(1 / 6, 1 / 6)
                shadow_stage.scenery(shot, i, 90, 0)()
            return surface.makeImageSnapshot().tobytes()

        backgrounds = [sample(i) for i in range(12)]
        self.assertEqual(12, len(set(backgrounds)))
        self.assertEqual(backgrounds[0], sample(0))

    def test_walk_travel_matches_stage_for_adult_and_child(self):
        import live_stage

        for name in ("boy", "Krishna"):
            points = []

            def record(*args, **kw):
                matrix = g.C.getTotalMatrix()
                zoom = matrix.getScaleX() / (0.55 if name == "boy" else 1.03)
                points.append(((matrix.mapXY(0, 0).x()-270)/zoom, kw["walk"]))

            with patch.object(live_stage, "actor", record):
                for u in (0.0, 1.0):
                    shadow_stage.frame(
                        live_stage.compose(name + " walks", "Krishna"), 0, u, 0, 540
                    )
            scale = 0.55 if name == "boy" else 1.03
            self.assertAlmostEqual(
                points[1][0] - points[0][0], points[1][1] * scale, places=3
            )

    def test_safe_frame_under_mirroring_and_zoom(self):
        surface = skia.Surface(540,960)
        with patch.object(g,"C",surface.getCanvas(),create=True), patch.object(g,"set_scene",True):
            for direction in (-1,1):
                with g.at(35,95,1.75,18,direction):
                    g.fit_cast(-140,-150,160,425)
                    box=g.C.getTotalMatrix().mapRect(skia.Rect.MakeLTRB(-140,-150,160,425))
                    self.assertGreaterEqual(box.left(),17.99)
                    self.assertGreaterEqual(box.top(),31.99)
                    self.assertLessEqual(box.right(),522.01)
                    self.assertLessEqual(box.bottom(),668.01)

    def test_kurma_cuts_change_subject(self):
        from unittest.mock import patch
        import devotional_stage
        with patch.object(devotional_stage,"actor") as actor, patch.object(devotional_stage,"hill") as hill:
            for i in range(10):
                shadow_stage.frame("Kurma supports Mount Mandara",i,.5,i*7,90)
                self.assertEqual(actor.called,i in (2,4,8))
                self.assertEqual(hill.called,i not in (0,5))
                actor.reset_mock()
                hill.reset_mock()
