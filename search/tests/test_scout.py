import unittest
from datetime import datetime, timedelta, timezone

from memory import Memory, open_memory
from scout import _as_a_reader_sees_it, a_few_at_a_time, find_teachers, in_its_own_words, where_it_says_so
from tests.fakes import FakeAI, FakeWeb, Raw, cloudflare_error, tavily_error
from websearch import WebSearch
from words import plain

SOME_DAY = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)


def says(teacher, words, who="learner", **more):
    """One line in the form that the AI hands in after reading."""
    return {"teacher": teacher, "link": "", "named": teacher, "who": who, "why": "Clear", "words": words, **more}


class ScoutTest(unittest.TestCase):
    def setUp(self):
        self.db = open_memory(":memory:")
        self.addCleanup(self.db.close)
        self.now = SOME_DAY
        self.memory = Memory(self.db, lambda: self.now)
        self.web = FakeWeb()
        self.ai = FakeAI(self.answer)
        self.plan = {"searches": ["calculus forum", "calculus blog"], "about_one": ["TEACHER calculus review"]}
        self.finds = {}  # a part of a page -> what the AI notes when it reads that page
        self.notes = []

    def answer(self, task):
        if "Please write the searches" in task:
            return self.plan
        found = [one for part, lines in self.finds.items() if part in task for one in lines]
        return {"recommendations": found}

    def find(self, tavily_key="tavily key"):
        web = WebSearch(tavily_key, self.web.post_json, self.web.get_robots_txt, wait=lambda seconds: None)
        return find_teachers("Calculus", "en", self.memory, self.ai.brain(), web, self.notes.append, lambda: self.now)

    def readings(self):
        return [one.task for one in self.ai.questions if "Below are web pages" in one.task]


class LookingForTeachers(ScoutTest):
    def test_from_nothing_to_a_teacher_with_reasons(self):
        forum = "On YouTube, Professor Leonard got me through calculus. See youtube.com/@leonard."
        review = "My review: Professor Leonard explains every step."
        self.web.pages = {"calculus forum": {"https://forum.org/1": forum},
                          "Professor Leonard calculus review": {"https://blog.org/x": review, "https://other.org": "Leonard Cohen"}}
        self.finds = {
            forum: [says("Professor Leonard", "Professor Leonard got me through calculus", link="youtube.com/@leonard")],
            review: [says("Professor Leonard", "Leonard explains every step", "reviewer", why="Every step")]}
        teacher, = self.find()
        self.assertEqual((teacher.name, teacher.link, teacher.votes, teacher.others),
                         ("Professor Leonard", "youtube.com/@leonard", 1, 1))
        self.assertEqual(teacher.reasons, [("learner", "Clear", "https://forum.org/1"),
                                           ("reviewer", "Every step", "https://blog.org/x")])
        self.assertEqual(self.web.searches, ["calculus forum", "calculus blog", "Professor Leonard calculus review"])
        self.assertEqual([one.thinks_first for one in self.ai.questions], [True, False, False])  # it only thinks about the plan
        self.assertEqual(self.notes[1:], ["Pages to read from people who talk about their teachers: 1",
                                          "Pages to read about Professor Leonard: 1"])
        self.assertNotIn("Leonard Cohen", self.readings()[1])  # his full name isn't on that page, so nobody reads it
        self.assertIn("heard of already: none yet", self.readings()[0])
        self.assertIn("heard of already: Professor Leonard", self.readings()[1])  # so the AI writes his name the same way

    def test_the_second_time_it_remembers(self):
        page = "Channel tip: Leonard is very clear."
        self.web.pages["calculus forum"] = {"https://forum.org": page}
        self.finds = {page: [says("Leonard", "Leonard is very clear")]}
        first = self.find()
        asked = len(self.ai.questions), len(self.web.searches)
        self.now += timedelta(days=89)
        self.assertEqual(self.find(), first)
        self.assertEqual((len(self.ai.questions), len(self.web.searches)), asked)
        self.now += timedelta(days=2)  # teachers come and go, so after three months it looks again, with new searches
        self.plan = {**self.plan, "searches": ["calculus new forum"]}
        self.assertEqual(self.find(), first)
        self.assertIn("calculus new forum", self.web.searches)

    def test_only_what_stands_on_the_page_counts(self):
        page = "Channel tips: **Leonard** is [very clear](https://x.org/a). Patrick saved me too. More: x.org/leonard"
        self.web.pages["calculus forum"] = {"https://forum.org": page}
        self.finds = {"saved me": [says("Leonard", "Leonard is very clear", link="x.org/leonard"),            # not on YouTube
                                   says("Invented", "Invented is the best"),                  # nobody of this name
                                   says("Patrick", "Patrick is the best of all"),             # nobody said this
                                   says("Patrick", "patrick SAVED me, too!", link="youtube.com/evil"),  # an address that isn't there
                                   says("Nina", "Patrick saved me too"), says("Nina", "Patrick saved me too", named=""),
                                   says("Nina", "saved me too", named="Patrick"),              # three words are no proof
                                   says("", "Patrick saved me too", named="Patrick"),
                                   says("x" * 101, "Patrick saved me too", named="Patrick")]}
        self.assertEqual([(one.name, one.link) for one in self.find()], [("Leonard", ""), ("Patrick", "")])
        self.assertEqual(self.memory.known_teachers("Calculus"), ["Leonard", "Patrick"])

    def test_a_reason_that_is_copied_from_the_page_is_not_kept(self):
        page = "Channel tip: Leonard explains every single step and never gets tired."
        self.web.pages["calculus forum"] = {"https://a.org": page}
        self.finds = {page: [says("Leonard", "tip: Leonard explains every", why="Explains every single step and never gets tired")]}
        teacher, = self.find()
        self.assertEqual(teacher.reasons, [("learner", "", "https://a.org")])

    def test_if_a_page_names_somebody_twice_the_one_who_used_the_lessons_counts(self):
        page = "Good channels: Leonard, Nina and Patrick. A comment: Leonard got me through my exam."
        self.web.pages["calculus forum"] = {"https://forum.org": page}
        self.finds = {page: [says("Leonard", "Good channels: Leonard, Nina", "list"),
                             says("Leonard", "Leonard got me through my exam")]}
        teacher, = self.find()
        self.assertEqual((teacher.votes, teacher.others), (1, 0))

    def test_which_pages_the_ai_reads(self):
        story = " ".join(f"word{number}" for number in range(60))
        self.web.pages = {
            "calculus forum": {"https://a.org/1": f"My favourite channel, story one: {story}",
                               "https://nothing.org": "The history of calculus.",
                               "https://closed.org": "A YouTube tip nobody may read.",
                               "https://b.org/copy": f"Best channel ever! {story}"},
            "calculus blog": {"https://a.org/1": "The same address again, also about a channel",
                              "https://a.org/2": f"Channel number 2. The menu of this site: {story}",  # its own text again
                              **{f"https://a.org/{n}": f"Channel number {n}" for n in range(3, 6)}}}
        self.web.robots["closed.org"] = "User-agent: *\nDisallow: /"
        self.find()
        read, = self.readings()
        for part, there in (("story one", True), ("The history", False), ("nobody may read", False), ("Best channel ever", False),
                            ("same address", False), ("number 2", True), ("number 3", True), ("number 4", False)):
            with self.subTest(part):
                self.assertEqual(part in read, there)

    def test_a_page_that_turns_up_too_early_is_read_later(self):
        story = "Leonard got me through my exam."  # no word about YouTube, so at first we don't know that it helps
        self.web.pages = {"calculus forum": {"https://a.org": "Channel tip: Leonard is great", "https://b.org": story},
                          "Leonard calculus review": {"https://b.org": story}}
        self.finds = {"Channel tip": [says("Leonard", "tip: Leonard is great")], story: [says("Leonard", "Leonard got me through")]}
        teacher, = self.find()
        self.assertEqual(teacher.votes, 2)

    def test_the_ai_gets_no_more_searches_than_we_asked_for(self):
        self.plan = {"searches": [f"calculus {n}" for n in range(20)], "about_one": [f"TEACHER {n}" for n in range(5)]}
        self.web.pages["calculus 0"] = {"https://a.org": "Channel tip: Leonard is great"}
        self.finds = {"Channel tip": [says("Leonard", "tip: Leonard is great")]}
        self.find()
        self.assertEqual(self.web.searches, [*(f"calculus {n}" for n in range(12)), "Leonard 0", "Leonard 1"])

    def test_a_search_about_a_teacher_needs_a_place_for_the_name(self):
        plans = [{**self.plan, "about_one": about_one} for about_one in (
            ["calculus review"], ["Teacher review", "TEACHER review"], ["TEACHER review", "calculus review"])]
        self.ai.answer = lambda task: plans.pop(0) if "Please write the searches" in task else self.answer(task)
        self.web.pages["calculus forum"] = {"https://a.org": "Channel tip: Leonard is great"}
        self.finds = {"Channel tip": [says("Leonard", "tip: Leonard is great")]}
        self.find()
        for question in self.ai.questions[1:3]:
            self.assertIn("must have the word TEACHER in it", question.task)
        self.assertEqual((plans, self.web.searches), ([], ["calculus forum", "calculus blog", "Leonard review"]))

    def test_a_plan_without_searches_is_not_remembered(self):
        plan = self.plan
        for missing in plan:
            self.plan = {**plan, missing: []}
            self.assertEqual(self.find(), [])
            self.assertIn("stopped early. The AI handed in an empty list", self.notes[-1])
        self.assertEqual(self.web.searches, [])
        self.plan = plan
        self.find()
        self.assertEqual(self.web.searches, plan["searches"])

    def test_it_reads_a_few_pages_at_a_time_and_cuts_long_ones(self):
        self.web.pages["calculus forum"] = {f"https://site{n}.org": f"Channel tip {n}." + f" x{n}" * length
                                            for n, length in enumerate((40_000, 9_000, 9_000, 1))}
        self.find()
        self.assertEqual([task.count("<page address=") for task in self.readings()], [1, 3])
        self.assertLess(len(self.readings()[0]), 65_000)

    def test_links_that_lead_away_from_youtube_are_left_out(self):
        self.web.pages["calculus forum"] = {"https://a.org": "Channel tip: [Leonard](https://www.youtube.com/@leonard) "
                                                             "beats [my school](https://school.org/a/very/long/address)."}
        self.find()
        self.assertIn("[Leonard](https://www.youtube.com/@leonard) beats [my school].", self.readings()[0])

    def test_a_broken_link_does_not_swallow_what_follows(self):
        page = "Tips: [Nina]( and [Leonard](https://youtube.com/@leonard) got me through. [Not him]( but [Patrick](https://x.org)."
        self.web.pages["calculus forum"] = {"https://a.org": page}
        self.finds = {"Nina": [says("Leonard", "Nina and Leonard got me through")]}
        self.assertEqual(len(self.find()), 1)
        self.assertIn("[Not him]( but [Patrick].", self.readings()[0])

    def test_it_looks_into_ten_names_and_no_more(self):
        names = [f"Teacher{chr(65 + n)}" for n in range(13)]
        page = " ".join(f"A good channel: {name}." for name in names)
        self.web.pages["calculus forum"] = {"https://list.org": page}
        self.finds = {page: [says(name, f"A good channel: {name}", "list") for name in names]}
        self.assertEqual(len(self.find()), len(names))
        self.assertEqual(len(self.web.searches), 2 + 10)

    def test_pages_the_ai_cannot_read_are_skipped(self):
        self.web.pages["calculus forum"] = {f"https://site{n}.org": f"Channel tip: Leonard is great, number {n}." + f" x{n}" * length
                                            for n, length in enumerate((9_000, 9_000, 9_000))}
        self.finds = {"number 2.": [says("Leonard", "tip: Leonard is great")]}
        self.ai.answer = lambda task: Raw("Sorry") if "number 1." in task else self.answer(task)
        self.assertEqual(len(self.find()), 1)
        self.assertEqual(self.notes[2:], ["Pages we skipped: 2. The AI didn't fill in the form."])
        self.assertIsNone(self.memory.scouted("Calculus", "en"))  # two of three is too many

    def test_a_search_that_tavily_refuses_is_skipped(self):
        self.web.pages["calculus blog"] = {"https://a.org": "Channel tip: Leonard is great"}
        self.finds = {"Leonard": [says("Leonard", "tip: Leonard is great")]}
        self.web.problems = [tavily_error(400, "No such thing")]
        self.assertEqual(len(self.find()), 1)
        self.assertIn("We skipped one search", self.notes[1])


class CutShort(ScoutTest):
    """What a run keeps when it has to stop, and what the next one does."""

    def test_when_the_searches_are_used_up_we_keep_what_we_have(self):
        self.web.pages["calculus forum"] = {"https://a.org": "Channel tip: Leonard is great"}
        self.finds = {"Leonard": [says("Leonard", "tip: Leonard is great")]}
        post_json = self.web.post_json
        self.web.post_json = lambda address, question, headers: post_json(address, question, headers) \
            if len(self.web.searches) < 2 else (_ for _ in ()).throw(tavily_error(432))
        self.assertEqual([one.name for one in self.find()], ["Leonard"])
        self.assertIn("used up. There are 1,000 new ones next month", self.notes[-1])
        self.assertIsNone(self.memory.scouted("Calculus", "en"))

        self.web.post_json = post_json
        self.find()  # goes on with the searches that the AI wrote the first time
        self.assertEqual([one.thinks_first for one in self.ai.questions].count(True), 1)
        self.assertIsNotNone(self.memory.scouted("Calculus", "en"))

    def test_when_the_ai_has_no_units_left_it_goes_on_the_next_day(self):
        self.web.pages["calculus forum"] = {f"https://site{n}.org": f"Channel tip: Teacher{n} is great." + f" x{n}" * 15_000 for n in range(5)}
        self.finds = {f"Teacher{n} is": [says(f"Teacher{n}", f"tip: Teacher{n} is great")] for n in range(5)}
        self.ai.answer = lambda task: cloudflare_error(429, 4006) if len(self.readings()) > 2 else self.answer(task)
        self.assertEqual([one.name for one in self.find()], ["Teacher0", "Teacher1"])
        self.assertIn("stopped early. Today's free units for the AI are used up", self.notes[-1])
        self.assertIsNone(self.memory.scouted("Calculus", "en"))

        self.ai.answer, self.now = self.answer, self.now + timedelta(days=1)
        self.ai.questions.clear()
        self.assertEqual(len(self.find()), 5)
        self.assertEqual(sum("Channel tip: Teacher0" in task or "Channel tip: Teacher1" in task for task in self.readings()), 0)
        self.assertEqual(len(self.readings()), 3)
        self.assertIsNotNone(self.memory.scouted("Calculus", "en"))

        self.now += timedelta(days=91)  # but after three months it reads all of them again
        self.ai.questions.clear()
        self.find()
        self.assertEqual(len(self.readings()), 5)

    def test_the_pages_of_yesterday_count_when_a_site_has_many(self):
        self.memory.note_read("Calculus", "en", ["https://a.org/1", "https://a.org/2"])
        self.now += timedelta(days=1)
        self.web.pages["calculus forum"] = {f"https://a.org/{n}": f"Channel tip number {n}" for n in range(2, 6)}
        self.find()
        self.assertEqual([[f"number {n}" in task for n in range(2, 6)] for task in self.readings()], [[False, True, False, False]])

    def test_the_next_day_it_still_notices_copies(self):
        story = " ".join(f"word{number}" for number in range(60))
        self.memory.note_read("Calculus", "en", ["https://a.org"])
        self.now += timedelta(days=1)
        self.web.pages["calculus forum"] = {"https://a.org": f"Channel tips: {story}", "https://copy.org": f"Best channel tips! {story}",
                                            "https://new.org": "Another channel tip"}
        self.find()
        self.assertEqual([("word1 " in task, "Another channel tip" in task) for task in self.readings()], [(False, True)])

    def test_when_the_ai_does_not_answer_it_stops_at_once(self):
        self.web.pages["calculus forum"] = {f"https://site{n}.org": f"Channel tip {n}" + f" x{n}" * 15_000 for n in range(5)}
        self.ai.answer = lambda task: cloudflare_error(503) if "Below are web pages" in task else self.answer(task)
        self.assertEqual(self.find(), [])
        self.assertEqual(len(set(self.readings())), 1)  # and doesn't try all the others
        self.assertIn("stopped early. The free AI doesn't answer right now", self.notes[-1])
        self.assertIsNone(self.memory.scouted("Calculus", "en"))

    def test_without_a_key_it_says_so(self):
        self.assertEqual(self.find(tavily_key=None), [])
        self.assertIn("To search the web we need a Tavily key", self.notes[-1])

    def test_when_nobody_recommends_anybody_that_is_an_answer_too(self):
        self.web.pages["calculus forum"] = {"https://a.org": "A YouTube video about calculus."}
        self.assertEqual((self.find(), self.find()), ([], []))
        self.assertEqual(self.web.searches, self.plan["searches"])  # it doesn't search again every time

    def test_when_there_was_nothing_to_read_it_looks_again_next_time(self):
        self.find()
        self.assertIsNone(self.memory.scouted("Calculus", "en"))
        self.plan = {**self.plan, "searches": ["better words"]}  # and not with the searches that led nowhere
        self.web.pages["better words"] = {"https://a.org": "Channel tip: Leonard is great"}
        self.finds = {"Channel tip": [says("Leonard", "tip: Leonard is great")]}
        self.find()
        self.assertEqual(self.web.searches, ["calculus forum", "calculus blog", "better words", "Leonard calculus review"])
        first = self.memory.scouted("Calculus", "en")
        self.now += timedelta(days=91)
        self.web.pages.clear()
        self.assertEqual(len(self.find()), 1)  # we still know Leonard
        self.assertEqual(self.memory.scouted("Calculus", "en"), first)

    def test_a_search_in_which_most_pages_were_skipped_does_not_count(self):
        self.web.pages["calculus forum"] = {f"https://site{n}.org": f"Channel tip number {n}." + f" x{n}" * 15_000 for n in range(4)}
        for unreadable, counts in ((3, False), (2, True)):  # the second time it has read one of them already
            with self.subTest(unreadable):
                self.ai.answer = lambda task: Raw("Sorry") if any(f"number {n}." in task for n in range(unreadable)) else self.answer(task)
                self.find()
                self.assertEqual(self.memory.scouted("Calculus", "en") is not None, counts)
        self.assertEqual([one.thinks_first for one in self.ai.questions].count(True), 2)  # the second time with new searches

    def test_a_search_in_which_most_searches_were_skipped_does_not_count(self):
        self.memory.note_read("Calculus", "en", ["https://a.org"])  # yesterday, before the units ran out
        self.now += timedelta(days=1)
        for refused, counts in ((2, False), (1, True)):
            with self.subTest(refused):
                self.web.problems = [tavily_error(400)] * refused
                self.find()
                self.assertEqual(self.memory.scouted("Calculus", "en") is not None, counts)


class Portions(unittest.TestCase):
    def test_no_page_gets_lost(self):
        for lengths, portions in (([], []), ([10], [1]), ([60_001, 1], [1, 1]), ([30_000, 30_000, 1], [2, 1]), ([1, 60_000, 60_000], [1, 1, 1])):
            with self.subTest(lengths):
                pages = {f"https://site{n}.org": "x" * length for n, length in enumerate(lengths)}
                some = list(a_few_at_a_time(pages))
                self.assertEqual([len(one) for one in some], portions)
                self.assertEqual([page for one in some for page in one.items()], list(pages.items()))


class OnThePage(unittest.TestCase):
    def test_when_a_reason_is_copied(self):
        page = plain("Leonard explains every single step and never gets tired of my questions. I love it!")
        for why, kept in (("Patient, and shows every single step", True), ("I love it!", True), ("", True),  # three words could be anybody's
                          ("Never gets tired of my questions", False), ("explains every single step and never gets tired", False),
                          ("For beginners. Leonard explains every single step and never gets lost", False)):
            with self.subTest(why):
                self.assertEqual(in_its_own_words(why, page), why if kept else "")
        self.assertEqual(len(in_its_own_words("Very patient. " * 50, page)), 200)
        page = _as_a_reader_sees_it("*Leonard* explains the A\\* search [step by step](https://a.org), and I never got lost")
        for why in ("explains the A* search step by step", "*Leonard* explains the A\\* search [step by step](https://a.org)"):
            self.assertEqual(in_its_own_words(why, page), "")

    def test_where_it_says_so(self):
        pages = {"https://a.org": "leonard is my hero", "https://b.org": "patrick is great and leonard is far too slow"}
        seen = {"https://c.org": _as_a_reader_sees_it("Leonard helped me with *Physics C* and *A* *b* **c**. *Leonard shows how the A\\* search "
                                                      "works in C*. I took Leonard for C\\# and C\\+\\+.")}
        for words in ("Leonard helped me with Physics C and A b c", "Leonard helped me with *Physics C", "Leonard shows how the A* search works in C",
                      "works in C*. I took Leonard for C# and C++.", "I took Leonard for C\\# and C\\+\\+"):
            with self.subTest(words):
                self.assertEqual(where_it_says_so(says("Leonard", words), seen), "https://c.org")
        for name, words, page in (("Leonard", "Leonard is my hero!", "https://a.org"), ("Leonard", "is far too slow", "https://b.org"),
                                  ("Patrick", "Leonard is far too slow", "https://b.org"), ("Patrick", "Patrick is far too slow", None),
                                  ("Leonard", "[Leonard](https://youtube.com/x) is my hero", "https://a.org"),
                                  ("Leonard", "is my hero", None)):  # three words are no proof
            with self.subTest(words):
                self.assertEqual(where_it_says_so(says(name, words), pages), page)
