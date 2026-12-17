import unittest
from unittest.mock import patch

import devotional
import discovery
import uploaders


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.script = dict(
            language="te",
            topic_title="Krishna welcomes Sudama",
            title="Watch #viral",
            hashtags=["#Shiva"],
        )

    def test_entire_rotation(self):
        self.assertEqual(set(discovery.EPISODES), {e[0] for e in devotional.EPISODES})
        for topic, entry in discovery.EPISODES.items():
            script = dict(
                self.script,
                topic_title=topic,
                description="#viral",
                music_credit="Score\nComposer",
            )
            self.assertEqual(discovery.title_for(script, "te"), entry.title)
            self.assertLessEqual(len(entry.title), 95)
            for platform, count in [("instagram", 5), ("youtube", 11)]:
                with self.subTest(topic=topic, platform=platform):
                    text = uploaders.caption(script, platform)
                    tags = [w.casefold() for w in text.split() if w.startswith("#")]
                    self.assertEqual(len(tags), count)
                    self.assertEqual(len(set(tags)), count)
                    self.assertIn("#aigenerated", tags)
                    self.assertIn("#" + entry.tags.split()[3], text)
                    self.assertNotIn("#viral", text)
                    self.assertTrue(
                        text.startswith(
                            entry.hook if platform == "instagram" else entry.summary
                        )
                    )
                    self.assertTrue(text.endswith("Score\nComposer"))
                    self.assertLessEqual(len(text), 2000)

    @patch("googleapiclient.http.MediaFileUpload")
    @patch("googleapiclient.discovery.build")
    def test_scheduled_short(self, build, media):
        insert = build.return_value.videos.return_value.insert
        insert.return_value.next_chunk.return_value = (None, {"id": "mock"})
        uploaders.upload_youtube("mock.mp4", self.script, "2026-12-18T02:15:00Z")
        body = insert.call_args.kwargs["body"]
        self.assertTrue(body["status"]["containsSyntheticMedia"])
        self.assertEqual(body["status"]["privacyStatus"], "private")
        snippet = body["snippet"]
        self.assertIn("కుచేలుడు", snippet["title"])
        self.assertIn("Sudama", snippet["tags"])
        self.assertEqual(
            {w.casefold() for w in snippet["description"].split() if w.startswith("#")},
            set(
                "#SriKrishna #Kucheludu #Sudama #AIgenerated #telugushorts #telugustories #god #శ్రీకృష్ణుడు #కుచేలుడు #భక్తికథలు #mythologyshorts".casefold().split()
            ),
        )

    def test_generated_copy(self):
        title = "శ్రీకృష్ణుడు అటుకుల మూట ఎందుకు విప్పాడు?"
        line = "కుచేలుడు తన మిత్రుడికి అటుకులు తీసుకొచ్చాడు."
        script = dict(
            self.script,
            title=title,
            description=line + " #spam",
            discussion_question=title,
        )
        self.assertEqual(discovery.title_for(script, "te"), title)
        for platform in ("instagram", "youtube"):
            text = uploaders.caption(script, platform)
            self.assertIn(line, text)
            self.assertNotIn("#spam", text)
            self.assertLessEqual(text.count("?"), 1)

    def test_other_language(self):
        script = dict(
            self.script,
            language="en",
            display_title="An offering",
            description="x" * 3000,
            hashtags="#Friendship #friendship #viral #భక్తి",
            music_credit="Original score",
        )
        text = uploaders.caption(script)
        self.assertIn("An offering", text)
        self.assertIn("#Friendship #భక్తి #AIgenerated", text)
        self.assertTrue(text.endswith("Original score"))
        self.assertLessEqual(len(text), 2000)
