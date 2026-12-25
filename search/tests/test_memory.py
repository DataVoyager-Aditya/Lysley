import contextlib
import io
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import memory
from memory import Memory, open_memory, whose

SOME_DAY = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)


class TheMemory(unittest.TestCase):
    def setUp(self):
        self.db = open_memory(":memory:")
        self.addCleanup(self.db.close)
        self.memory = Memory(self.db, lambda: SOME_DAY)

    def recommend(self, name, page, who="learner", words=None, why="", link="", subject="Calculus", language="en"):
        """One recommendation. If the test doesn't say which words, no other page has the same ones."""
        return self.memory.recommend(subject, language, name, link, who, why, words or f"{name} {page}", page)

    def votes(self):
        return [(one.name, one.votes, one.others) for one in self.memory.teachers("Calculus", "en")]

    def test_one_website_has_one_vote(self):
        for page in ("https://a.org/1", "https://www.a.org/2", "https://b.org/1"):
            self.recommend("Leonard", page)
        self.recommend("Patrick", "https://c.org/1")
        self.assertEqual(self.votes(), [("Leonard", 2, 0), ("Patrick", 1, 0)])

    def test_only_people_who_used_the_lessons_have_a_vote(self):
        for number, who in enumerate(("learner", "teacher", "reviewer", "list", "list")):
            self.recommend("Leonard", f"https://site{number}.org", who)
        self.recommend("Leonard", "https://leonard.org", "self")
        self.recommend("Nobody", "https://nobody.org", "self")  # only on their own page
        self.assertEqual(self.votes(), [("Leonard", 2, 3)])

    def test_happy_learners_on_the_teachers_own_site_do_not_count(self):
        for page in ("https://www.vora-classes.com/reviews", "https://sites.google.com/view/voraclasses/home", "https://voraclasses.in"):
            self.recommend("Vora Classes", page)
        self.assertEqual(self.votes(), [])
        self.recommend("Vora Classes", "https://forum.org/vora-classes")
        self.assertEqual(self.votes(), [("Vora Classes", 1, 0)])

    def test_the_others_only_decide_when_votes_are_equal(self):
        for number in range(9):
            self.recommend("Famous", f"https://list{number}.org", "list")
        for name, page, who in (("Anna", "https://a.org", "learner"), ("Zoe", "https://b.org", "learner"),
                                ("Zoe", "https://c.org", "list"), ("Zoe", "https://b.org/list", "list")):
            self.recommend(name, page, who)
        # b.org has a vote for Zoe already, so its list doesn't count on top
        self.assertEqual(self.votes(), [("Zoe", 1, 1), ("Anna", 1, 0), ("Famous", 0, 9)])

    def test_the_same_text_on_two_sites_counts_once(self):
        self.assertTrue(self.recommend("Leonard", "https://a.org", words="Leonard saved me in calculus!"))
        self.assertFalse(self.recommend("Leonard", "https://copy.org", words="leonard saved me, in Calculus"))
        self.assertFalse(self.recommend("Leonard", "https://a.org", words="The same page again"))
        self.assertEqual(self.votes(), [("Leonard", 1, 0)])

    def test_one_teacher_with_several_spellings(self):
        self.recommend("blackpenredpen", "https://a.org")
        self.recommend("Black Pen Red Pen", "https://b.org", link="https://youtube.com/blackpenredpen")
        self.recommend("BLACKPENREDPEN", "https://c.org", link="https://youtube.com/another")
        teacher, = self.memory.teachers("Calculus", "en")
        self.assertEqual((teacher.name, teacher.votes, teacher.link), ("blackpenredpen", 3, "https://youtube.com/blackpenredpen"))

    def test_every_subject_and_language_has_its_own_teachers(self):
        self.recommend("Leonard", "https://a.org")
        self.recommend("Mohit", "https://a.org", language="hi")
        self.recommend("Karpathy", "https://a.org", subject="Machine learning")
        self.assertEqual([len(self.memory.teachers(subject, language)) for subject, language in (
            ("Calculus", "en"), ("Calculus", "hi"), ("Machine learning", "en"), ("Machine learning", "hi"))], [1, 1, 1, 0])
        self.assertEqual(self.memory.known_teachers("Calculus"), ["Leonard", "Mohit"])

    def test_the_most_important_reasons_come_first(self):
        self.recommend("Leonard", "https://list.org", "list", why="On a list")
        self.recommend("Leonard", "https://review.org", "reviewer", why="Long but clear")
        self.recommend("Leonard", "https://z.org", why="Takes time for every step")
        teacher, = self.memory.teachers("Calculus", "en")
        self.assertEqual([(who, why) for who, why, _ in teacher.reasons], [
            ("learner", "Takes time for every step"), ("reviewer", "Long but clear"), ("list", "On a list")])

    def test_on_a_shared_site_every_writer_has_a_vote(self):
        for page, owner in (
            ("https://www.example.org/blog/1", "example.org"),
            ("https://github.com/anna/calculus/blob/main/README.md", "github.com/anna"),
            ("https://github.com", "github.com"),
            ("https://sites.google.com/view/mr-smith/calculus", "sites.google.com/view/mr-smith"),
            ("https://sites.google.com/school.org/math", "sites.google.com"),
            ("https://notgithub.com/anna", "notgithub.com"),
        ):
            with self.subTest(page):
                self.assertEqual(whose(page), owner)

    def test_thoughts_and_concepts(self):
        self.assertIsNone(self.memory.recall("words for x"))
        for answer in ({"names": ["श्रृंखला नियम"]}, {"names": ["chain rule"]}):
            self.memory.remember("words for x", answer, "a model")
            self.assertEqual(self.memory.recall("words for x"), answer)
        self.assertEqual(self.memory.concept("calculus/chain_rule", "The chain rule", "Calculus"), ("The chain rule", "Calculus"))
        self.assertEqual(self.memory.concept("calculus/chain_rule", "Chain Rule", "calculus"), ("The chain rule", "Calculus"))
        self.assertEqual(self.memory.concepts(), [("The chain rule", "Calculus")])

    def test_a_subject_is_always_written_the_same_way(self):
        self.recommend("Karpathy", "https://a.org", subject="Machine learning")
        self.memory.concept("organic_chemistry/alkenes", "Alkenes", "Organic Chemistry")
        for wrote, subject in (("Machine Learning", "Machine learning"), ("machine-learning", "Machine learning"),
                               ("organic chemistry", "Organic Chemistry"), ("Machine", "Machine")):
            with self.subTest(wrote):
                self.assertEqual(self.memory.concept(f"x/{wrote}", "Something", wrote), ("Something", subject))

    def test_when_we_last_looked(self):
        self.assertIsNone(self.memory.scouted("Calculus", "en"))
        self.memory.note_scouted("Calculus", "en")
        self.assertEqual(datetime.fromisoformat(self.memory.scouted("Calculus", "en")), SOME_DAY)
        self.assertIsNone(self.memory.scouted("Calculus", "hi"))

    def test_which_pages_we_have_read(self):
        self.memory.note_read("Calculus", "en", ["https://a.org", "https://b.org"])
        for subject, language, since, pages in (
            ("Calculus", "en", None, 2), ("Calculus", "en", "2026-12-21T12:00:00+00:00", 2),
            ("Calculus", "en", SOME_DAY.isoformat(), 0), ("Calculus", "hi", None, 0), ("Biology", "en", None, 0)):
            with self.subTest((subject, language, since)):
                self.assertEqual(len(self.memory.pages_read(subject, language, since)), pages)
        Memory(self.db, lambda: SOME_DAY + timedelta(days=1)).note_read("Calculus", "en", ["https://a.org"])  # once more
        self.assertEqual(self.memory.pages_read("Calculus", "en", SOME_DAY.isoformat()), ["https://a.org"])


class TheFile(unittest.TestCase):
    def test_it_is_kept_and_can_be_printed_without_other_peoples_words(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            path = Path(folder) / "new" / "memory.db"
            with closing(open_memory(path)) as db:
                Memory(db).recommend("Calculus", "hi", "Mohit Tyagi", "", "learner", "Explains slowly", "मुझे समझ आया",
                                     "https://a.org/x")
            screen = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
            with mock.patch.object(memory, "open_memory", lambda: open_memory(path)), contextlib.redirect_stdout(screen):
                memory.main()
            screen.flush()
            said = screen.buffer.getvalue().decode("utf-8")
            for part in ("Calculus (hi)", "Mohit Tyagi. Votes: 1. Other websites: 0", "learner: Explains slowly", "https://a.org/x"):
                self.assertIn(part, said)
            self.assertNotIn("मुझे".encode(), path.read_bytes())  # we keep a fingerprint of them, nothing more
