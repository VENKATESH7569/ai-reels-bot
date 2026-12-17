import math
import unittest
from unittest.mock import patch
import numpy as np
import joints
import story_motion as motion


class Gait(unittest.TestCase):
    def test_support_contact_and_leg_lengths(self):
        for side in (-1, 1):
            prev = None
            for i in range(757):
                travel = i / 2
                target, pitch, phase = joints.stride(travel, side)
                hip = (23 * side, 224 + joints.rise(travel))
                knee, ankle = joints.hinge(hip, target, 90, -1)
                self.assertAlmostEqual(math.dist(hip, knee), 90)
                self.assertAlmostEqual(math.dist(knee, ankle), 90)
                if phase <= 0.56:
                    self.assertAlmostEqual(ankle[1], 396)
                    self.assertAlmostEqual(pitch, 0)
                    world = travel + ankle[0]
                    if prev is not None:
                        self.assertAlmostEqual(world, prev)
                    prev = world
                else:
                    prev = None

    def test_no_arm_extension_beyond_reach(self):
        for hand in [(126, 116), (0, 96), (-52, 96), (-9, 126)]:
            shoulder = (-52, 96)
            elbow, wrist = joints.hinge(shoulder, hand, 78, 1)
            self.assertAlmostEqual(math.dist(shoulder, elbow), 78)
            self.assertAlmostEqual(math.dist(wrist, elbow), 78)

    def test_gesture_and_foot_phases(self):
        angles = motion.joint_angles
        for a in ("gesture", "lift", "jump", "dance", "bow"):
            for t in (0, 1):
                self.assertEqual(angles("arm", a, t, 1, 1, 1), (0, 0))
        self.assertEqual(angles("arm", "bow", 0.5, 3, 1, 1), (0, 0))
        self.assertAlmostEqual(
            angles("leg", "dance", 0.4, 0.2, 1, 1)[0],
            -angles("leg", "dance", 0.4, 0.2, -1, 1)[0],
        )

    def test_attached_hand_and_invisible_finger(self):
        pts = np.zeros((33, 3))
        pts[13], pts[15], pts[19] = (90, 120, 1), (140, 120, 1), (162, 119, 1)
        mask = np.ones((240, 240), np.float32)
        rgb = np.zeros((240, 240, 3), np.uint8)
        rgb[113:127, 90:166] = 255
        scene = {"characters": ["Sudama"], "image_prompt": "reaches"}
        for score in (1, 0):
            pts[19, 2] = score
            with patch.object(motion, "human_pose", return_value=[(pts, mask)]):
                parts = motion.make_rig(rgb, scene)
            self.assertEqual(len(parts), 1)
            bg, layers = motion.prepare(rgb, parts)
            self.assertEqual(layers[0][-1] is not None, bool(score))
            for t in np.linspace(0, 1, 30):
                image = motion.pose(bg, layers, "lift", t, t * 4)
                _, _, stats, _ = motion.cv.connectedComponentsWithStats(
                    (image[:, :, 0] > 128).astype("uint8")
                )
                self.assertEqual(len([x for x in stats[1:] if x[-1] > 15]), 1)
