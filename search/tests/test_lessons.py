import unittest

from lessons import Chapter, choose, chapters_in, described, find, why_not
from quota import Quota
from store import SavedAnswers, open_library
from tests.fakes import FakeSarvam, FakeYouTube, video
from understand import Concept
from youtube import YouTube

THREADING = Concept("sewing/threading", "Threading", "Sewing", ["Thread the needle", "Fill the bobbin"], [])
CHAPTERS = "0:00 Hello\n1:30 The needle\n4:00 The bobbin"


class ChaptersInADescription(unittest.TestCase):
    def names(self, *lines, seconds=3600):
        return [(one.name, one.starts, one.ends) for one in chapters_in("\n".join(lines), seconds)]

    def test_a_normal_list(self):
        self.assertEqual(chapters_in(f"Learn to sew!\n\n{CHAPTERS}\n\nThanks for watching", 600),
                         [Chapter("Hello", 0, 90), Chapter("The needle", 90, 240), Chapter("The bobbin", 240, 600)])

    def test_the_ways_in_which_teachers_write_them(self):
        """All of these are from real videos."""
        for lines, found in (
            (("(00:42) Decide what you want to sew.", "(2:39) Get sewing books.", "(1:04:05) Get a machine."),
             [("Decide what you want to sew", 42), ("Get sewing books", 159), ("Get a machine", 3845)]),
            (("1. What are loops? (00:27)", "2. While loops (01:52)", "3. For loops (08:44)"),
             [("What are loops?", 27), ("While loops", 112), ("For loops", 524)]),
            (("Chapter 1. 00:00 - 00:46 INTRO", "Chapter 2. 00:46 - 01:53 SINGER M1500", "Chapter 3. 01:53 - 04:18 BROTHER"),
             [("INTRO", 0), ("SINGER M1500", 46), ("BROTHER", 113)]),
            (("0:00 -1:29 intro", "1:29-2:19 starting set up ", "2:19-3:15 turning it on"), [("intro", 0), ("starting set up", 89), ("turning it on", 139)]),
            (("02:30- Vlookup ", " 30:15- Dget", "34:33-Large and small"), [("Vlookup", 150), ("Dget", 1815), ("Large and small", 2073)]),
            (("Bobbin winding 14:30", "Upper thread 20:10", "Zigzag stitching 28:36"), [("Bobbin winding", 870), ("Upper thread", 1210), ("Zigzag stitching", 1716)]),
            (("⏩ 00:00 परिचय", "▶ 02:10 सुई में धागा", "👉 05:20 बॉबिन https://example.com/x"), [("परिचय", 0), ("सुई में धागा", 130), ("बॉबिन", 320)]),
            (("0:00 range(start, end)", "0:30 The range() function", "1:00 Janome 725s (2nd Place)", "2:00 Practice [Q1]", "3:00) End"),
             [("range(start, end)", 0), ("The range() function", 30), ("Janome 725s (2nd Place)", 60), ("Practice [Q1]", 120), ("End", 180)]),
            (("0:00 => Hello", "1:00 *args and **kwargs", "2:00 __init__ and __str__", "3:00 .NET ***", "4:00 <div> and <span>.", "5:00 ***"),
             [("Hello", 0), ("*args and **kwargs", 60), ("__init__ and __str__", 120), (".NET", 180), ("<div> and <span>", 240)]),
            (("0:00 3 ways to start", "1:00 21. Uhr", "2:00 2nd way"), [("3 ways to start", 0), ("Uhr", 60), ("2nd way", 120)]),
        ):
            with self.subTest(lines[0]):
                self.assertEqual([(name, starts) for name, starts, _ in self.names(*lines, seconds=7200)], found)

    def test_what_is_no_list_of_chapters(self):
        for lines in (("",), ("0:00 Hello", "2:01 Example"), ("Live on Friday at 5:30 pm, 6:30 pm or 7:30 pm",),
                      ("Timing: 09:00 AM", "1:30 p.m. ET", "8:15 again"), ("0:00", "1:00", "2:00"), ("Ratio 3:2:1", "Date 12:12:2025", "v1.2:30")):
            with self.subTest(lines[0]):
                self.assertEqual(self.names(*lines), [])

    def test_strange_lists(self):
        self.assertEqual(self.names("0:00 Intro", "0:00 For loops", "3:06 While", "6:20 Break"),  # the same time twice: the second one counts
                         [("For loops", 0, 186), ("While", 186, 380), ("Break", 380, 3600)])
        self.assertEqual(self.names("0:00 A", "1:00 B", "2:00 C", "2:00:00 Behind the end"), [])  # the video was cut later, so all times are wrong
        for ad in ("Live class every day at 8:00 PM", "Timing - 08:00 pm to 9:00 pm", "Join us (8:00 p.m.)"):
            self.assertEqual(self.names("0:00 A", "1:00 B", "2:00 C", ad, seconds=660)[-1], ("C", 120, 660))
        self.assertEqual([name for name, *_ in self.names("00:00 Tenses", "02:30 Am, is, are", "1:02:15 AM modulation", "1:03:00 Say 7:30 pm", seconds=7200)],
                         ["Tenses", "Am, is, are", "AM modulation", "Say pm"])
        self.assertEqual([name for name, *_ in self.names("Live at 8:30", "0:00 A", "1:00 B", "2:00 C", "0:00 क", "1:00 ख")], ["A", "B", "C"])


class LessonTest(unittest.TestCase):
    def setUp(self):
        db = open_library(":memory:")
        self.addCleanup(db.close)
        self.site = FakeYouTube()
        self.youtube = YouTube(self.site.KEY, Quota(db), SavedAnswers(db), self.site)


class Finding(LessonTest):
    def reason(self, item, language="hi", concept=THREADING):
        self.setUp()
        self.site.videos["x"] = item
        return why_not(self.youtube.details(["x"])["x"], concept, language)

    def test_what_we_can_not_use(self):
        self.assertIsNone(self.reason(video()))
        self.assertEqual(why_not(None, THREADING, "hi"), "it was deleted or made private")
        fine = self.youtube.details(["x"])["x"]
        for fact, value, words in (("plays_here", False, "blocked in India"), ("age_restricted", True, "adults only"), ("live", True, "live stream")):
            self.assertIn(words, why_not(fine | {fact: value}, THREADING, "hi"))
        for item, words in ((video(privacyStatus="private"), "not public"), (video(embeddable=False), "embedding"), (video(madeForKids=True), "for kids"),
                            (video(length="P0D"), "live stream"), (video(channel="khanacademymedicine"), "ask its teacher"), (video(channel="NPTEL - Indian Institute"), "ask its"),
                            (video(length="PT12M1S"), "no chapters")):
            with self.subTest(words):
                self.assertIn(words, self.reason(item))
        self.assertIsNone(self.reason(video(length="PT12M")))
        self.assertIsNone(self.reason(video(length="PT3H", description=CHAPTERS)))

    def test_languages(self):
        tamil, hindi, english, sanskrit = (Concept("x/y", "Greetings", subject, [], []) for subject in ("Tamil", "Hindi", "Spoken English", "Sanskrit"))
        for title, label, learner, concept, fits in (
            ("Threading a machine", "", "hi", THREADING, True), ("Threading a machine", "en-GB", "hi", THREADING, True), ("Threading a machine", "te", "hi", THREADING, False),
            ("सुई में धागा", "", "hi", THREADING, True), ("सुई में धागा", "", "mr", THREADING, True), ("सुई में धागा", "", "ta", THREADING, False),
            ("Threading in Telugu", "en", "hi", THREADING, False), ("Threading in Telugu", "en", "te", THREADING, True),  # the title is right
            ("Threading in Hindi", "en", "en", THREADING, False), ("Threading | हिन्दी", "", "hi", THREADING, True),
            ("Threading in Hindi and English", "", "en", THREADING, True), ("Costura", "pt-BR", "en", THREADING, False),
            ("CPR कैसे देते हैं", "en", "en", THREADING, False), ("CPR कैसे देते हैं", "en", "hi", THREADING, True),
            ("Threading | हिंदी में", "en", "en", THREADING, False), ("Threading Bangla Tutorial", "", "ta", THREADING, False), ("How to thread - Urdu", "en", "en", THREADING, False),
            ("Threading (with English subtitles)", "ta", "hi", THREADING, False), ("Threading, subtitles in English", "hi", "en", THREADING, False),
            ("Threading in Hindi with English subtitles", "", "en", THREADING, False), ("Threading (with English subtitles)", "", "ta", THREADING, True),
            ("सुईत दोरा कसा ओवायचा मराठीत", "en", "hi", THREADING, False), ("Thread the needle Kannadadalli", "", "hi", THREADING, False),
            ("Sewing in Bangladesh", "en", "en", THREADING, True), ("Threading with Tamil and English subtitles", "en", "hi", THREADING, True),
            ("Surya Namaskar with Sanskrit names", "en", "en", THREADING, True), ("Threading a Punjabi suit", "hi", "hi", THREADING, True), ("Threading", "zxx", "ta", THREADING, True),  # nobody speaks in it
            ("Silai machine me dhaga kaise dale", "en", "en", THREADING, False), ("Silai machine me dhaga kaise dale", "", "hi", THREADING, True),
            ("Learn Hindi letters अ आ इ", "en", "en", hindi, True), ("Learn English in Hindi", "en", "en", english, False),
            ("अंग्रेज़ी बोलना सीखें", "en", "hi", english, True), ("Learn Sanskrit letters अ आ इ", "en", "en", sanskrit, True),
            ("Learn Tamil greetings", "en", "en", tamil, True), ("Learn Tamil greetings", "", "hi", tamil, True), ("Learn Tamil through Telugu", "", "hi", tamil, False),
        ):
            with self.subTest(title, label=label, learner=learner):
                self.assertEqual(self.reason(video(title, language=label), learner, concept) is None, fits)

    def test_the_language_that_the_ai_reads(self):
        for title, learner, spoken in (("In Bengali and English", "hi", "en"), ("In Bengali and English", "bn", "bn"), ("Threading", "hi", "")):
            self.setUp()
            self.site.videos["x"], self.site.searches["one"] = video(title), ["x"]
            lesson, = find([("one", "any")], THREADING, learner, self.youtube)
            self.assertEqual(lesson.spoken, spoken)

    def test_a_search_brings_each_lesson_once_and_the_best_of_each_search_first(self):
        self.site.videos = {name: video(f"Lesson {name}", length="PT5M") for name in "abcd"} | {"z": video("Long", length="PT1H", description=CHAPTERS, language="hi")}
        self.site.searches = {"one": ["a", "b", "z", "gone"], "two": ["c", "a", "d"]}
        found = find([("one", "medium"), ("one", "long"), ("two", "medium")], THREADING, "hi", self.youtube)
        self.assertEqual([lesson.id for lesson in found], ["a", "z", "c", "b", "d"])
        self.assertEqual((found[1].spoken, found[1].seconds, [one.name for one in found[1].chapters]), ("hi", 3600, ["Hello", "The needle", "The bobbin"]))
        self.assertEqual((found[0].spoken, found[0].chapters), ("", []))


class Choosing(LessonTest):
    def test_prism_says_yes_or_no(self):
        self.site.videos = {"a": video("A needle"), "b": video("A poem"), "c": video("A bobbin", language="hi", description=CHAPTERS)}
        self.site.searches["one"] = ["a", "b", "c"]
        ai = FakeSarvam(decide=lambda text, question: 0.2 if "poem" in question else 0.9)
        found = find([("one", "medium")], THREADING, "hi", self.youtube)
        self.assertEqual([lesson.id for lesson in choose(found, THREADING, THREADING.goals, "hi", ai.prism())], ["c", "a"])  # Hindi comes first
        (text, questions), = ai.decisions
        self.assertIn("understands Hindi and English", text)
        self.assertIn("- Fill the bobbin", text)
        self.assertIn('Title: "A bobbin". Language: Hindi. Chapters: Hello; The needle; The bobbin', questions["c"]["instructions"])

    def test_many_lessons_and_none(self):
        self.site.videos = {f"v{count}": video() for count in range(50)} | {f"w{count}": video() for count in range(11)}
        self.site.searches = {"one": list(self.site.videos)[:50], "two": list(self.site.videos)[50:]}
        ai = FakeSarvam()
        found = find([("one", "medium"), ("two", "medium")], THREADING, "en", self.youtube)
        self.assertEqual(len(choose(found, THREADING, ["x"], "en", ai.prism())), 61)
        self.assertEqual([len(questions) for _, questions in ai.decisions], [50, 11])
        self.assertEqual(choose([], THREADING, ["x"], "en", ai.prism()), [])

    def test_a_title_can_not_fill_the_whole_question(self):
        self.site.videos["a"] = video("x", description="\n".join(f"{count}:00 {'word ' * 30}" for count in range(100)), length="PT3H")
        self.site.searches["one"] = ["a"]
        lesson, = find([("one", "long")], THREADING, "en", self.youtube)
        self.assertEqual((len(lesson.chapters), max(len(one.name) for one in lesson.chapters)), (100, 100))
        self.assertEqual(len(described(lesson)), 1_500)


if __name__ == "__main__":
    unittest.main()
