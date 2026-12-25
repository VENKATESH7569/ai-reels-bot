import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import skia as sk

import cloud_animation
from studio_finish import finish


class StudioTest(unittest.TestCase):
    def test_stage_is_preserved_and_progress_advances(self):
        source = sk.Surface(720, 1280)
        source.getCanvas().clear(0xFF808080)
        src = source.makeImageSnapshot()
        a, b = [np.asarray(finish(src, t, 30)).copy() for t in (1, 25)]
        np.testing.assert_array_equal(a[200:850, 135:585], np.asarray(src)[200:850, 135:585])
        self.assertGreater(b[1148, 325, :3].mean(), a[1148, 325, :3].mean())
        self.assertLess(a[1240, 310, :3].mean(), 128)

    @patch.dict(os.environ, SHADOW_THEATRE="1")
    def test_motion_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "demo.mp4"
            count = cloud_animation.encode("Hanuman crosses the ocean", 4, 8, 2,
                                           target, width=180, total=30)
            self.assertEqual(count, 48)
            cloud_animation.inspect(target, target.with_suffix(".jpg"), count)
