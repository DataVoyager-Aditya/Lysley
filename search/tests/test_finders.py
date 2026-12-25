import unittest

import store
from finders import take_turns, trusted
from memory import Teacher
from quota import Quota
from tests.fakes import FakeYouTube, refusal
from understand import Concept
from youtube import YouTube


def teacher(name, link=""):
    return Teacher(name, link, votes=1, others=0, reasons=[("learner", "", "https://a.org")])


class Trusted(unittest.TestCase):
    """The finder that goes to the teachers people recommend."""

    def setUp(self):
        self.site = FakeYouTube()
        self.notes = []

    def visits(self, *teachers):
        """The channels it searches in."""
        db = store.open_database(":memory:")
        self.addCleanup(db.close)
        youtube = YouTube("key", Quota(db), store.SavedAnswers(db), self.site.get_json, wait=lambda seconds: None)
        concept = Concept("calculus/chain_rule", "The chain rule", "Calculus", "en", goals=[], names=["chain rule", "u-substitution"],
                          not_about=[], searches=[], course_searches=[], teachers=list(teachers))
        list(trusted(youtube, concept, self.notes.append))
        searches = [asked for method, asked, _ in self.site.calls if method == "search" and asked["type"] == "video"]
        self.assertLessEqual({asked["q"] for asked in searches}, {"chain rule"})
        return [asked["channelId"] for asked in searches]

    def test_how_it_finds_the_channel(self):
        self.site.channels = {"@profleonard": ("UC1", "Professor Leonard"), "@black": ("UC2", "blackpenredpen"),
                              "@statquest": ("UC3", "StatQuest with Josh Starmer"), "patrickJMT": ("UC4", "patrickJMT")}
        for one, channel, searches in (  # a search costs one of our 100 a day
            (teacher("Professor Leonard", "https://www.youtube.com/@profleonard/videos"), "UC1", 0),  # its address is known
            (teacher("StatQuest"), "UC3", 0),                                                         # its handle can be guessed
            (teacher("PatrickJMT", "https://youtube.com/user/patrickJMT"), "UC4", 0),
            (teacher("Professor Leonard", "https://youtube.com/@gone"), "UC1", 1),                     # YouTube's search knows it
            (teacher("Professor Leonard", "https://youtube.com/@black"), "UC1", 1),                    # a wrong address
        ):
            with self.subTest(one):
                self.site.calls.clear()
                self.assertEqual(self.visits(one)[-1:], [channel])
                self.assertEqual([asked.get("type") for _, asked, _ in self.site.calls].count("channel"), searches)
        self.assertEqual(self.notes, [])

    def test_exactly_the_same_name_goes_first(self):
        self.site.channels = {"@mb-hindi": ("UC1", "Magnet Brains Hindi"), "@mb": ("UC2", "Magnet Brains")}
        self.assertEqual(self.visits(teacher("Magnet Brains")), ["UC2"])

    def test_a_channel_with_a_similar_name_is_not_the_teacher(self):
        self.site.channels = {"@professorleonard": ("UC1", "Professor"), "@x": ("UC2", "Leonard Cohen")}
        self.assertEqual(self.visits(teacher("Professor Leonard")), [])
        self.assertEqual(self.notes, ["Recommended, but we found no YouTube channel with their name: Professor Leonard"])

    def test_a_channel_that_youtube_does_not_show_is_no_channel(self):
        self.site.channels = {"@two": ("UC2", "Two")}
        self.site.problems = [refusal(403, "channelForbidden"), refusal(404, "channelNotFound")]
        self.assertEqual(self.visits(teacher("One", "https://youtube.com/@one"), teacher("Two")), ["UC2"])
        self.assertEqual(self.notes, ["Recommended, but we found no YouTube channel with their name: One"])

    def test_one_channel_is_searched_once(self):
        self.site.channels = {"@trefor": ("UC1", "Dr. Trefor Bazett")}
        self.assertEqual(self.visits(teacher("Trefor Bazett"), teacher("Dr. Trefor Bazett")), ["UC1"])

    def test_ten_teachers_and_no_more(self):
        self.site.channels = {"@trefor": ("UC-T", "Dr. Trefor Bazett"), **{f"@t{n}": (f"UC{n}", f"T{n}") for n in range(20)}}
        wanted = [teacher("Khan Academy"), teacher("Nobody Knows"), teacher("Trefor Bazett"), teacher("Dr. Trefor Bazett"),
                  *(teacher(f"T{n}") for n in range(20))]
        self.assertEqual(self.visits(*wanted), ["UC-T", *(f"UC{n}" for n in range(9))])
        self.assertEqual(self.notes, ["Recommended, but we have to ask them first: Khan Academy",
                                      "Recommended, but we found no YouTube channel with their name: Nobody Knows"])

    def test_a_channel_that_cannot_be_searched_does_not_stop_the_others(self):
        self.site.channels = {"@one": ("UC1", "One"), "@two": ("UC2", "Two")}
        self.site.refused = {("chain rule", "UC1"): refusal(400, "invalidChannelId")}
        self.assertEqual(self.visits(teacher("One"), teacher("Two")), ["UC1", "UC2"])
        self.assertIn("won't search inside One's channel", self.notes[0])


class Lines(unittest.TestCase):
    def test_take_turns(self):
        self.assertEqual(take_turns([["a", "b", "c"], [], ["d", "a"], ["e"]]), ["a", "d", "e", "b", "c"])
        self.assertEqual(take_turns([]), [])
