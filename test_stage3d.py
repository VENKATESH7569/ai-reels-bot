import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cloud_animation
import stage3d
from storyboards import BOARDS

PROMPTS = [
    "Dhruva walks through a grove",
    "Dhruva kneels to pray under trees",
    "Dhruva looks up at the sky",
    "Vishnu appears in the sky",
    "Vishnu carries a conch in the grove",
    "Dhruva bows in prayer before Vishnu",
    "Vishnu lifts a conch before Dhruva",
    "Vishnu offers a lotus to Dhruva",
    "Dhruva prays before Vishnu",
    "Dhruva walks home to his mother",
]


def story():
    return dict(
        topic_title="Dhruva's forest prayer",
        central_deity="Vishnu",
        scenes=[dict(image_prompt=p) for p in PROMPTS],
    )


@patch.dict(os.environ, STAGE_3D="1", SHADOW_THEATRE="1")
class TestCloudStage(unittest.TestCase):
    def test_cast(self):
        for title, beats in BOARDS.items():
            for i, text in enumerate(beats.split("|")):
                plan = stage3d.plan(title, i, text, "")
                self.assertTrue(plan["cast"])
        self.assertEqual(
            stage3d.plan("new", 0, PROMPTS[6], "Vishnu")["cast"], ["vishnu", "boy"]
        )
        with self.assertRaises(ValueError):
            stage3d.plan("new", 0, "Unknown person", "unknown")

    def test_catalogue_props(self):
        for title, beat, prop in [
            ("Matsya guides the boat", 8, "boat"),
            ("Rama lifts the bow at Mithila", 5, "bow"),
            ("Shiva receives the Ganga", 6, "ganga"),
            ("Narasimha appears from the pillar", 3, "pillar"),
        ]:
            self.assertEqual(
                stage3d.plan(title, beat, BOARDS[title].split("|")[beat], "")["prop"],
                prop,
            )
        self.assertIn(
            "crocodile",
            stage3d.plan("Vishnu frees Gajendra", 0, "Crocodile seizes elephant", "")[
                "cast"
            ],
        )

    def test_rebuild_after_failure(self):
        script = story()

        def write(*args):
            args[4].write_bytes(b"shadow")
            return 24

        with tempfile.TemporaryDirectory() as path, patch.object(
            stage3d, "encode", side_effect=TimeoutError
        ), patch.object(
            cloud_animation, "encode", side_effect=write
        ) as encoder, patch.object(
            cloud_animation, "inspect"
        ):
            cloud_animation.render(script, [1] * 10, path)
            self.assertEqual(encoder.call_count, 10)
            self.assertEqual(script["animation_style"], "shadow-theatre")
            self.assertTrue(
                all(
                    "shadow_stage" in sc["clip_source"]["url"]
                    for sc in script["scenes"]
                )
            )

    @unittest.skipUnless(os.getenv("RENDER_STAGE_TEST"), "requires renderer")
    def test_cloud_render(self):
        script = story()
        path = Path(os.environ["RENDER_STAGE_TEST"])
        path.mkdir(exist_ok=True)
        with patch.object(
            cloud_animation, "encode", side_effect=AssertionError("Unexpected fallback")
        ):
            cloud_animation.render(script, [8] * 10, path)
        self.assertEqual(script["animation_engine"], "project-3d")
        self.assertTrue(
            all(sc["clip_source"]["frames"] == 192 for sc in script["scenes"])
        )
        self.assertEqual(
            len({sc["clip_source"]["sha256"] for sc in script["scenes"]}), 10
        )
