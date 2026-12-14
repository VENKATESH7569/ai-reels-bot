"""Offline checks for metrics, grounding, credits, and script selection."""
from datetime import date
import unittest
from unittest.mock import patch
import soundtrack as st


class SoundtrackTests(unittest.TestCase):
    topic = "Hanuman crosses the ocean"

    def row(self, site, track="wilds", views=200001, likes=10001):
        return dict(site=site, track=track, views=views, likes=likes)

    def test_strict_per_post_per_platform(self):
        allowed = ["wilds", "climb"]
        both = [self.row(site) for site in st.SITES]
        self.assertEqual(st.rank(both, allowed), ["wilds"])
        for i in range(2):
            for change in [{"likes":10000}, {"views":200000}, {"track":"climb"}]:
                pair = both.copy()
                pair[i] = dict(pair[i], **change)
                self.assertEqual(st.rank(pair*3, allowed), [])
        self.assertFalse(st.rank(both[:1], allowed))
        self.assertFalse(st.rank(both, ["climb"]))
        self.assertEqual(st.rank(both+[self.row(site, "climb", 350000, 20000)
                                      for site in st.SITES], allowed), ["climb", "wilds"])

    def test_require_matching_post_citation_and_exact_artist(self):
        url = "https://www.instagram.com/reel/Example1234/"
        line = f"Hanuman|Into The Wilds|Scott Buckley|{date.today()}|{url}|333333|22222"
        def parse(text, link=url):
            meta = {"groundingChunks":[{"web":{"uri":link}}],
                    "groundingSupports":[{"segment":{"text":text},"groundingChunkIndices":[0]}]}
            return st.extract({"groundingMetadata":meta}, "instagram", self.topic)
        self.assertEqual(len(parse(line)), 1)
        for invalid in ["333K", "hidden", "-1", ""]:
            self.assertFalse(parse(line.replace("333333", invalid)))
        self.assertFalse(parse(line, url.replace("Example","Another")))
        alternate = parse(line.replace("Scott Buckley","another artist"))
        self.assertFalse(st.rank(alternate, ["wilds"]))
        self.assertFalse(st.shortlist(alternate))
        alternate.append(dict(alternate[0], site="youtube"))
        self.assertEqual(st.shortlist(alternate)[0]["artist"], "another artist")
        self.assertFalse(st.rank(alternate, ["wilds"]))
        self.assertFalse(parse(line.replace("Scott Buckley", "Ergashov")))
        self.assertFalse(parse(line.replace("Hanuman","Krishna")))
        self.assertFalse(parse(line.replace(str(date.today()),"2018-01-01")))
        ref = url.replace("Example1234","DdNliMKI8tx")
        self.assertFalse(parse(line.replace(url,ref), ref))

    @patch("soundtrack.subprocess.run")
    @patch("soundtrack.search", side_effect=TimeoutError)
    def test_search_outage_preserves_credit_and_schedule(self, search, run):
        script = {"topic_title":self.topic}
        st.prepare(script,[0,2,4,6],10,"work","")
        self.assertEqual(search.call_count,2)
        self.assertNotIn("music_selection", script)
        self.assertEqual(script["music_search"]["qualified"], [])
        run.assert_not_called()

    @patch("soundtrack.subprocess.run")
    @patch("soundtrack.discover", return_value={"qualified":["wilds"]})
    def test_qualified_track_gets_credit(self, search, run):
        script = {"topic_title":self.topic}
        st.prepare(script,[0,2,4,6],10,"work","")
        self.assertEqual(script["music_selection"]["mode"], "cross-platform match")
        self.assertIn("Scott Buckley",script["music_credit"])
        self.assertIn("creativecommons.org",script["music_credit"])
        run.assert_called_once()

if __name__ == "__main__":
    unittest.main()
