"""CPU animation smoke tests. Do not call external services."""

import json
from pathlib import Path
import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("skia"), "Optional animation dependency")
class MotionTests(unittest.TestCase):
    def test_every_shot_moves_without_assets(self):
        import sudama_motion as m

        story = json.loads(Path("sudama.json").read_text(encoding="utf8"))
        self.assertTrue(story["benchmark_only"])
        self.assertEqual(len(story["scenes"]), 15)
        surface = m.sk.Surface(135, 240)
        m.C = surface.getCanvas()
        m.C.scale(0.25, 0.25)
        for scene in story["scenes"]:
            with self.subTest(action=scene["action"]):
                frames = []
                for pos in [0, 0.4, 0.85, 1]:
                    m.T = pos * 5
                    m.shot(scene["action"], pos)
                    frames.append(surface.makeImageSnapshot().tobytes())
                self.assertEqual(len(set(frames)), 4)

    def test_unknown_shot_cannot_render(self):
        import sudama_motion as m

        surface = m.sk.Surface(135, 240)
        m.C = surface.getCanvas()
        m.T = 0
        with self.assertRaises(ValueError):
            m.shot("unknown", 0)
