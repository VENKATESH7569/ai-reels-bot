import os
import unittest
import tempfile
from unittest.mock import patch, Mock
import numpy as np
import cv2 as cv
import cinema_light
import painted
import voice
import video


class CinemaLight(unittest.TestCase):
    @patch.dict(os.environ,EPIC_CUT="1",GEMINI_NARRATOR="Aoede")
    @patch("voice.LANGUAGE","te")
    def test_all_epic_moods(self):
        for mood in ("warm","devotional","dramatic"):
            for gender in ("male","female"):
                self.assertEqual(voice.narrator(mood,gender),"Achird")
        with patch("voice.gemini_tts",return_value=False),patch("voice.edge_tts_scene") as edge:
            with self.assertRaisesRegex(RuntimeError,"Natural Telugu"):
                voice.make_voice({"mood":"warm","scenes":[{"narration":"line"}]},"unused")
            edge.assert_not_called()

    def test_depth_light(self):
        image=np.full((320,180,3),85,np.uint8)
        depth=np.zeros((320,180),np.uint8)
        depth[70:,65:110]=220
        result=cinema_light.relight(image,depth)
        self.assertEqual(result.shape,image.shape)
        self.assertEqual(result.dtype,np.uint8)
        self.assertGreater(np.std(result),3)
        self.assertTrue((image==85).all())

    def test_motion_takes_have_lighting(self):
        fake=Mock()
        fake.get.return_value=24
        frame=np.full((160,90,3),120,np.uint8)
        fake.read.side_effect=[(True,frame)]*12+[(False,None)]
        stage=Mock()
        stage.depth_map.return_value=np.zeros((1280,720),np.uint8)
        with patch.object(cv,"VideoCapture",return_value=fake),patch.object(cinema_light,"relight",side_effect=lambda im,*a:im) as light:
            count=sum(1 for _ in painted.sequence(stage,None,.5,0,0,take="clip",fps=30))
        self.assertEqual(count,15)
        self.assertEqual(light.call_count,count)

    @patch.dict(os.environ,EPIC_CUT="1",REQUIRE_MOTION_CLIPS="1")
    @patch("video.LANGUAGE","te")
    def test_missing_voice_or_lighting_blocks(self):
        with tempfile.TemporaryDirectory() as d,patch("video.WORK",d+"/work"),patch("video.paced_voice",return_value=[]),patch("motion_clips.prepare",return_value=[]):
            story={"scenes":[],"animation_style":"painted-epic"}
            with self.assertRaisesRegex(RuntimeError,"Achird"):
                video.build_video(story,d+"/film.mp4")
            story["narrator"]="Achird"
            with self.assertRaisesRegex(RuntimeError,"lighting"):
                video.build_video(story,d+"/film.mp4")
