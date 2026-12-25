"""The whole of step 1, from a few words to three queues, against the stand-ins."""

import io
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest import mock

import brain
import candidates
import memory
import store
import websearch
from candidates import build_queues, few_per_channel_first
from finders import BIGGEST_COURSE
from memory import Teacher
from quota import DAILY_ALLOWANCE, Quota
from tests.fakes import FakeAI, FakeWeb, FakeYouTube, Raw, cloudflare_error, refusal, video
from understand import Concept, Search
from youtube import YouTube, YouTubeKeyError


def video_id(name):
    return name.ljust(11, "-")  # every YouTube video id has 11 characters


def teacher(name):
    return Teacher(name, "", votes=1, others=0, reasons=[("learner", "Clear", "https://a.org")])


CONCEPT = Concept(
    id="calculus/chain_rule", name="The chain rule", subject="Calculus", language="en", goals=[],
    names=["chain rule", "function of a function"], not_about=["probability"],
    searches=[Search("chain rule intuition", "idea"), Search("chain rule examples", "examples", "long")],
    course_searches=["calculus full course"], teachers=[teacher("First"), teacher("Second")],
)


class ThreeQueues(unittest.TestCase):
    def setUp(self):
        self.db = store.open_database(":memory:")
        self.addCleanup(self.db.close)
        self.quota = Quota(self.db)
        self.site = FakeYouTube()
        self.site.channels = {"@first": ("UC1", "First"), "@second": ("UC2", "Second")}
        self.notes = []

    def add(self, name, *details, **more):
        self.site.videos[video_id(name)] = video(*details, **more)
        return video_id(name)

    def build(self):
        youtube = YouTube("key", self.quota, store.SavedAnswers(self.db), self.site.get_json, wait=lambda seconds: None)
        return build_queues(youtube, CONCEPT, self.notes.append)

    def test_each_queue_in_its_own_order(self):
        a1, a2, b1 = self.add("a1", channel="UC1"), self.add("a2", channel="UC1"), self.add("b1", channel="UC2")
        self.site.searches[("chain rule", "UC1")] = [a1, a2]
        self.site.searches[("chain rule", "UC2")] = [b1]

        intro = self.add("intro", "What is calculus?", "UC5")
        c1, c2 = self.add("c1", "Lesson 9: chain rule", "UC5"), self.add("c2", "Chain rule", "UC6")
        self.site.searches["calculus full course"] = ["PL1", "PL2"]
        self.site.playlists = {"PL1": [intro, c1], "PL2": [c2]}

        s1, s2, s3, other = (self.add(name, channel=channel) for name, channel in (("s1", "S"), ("s2", "S"), ("s3", "S"), ("o", "O")))
        self.site.searches["chain rule intuition"] = [s1, s2, other]
        self.site.searches["chain rule examples"] = [s3, s1]

        result = self.build()
        self.assertEqual(result.queues, {
            "trusted": [a1, b1, a2],  # each teacher's first, then each teacher's second
            "courses": [c1, c2],
            "search": [s1, s3, other, s2],  # each search's first, then each search's second. But a channel's third goes last
        })
        self.assertEqual((result.left_out, self.notes, result.complete, result.videos()), ({}, [], True, 9))
        self.assertEqual([asked["videoDuration"] for _, asked, _ in self.site.calls
                          if asked.get("q", "").startswith("chain rule ")], ["any", "long"])
        # 2 teachers + 1 course search + 2 searches; 2 channels + 2 playlists + 1 call for the facts
        self.assertEqual((self.quota.used_today("search"), self.quota.used_today("other")), (5, 5))

        self.assertEqual(self.build().queues, result.queues)
        self.assertEqual(self.quota.used_today("search"), 5)  # the second run is free

    def test_a_video_we_cannot_use_does_not_cost_its_line_a_turn(self):
        bad, gone = self.add("bad", embeddable=False), video_id("gone")
        other = self.add("other", "Chain rule of probability")
        a, b, c = (self.add(name, channel=name) for name in ("a", "b", "c"))
        self.site.searches["chain rule intuition"] = [bad, gone, other, a, b]
        self.site.searches["chain rule examples"] = [c, bad]
        result = self.build()
        self.assertEqual(result.queues["search"], [a, c, b])
        self.assertEqual(sorted(result.left_out.values()), [[bad], [gone], [other]])  # "bad" was found twice

    def test_a_course_that_vanished_does_not_stop_us(self):
        good = self.add("good")
        self.site.searches["calculus full course"] = ["PL-gone", "PL1"]
        self.site.playlists = {"PL1": [good]}
        result = self.build()
        self.assertEqual((result.queues["courses"], result.complete), ([good], True))
        self.assertEqual(self.notes, ["Playlists skipped because they are gone or hold more than 600 videos: 1"])

    def test_when_youtube_goes_down_we_do_not_try_every_course(self):
        self.site.searches["calculus full course"] = [f"PL{n}" for n in range(50)]
        self.site.down_after = 5  # 2 channels, 2 searches inside them, 1 search for courses
        self.assertFalse(self.build().complete)
        self.assertEqual(len(self.site.calls), 5 + 3 + 3)  # two finders try 3 times and stop
        self.assertEqual(len(self.notes), 2)

    def test_a_long_course_is_read_to_the_end_and_a_huge_pile_is_skipped(self):
        for size, queue, calls in ((BIGGEST_COURSE, 1, BIGGEST_COURSE // 50), (BIGGEST_COURSE + 1, 0, 1)):
            with self.subTest(size):
                self.setUp()
                lessons = [self.add(f"v{n}", f"Lesson {n}") for n in range(size - 1)]
                self.site.searches["calculus full course"] = ["PL"]
                self.site.playlists = {"PL": [*lessons, self.add("last", "Lesson 600: chain rule")]}
                self.assertEqual(len(self.build().queues["courses"]), queue)
                pages = [method for method, _, _ in self.site.calls if method == "playlistItems"]
                self.assertEqual(len(pages), calls)

    def test_when_the_searches_run_out_we_keep_what_we_have(self):
        first = self.add("first", channel="UC1")
        self.site.searches[("chain rule", "UC1")] = [first]
        for _ in range(DAILY_ALLOWANCE["search"] - 1):
            self.quota.spend("search", "earlier today")
        result = self.build()
        self.assertEqual((result.queues["trusted"], result.complete), ([first], False))
        self.assertEqual(len(self.notes), 3)  # each finder says that it stopped

    def test_a_bad_key_stops_everything_at_once(self):
        self.site.problems = [refusal(400, "API_KEY_INVALID")] * 9
        with self.assertRaises(YouTubeKeyError):
            self.build()
        self.assertEqual(len(self.site.calls), 1)

    def test_few_per_channel_first(self):
        facts = {v: {"channel_id": v[0]} for v in ("a1", "a2", "a3", "a4", "b1")}
        self.assertEqual(few_per_channel_first(["a1", "a2", "a3", "a4", "b1"], facts), ["a1", "a2", "b1", "a3", "a4"])


class TheCommand(unittest.TestCase):
    """What somebody types, what the screen shows, and what is saved. Only the three services are stand-ins."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.site, self.web, self.ai = FakeYouTube(), FakeWeb(), FakeAI(self.think)
        self.keys = {"YOUTUBE_API_KEY": "key", "CLOUDFLARE_ACCOUNT_ID": FakeAI.ACCOUNT, "CLOUDFLARE_API_TOKEN": FakeAI.TOKEN,
                     "TAVILY_API_KEY": "tavily key"}

        self.wishes = {"chain rule": [("The chain rule", "Calculus")]}
        self.web.pages = {"calculus forum": {
            "https://forum.org/x": "Channel tips: First is very clear. Second is slow, but good.",
            "https://blog.org/y": "The channel First saved me.", "https://c.org": "A channel: First. It is so funny!"}}
        self.site.channels = {"@first": ("UC1", "First"), "@second": ("UC2", "Second")}
        for name, title in (("a", "Chain rule"), ("b", "The chain rule"), ("c", "चेन रूल Chain rule हिंदी")):
            self.site.videos[video_id(name)] = video(title, name)
        self.site.searches = {("chain rule", "UC1"): [video_id("a")], ("chain rule", "UC2"): [video_id("b")]}

    def test_what_people_say_is_shown_and_the_text_is_not_kept(self):
        thread = "https://www.reddit.com/r/calculus/comments/abc1/"
        self.web.threads["Second Calculus worth it or avoid"] = {thread + "title/": ("Is Second any good?", "Nobody's secret")}
        said = self.type("chain rule")
        self.assertIn("What people say in discussions: praise 1, warnings 0, neither 0\n     "
                      f"praise: {thread}", said)
        self.assertEqual(len(self.web.thread_searches), 2 * 2)  # two for each teacher
        with closing(memory.open_memory(self.folder / "memory.db")) as db:
            self.assertNotIn("secret", "\n".join(db.iterdump()))

    def think(self, task):
        """What the AI hands in for each kind of task."""
        if "Somebody wrote to a learning app" in task:
            wish = task.split("<wish>")[1].split("</wish>")[0]
            concepts = [{"name": name, "subject": subject} for name, subject in self.wishes.get(wish, [])]
            return {"concepts": concepts, "sorry": "" if concepts else "Sorry, we can't teach that."}
        if "Which small things" in task:
            return {"goals": ["Differentiate (3x + 1)^5"], "mistakes": []}
        name = task.split("lessons about ")[1].split(" (")[0].removeprefix("The ") if "lessons about " in task else ""
        if "write down titles" in task:
            return {"good": [f"{name} made easy"], "bad": [f"{name} for probability"]}
        if "needs three lists" in task:
            return {"names": [name], "not_about": ["probability"], "searches": [
                {"words": f"{name} {angle}", "angle": angle, "length": "any"} for angle in ("intuition", "examples")]}
        if "whole recorded courses" in task:
            return {"searches": ["calculus full course"]}
        if "Please write the searches" in task:
            return {"searches": ["calculus forum"], "about_one": ["TEACHER review"]}
        if "discussions on the web" in task:
            return {"verdicts": [{"number": "1", "verdict": "praise", "sure": "yes"}]}
        assert "Below are web pages" in task
        return {"recommendations": [
            {"teacher": one, "link": "", "named": one, "who": "learner", "why": why, "words": words}
            for one, why, words in (("First", "", "First is very clear"), ("First", "Clear for beginners", "channel First saved me"),
                                    ("First", "Funny", "First. It is so funny"), ("Second", "", "Second is slow, but good"))]}

    def type(self, *words):
        """Run the command like somebody in a Windows terminal. Returns everything it said."""
        screen = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
        goodbye = ""
        no_wait = {"wait": lambda seconds: None}
        with (mock.patch.object(sys, "argv", ["candidates.py", *words]),
              mock.patch.object(sys, "stdout", screen),
              mock.patch.object(candidates, "secret", self.keys.get),
              mock.patch.object(candidates.brain, "Brain", lambda *keys, real=brain.Brain: real(*keys, self.ai.post_json, **no_wait)),
              mock.patch.object(candidates.websearch, "WebSearch", lambda key, real=websearch.WebSearch: real(
                  key, self.web.post_json, self.web.get_robots_txt, **no_wait)),
              mock.patch.object(candidates.youtube, "YouTube", lambda *parts: YouTube(*parts, self.site.get_json, **no_wait)),
              mock.patch.object(candidates, "open_memory", lambda: memory.open_memory(self.folder / "memory.db")),
              mock.patch.object(store, "open_database", lambda open_it=store.open_database: open_it(self.folder / "library.db"))):
            try:
                candidates.main()
            except SystemExit as problem:
                goodbye = str(problem)
        screen.flush()
        return screen.buffer.getvalue().decode("utf-8").replace("\r", "") + goodbye

    def saved(self, concept="calculus/chain_rule", language="en"):
        with closing(store.open_database(self.folder / "library.db")) as db:
            return [row["video_id"] for row in db.execute(
                "select video_id from candidates where concept = ? and language = ? order by finder, place", (concept, language))]

    def last_turn(self):
        with closing(store.open_database(self.folder / "library.db")) as db:
            return store.last_turn(db, "calculus/chain_rule", "en")

    def forget_answers(self, queues=False):
        """As if ten days had passed. Then the queues are gone too, but most tests want to see what happens to them."""
        with closing(store.open_database(self.folder / "library.db")) as db, db:
            db.execute("delete from saved_answers")
            if queues:
                db.execute("delete from candidates")

    def add_lessons(self, *names):
        """One video for each of these concepts. The first search about the concept finds it."""
        for name in names:
            self.site.videos[video_id(name)] = video(name, name)
            self.site.searches[f"{name} intuition"] = [video_id(name)]

    def test_a_normal_day(self):
        many = [f"s{n}" for n in range(11)]
        self.site.videos.update({video_id(name): video("Chain rule", name) for name in many})
        self.site.videos[video_id("dice")] = video("Chain rule of probability", "UC-dice")
        self.site.searches["chain rule intuition"] = [video_id(name) for name in ("dice", "gone", *many)]
        said = self.type("chain", "rule")
        for part in (
            "The chain rule (Calculus, en)", "1. Differentiate (3x + 1)^5",
            "RECOMMEND: 2", "1. First. Votes: 3. Other websites: 0\n     learner: Clear for beginners\n     https://blog.org/y",
            "2. Second. Votes: 1. Other websites: 0\n     learner: gives no reason\n     https://forum.org/x",
            "VIDEOS FOR THE AI TO WATCH: 13", "TRUSTED: 2 in the queue",
            f"1. Chain rule\n     a channel, 10 min, https://youtu.be/{video_id('a')}",
            "1 because its title is about something else\n         Chain rule of probability (UC-dice channel)",
            "1 because it was deleted or made private",
            "Used today from this computer: 5 of 100 YouTube searches and 3 of 10000 other calls",
            "The AI used about 8273 units in this run, and 10000 a day are free",  # the stand-in uses a lot
        ):
            with self.subTest(part):
                self.assertIn(part, said)
        self.assertEqual(self.saved(), [video_id(name) for name in (*many, "a", "b")])

        asked = len(self.ai.questions), len(self.web.searches), len(self.site.calls)
        self.assertIn("VIDEOS FOR THE AI TO WATCH: 13", self.type("chain rule"))
        self.assertEqual((len(self.ai.questions), len(self.web.searches), len(self.site.calls)), asked)  # all remembered

    def test_hindi_titles_can_be_printed(self):
        self.site.searches[("chain rule", "UC1")] = [video_id("c")]
        self.assertIn("चेन रूल", self.type("chain rule", "--language", "hi"))
        self.assertEqual((self.saved(language="hi"), self.saved()), ([video_id("c"), video_id("b")], []))

    def test_a_run_that_is_cut_short_never_replaces_a_longer_queue(self):
        self.site.searches["chain rule intuition"] = [video_id("a")]
        self.type("chain rule")  # takes 5 searches. TRUSTED gets a and b, SEARCH gets a
        before = self.saved(), self.last_turn()
        self.forget_answers()

        # Now only one search is left. The first teacher has more to offer than before, but SEARCH gets nothing.
        for name in ("d", "e"):
            self.site.videos[video_id(name)] = video("Chain rule", name)
        self.site.searches[("chain rule", "UC1")] = [video_id(name) for name in ("a", "b", "d", "e")]
        with mock.patch.dict(DAILY_ALLOWANCE, search=6):
            said = self.type("chain rule")
        self.assertIn("TRUSTED: 4 in the queue", said)
        self.assertIn("NOT SAVED", said)
        self.assertEqual((self.saved(), self.last_turn()), before)

    def test_a_run_that_is_cut_short_is_better_than_nothing(self):
        for allowance, queue in ((1, ["a"]), (2, ["a", "b"])):
            with self.subTest(allowance), mock.patch.dict(DAILY_ALLOWANCE, search=allowance):
                said = self.type("chain rule")
                self.assertNotIn("NOT SAVED", said)
                self.assertIn("NOT FINISHED. The AI still has to look for more videos about The chain rule.", said)
                self.assertEqual(self.saved(), [video_id(name) for name in queue])

    def test_a_complete_run_replaces_a_bigger_one(self):
        self.type("chain rule")
        self.forget_answers()
        self.site.searches[("chain rule", "UC2")] = []
        self.assertNotIn("NOT SAVED", self.type("chain rule"))
        self.assertEqual(self.saved(), [video_id("a")])

    def test_when_youtube_is_down_it_says_so_and_saves_nothing(self):
        self.type("chain rule")
        self.forget_answers()
        self.site.down_after = 0
        said = self.type("chain rule")
        self.assertIn("The trusted finder stopped early. youtube.googleapis.com answered with error 503", said)
        self.assertIn("no videos at all about The chain rule, so nothing was saved", said)
        self.assertEqual(self.saved(), [video_id("a"), video_id("b")])

    def test_a_whole_course_takes_several_days(self):
        self.wishes["calculus"] = [(name, "Calculus") for name in ("Limits", "Slopes", "Nothing", "Areas")]
        self.add_lessons("Limits", "Slopes", "Areas")
        # A concept takes 4 searches here (2 teachers, 2 of its own), and the first one also takes 1 for the courses.
        with mock.patch.dict(DAILY_ALLOWANCE, search=7):
            said = self.type("calculus")
        self.assertIn("This takes 4 concepts: Limits, Slopes, Nothing, Areas", said)
        self.assertIn("1 of 4, Limits: 1 videos for the AI to watch", said)
        self.assertIn("1 of 4 concepts have their videos now. Run the same command again", said)
        self.assertNotIn("Every concept has had its turn", said)
        self.assertEqual((self.saved("calculus/limits"), self.saved("calculus/slopes")), ([video_id("Limits")], []))

        said = self.type("calculus")  # the next day
        self.assertNotIn("1 of 4", said)
        self.assertIn("2 of 4, Slopes: 1 videos", said)
        self.assertIn("no videos at all about Nothing", said)
        self.assertIn("4 of 4, Areas: 1 videos", said)
        self.assertEqual(self.web.searches, ["calculus forum", "First review", "Second review"])  # once for the whole subject
        for said in (said, self.type("calculus")):  # now everything is done. That should be said, too
            self.assertIn("Every concept has had its turn. To see the goals, teachers and videos of one of them, type only its name, "
                          "such as: Limits", said)
        self.assertNotIn("Every concept", self.type("chain rule"))

    def test_a_long_course_gets_to_its_end(self):
        names = ("Limits", "Slopes", "Areas")
        self.wishes["calculus"] = [(name, "Calculus") for name in names]
        self.add_lessons(*names)
        done = lambda: [name for name in names if self.saved(f"calculus/{name.lower()}")]
        with mock.patch.dict(DAILY_ALLOWANCE, search=9):  # enough for two concepts, as in the test above
            self.type("calculus")
        self.assertEqual(done(), ["Limits", "Slopes"])
        self.forget_answers(queues=True)
        for allowance, now_done in ((9 + 5, ["Areas"]), (9 + 9, ["Limits", "Areas"]), (99, ["Limits", "Slopes", "Areas"])):
            with mock.patch.dict(DAILY_ALLOWANCE, search=allowance):
                self.type("calculus")
            self.assertEqual(done(), now_done)  # what never had its turn, and then what had it longest ago

    def test_a_concept_without_any_videos_waits_for_its_next_turn_like_the_others(self):
        self.wishes["calculus"] = [("Nothing", "Calculus"), ("Limits", "Calculus")]
        self.add_lessons("Limits")
        with mock.patch.dict(DAILY_ALLOWANCE, search=5):
            self.assertIn("no videos at all about Nothing", self.type("calculus"))
        self.forget_answers()
        with mock.patch.dict(DAILY_ALLOWANCE, search=5 + 5):
            self.type("calculus")
        self.assertEqual(self.saved("calculus/limits"), [video_id("Limits")])

    def test_a_concept_that_was_cut_short_does_not_count_as_done(self):
        self.wishes["calculus"] = [("The chain rule", "Calculus"), ("Limits", "Calculus")]
        with mock.patch.dict(DAILY_ALLOWANCE, search=1):
            self.type("chain rule")
        self.assertEqual(self.saved(), [video_id("a")])
        self.type("calculus")
        self.assertEqual(self.saved(), [video_id("a"), video_id("b")])

    def test_a_concept_that_the_ai_cannot_do_does_not_stop_the_others(self):
        names = ["Limits", "Slopes", "Curves"]
        self.wishes["calculus"] = [(name, "Calculus") for name in names]
        self.add_lessons(*names)
        for sorry, words in ((Raw("Sorry"), "The AI didn't fill in the form."), (cloudflare_error(400, 5006, "Not allowed"), "Not allowed")):
            self.ai.answer = lambda task: sorry if "about Slopes (" in task else self.think(task)
            said = self.type("calculus")
            self.assertIn("We skipped Slopes. ", said)
            self.assertIn(words, said)
            self.assertIn("NOT FINISHED. The AI still has to work out Slopes. If", said)
            self.assertEqual([len(self.saved(f"calculus/{name.lower()}")) for name in names], [1, 0, 1])
        self.ai.answer = self.think
        self.assertIn("Every concept has had its turn", self.type("calculus"))
        self.assertEqual(self.saved("calculus/slopes"), [video_id("Slopes")])

        for wish, sorry, words in (("waves", Raw("Sorry"), "The AI didn't fill in the form."),  # there are no others
                                   ("waves and sums", cloudflare_error(401, 10000), "doesn't accept the account ID or the token")):
            self.wishes[wish] = [(name.capitalize(), "Calculus") for name in wish.split(" and ")]
            self.ai.answer = lambda task: sorry if "about Waves (" in task else self.think(task)
            said = self.type(wish)
            self.assertIn(words, said)
            self.assertNotIn("skipped", said)  # with a wrong key, the next concept would fail as well

    def test_a_concept_that_youtube_cannot_do_goes_to_the_end_of_the_line(self):
        names = ["Limits", "Slopes", "Curves"]
        self.wishes["calculus"] = [(name, "Calculus") for name in names]
        self.add_lessons(*names)
        self.site.refused["Slopes intuition"] = refusal(400, "", "Invalid search")
        self.assertIn("1 of 3 concepts have their videos now", self.type("calculus"))
        self.assertIn("2 of 3 concepts have their videos now", self.type("calculus"))
        self.assertEqual([len(self.saved(f"calculus/{name.lower()}")) for name in names], [1, 0, 1])

    def test_a_run_without_searches_does_not_undo_an_earlier_one(self):
        self.wishes["calculus"] = [("The chain rule", "Calculus"), ("Limits", "Calculus")]
        self.add_lessons("Limits")
        self.type("calculus")
        self.forget_answers()
        with mock.patch.dict(DAILY_ALLOWANCE, search=0):
            self.assertIn("nothing was saved", self.type("chain rule"))
        calls = len(self.site.calls)
        self.assertIn("Every concept has had its turn", self.type("calculus"))
        self.assertEqual(len(self.site.calls), calls)

    def test_the_next_run_adds_the_teachers_that_were_missing(self):
        self.wishes["calculus"] = [("Limits", "Calculus"), ("Slopes", "Calculus")]
        for name in ("Limits", "Slopes"):
            self.site.videos.update({video_id(name): video(name, name), video_id(f"{name}-UC1"): video(name, "UC1")})
            self.site.searches[f"{name} intuition"] = [video_id(name)]
            self.site.searches[(name, "UC1")] = [video_id(f"{name}-UC1")]
        key = self.keys.pop("TAVILY_API_KEY")
        for wish in ("chain rule", "calculus"):
            said = self.type(wish)
            self.assertIn("NOT FINISHED. The AI still has to look for teachers of Calculus.", said)
            self.assertNotIn("Every concept has had its turn", said)
        self.assertEqual((len(self.saved("calculus/limits")), len(self.saved("calculus/slopes"))), (1, 1))
        self.keys["TAVILY_API_KEY"] = key
        self.assertNotIn("NOT FINISHED", self.type("calculus"))
        self.assertEqual((len(self.saved("calculus/limits")), len(self.saved("calculus/slopes"))), (2, 2))
        self.assertNotIn("videos for the AI to watch", self.type("calculus"))  # now both are done

    def test_after_a_while_it_has_to_look_for_teachers_again(self):
        self.wishes["calculus"] = [("Limits", "Calculus"), ("Slopes", "Calculus")]
        self.add_lessons("Limits", "Slopes")
        self.assertNotIn("NOT FINISHED", self.type("calculus"))
        with closing(memory.open_memory(self.folder / "memory.db")) as db, db:
            db.execute("update scouted set looked_at = '2020-01-01T00:00:00+00:00'")
        self.forget_answers(queues=True)
        key = self.keys.pop("TAVILY_API_KEY")
        said = self.type("calculus")
        self.assertIn("NOT FINISHED. The AI still has to look for teachers of Calculus.", said)
        self.assertEqual(len(self.saved("calculus/limits")), 1)  # we still know the teachers from last time
        self.keys["TAVILY_API_KEY"] = key
        self.assertIn("1 of 2, Limits", self.type("calculus"))  # so it isn't done yet, although it has a queue
        self.assertNotIn("1 of 2, Limits", self.type("calculus"))

    def test_the_search_for_teachers_is_tried_once_in_a_run(self):
        self.wishes["calculus"] = [("Limits", "Calculus"), ("Slopes", "Calculus")]
        del self.keys["TAVILY_API_KEY"]
        self.assertEqual(self.type("calculus").count("we need a Tavily key"), 1)

    def test_ctrl_and_c(self):
        self.site.problems = [KeyboardInterrupt()]
        said = self.type("chain rule")
        self.assertIn("You stopped it. Run the same command again, and it goes on where it stopped.", said)
        self.assertIn("Used today from this computer", said)
        self.assertIn("VIDEOS FOR THE AI TO WATCH: 2", self.type("chain rule"))

    def test_what_it_says_when_something_is_missing(self):
        self.assertIn("Sorry, we can't teach that.", self.type("asdf"))
        self.ai.answer = lambda task: cloudflare_error(401, 10000, "Authentication error")
        said = self.type("limits")
        self.assertIn("doesn't accept the account ID or the token in search/.env", said)
        self.assertIn("The AI used about 0 units", said)  # it says so even when something goes wrong
        del self.keys["CLOUDFLARE_API_TOKEN"]
        self.assertIn("for that it needs Cloudflare", self.type("limits"))
        del self.keys["YOUTUBE_API_KEY"]
        self.assertIn("We need a YouTube key first", self.type("limits"))
        self.assertEqual(self.site.calls, [])

    def test_what_the_ai_knows_already_needs_no_other_key(self):
        self.type("chain rule")
        self.forget_answers()
        self.keys = {"YOUTUBE_API_KEY": "key"}
        self.assertIn("VIDEOS FOR THE AI TO WATCH: 2", self.type("chain rule"))
