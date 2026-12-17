import base64, io, os, unittest
from unittest.mock import patch
from PIL import Image
import art_reference as refs
import images
from devotional import EPISODES


class ReferenceTests(unittest.TestCase):
    @patch.dict(os.environ,NARASIMHA_REFERENCE_JPEG="")
    def test_all_current_deities_have_cached_guides(self):
        for title,name,*_ in EPISODES:
            ref=refs.guide({"topic_title":title},{"characters":[name]})
            self.assertEqual(ref[0],name)
            self.assertTrue(ref[2].startswith(b"\xff\xd8"))

    def test_no_deity_in_empty_hall(self):
        self.assertIsNone(refs.guide({},{"characters":[],"image_prompt":"A cracked palace pillar"}))

    def test_private_reference_overrides_print(self):
        buf=io.BytesIO()
        Image.new("RGB",(140,260),"gold").save(buf,"JPEG")
        scene={"image_prompt":"Narasimha emerges to protect Prahlada","characters":["Narasimha","Prahlada"]}
        with patch.dict(os.environ,NARASIMHA_REFERENCE_JPEG=base64.b64encode(buf.getvalue()).decode()):
            ref=refs.guide({},scene)
            self.assertEqual(Image.open(io.BytesIO(ref[2])).size,(140,260))
            pair,rule=refs.compare({},scene,Image.new("RGB",(220,400)))
            self.assertEqual(pair.width,372)
            self.assertIn("right picture",rule)
            self.assertIn("two muscular human arms",images.full_prompt({},scene))
            self.assertIn("behind little Prahlada",images.full_prompt({},scene))
