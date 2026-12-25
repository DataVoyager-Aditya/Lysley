import io
import random
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest import mock

import exam
from brain import MODELS, Brain, BrainStops
from exam import JOBS, NoExam, good_clips, make_exam, mark, passes, remembers, who_passes
from memory import Memory, open_memory
from tests.fakes import Raw, cloudflare_error
from tests.school import BOASTS, School, by, good_checker, is_wrong, quality

CHECK, CHOOSE = JOBS
GEMMA, GLM = MODELS


def only_wrong_if(sees):
    """A checker that sees only some of the wrong lines."""
    def checker(lines):
        steps, wrong = good_checker(lines)
        return steps, [number for number in wrong if sees(lines[number - 1])]
    return checker


def sometimes(chance, otherwise):
    """A checker that is right by chance, and otherwise says always the same."""
    dice = random.Random(1)
    return lambda lines: good_checker(lines) if dice.random() < chance else otherwise


NO_COMPLAINT, NOTHING_GOOD = ({"1": 1, "2": 1, "3": 1}, []), ({}, [])


def without(word):
    """What a comparer sees that overlooks these lines."""
    return lambda lines: quality([line for line in lines if not line.startswith(word)])


BAD_CHECKERS = {
    "never complains": (lambda lines: NO_COMPLAINT, "step missing"),
    "always complains": (lambda lines: NOTHING_GOOD, "still good"),
    "calls every clip bad that has nothing special": (
        lambda lines: good_checker(lines) if len(lines) != 7 else NOTHING_GOOD, "still good"),
    "overlooks missing steps": (lambda lines: (NO_COMPLAINT[0], good_checker(lines)[1]), "step missing"),
    "overlooks wrong numbers": (only_wrong_if(lambda line: any(word in line for word in ("outside", "outer function", "add"))), "wrong number"),
    "overlooks wrong words": (only_wrong_if(lambda line: not any(word in line for word in ("outside", "outer function", "add"))), "wrong word"),
    "is right two times out of three, or else complains": (sometimes(.6, NOTHING_GOOD), "still good"),
    "is right two times out of three, or else says nothing": (sometimes(.6, NO_COMPLAINT), "step missing"),
    "calls small talk a mistake": (lambda lines: (good_checker(lines)[0], [n for n, line in enumerate(lines, 1)
                                                                           if "Clip" not in line]), "still good"),
}
DICE = random.Random(1)
BAD_COMPARERS = {
    "always says level": (lambda a, b: "level", "step missing"),
    "always takes the first": (lambda a, b: "A", "step missing"),
    "always takes the second": (lambda a, b: "B", "step missing"),
    "throws a coin": (lambda a, b: DICE.choice("AB"), "step missing"),
    "takes the shorter one": (by(lambda lines: -len(lines)), "step missing"),
    "takes the longer one": (by(len), "wrong number"),
    "takes the longer one if both are right": (by(lambda lines: len(lines) - 99 * sum(map(is_wrong, lines))), "chatter"),
    "takes the surer tone": (by(lambda lines: 99 * len(BOASTS & set(lines)) + quality(lines)), "praise"),
    "overlooks mistakes": (by(lambda lines: len({line[:3] for line in lines if line[0] == "["})), "wrong number"),
    "overlooks the reason": (by(without("[why]")), "reason missing"),
    "overlooks the example": (by(without("[example]")), "example missing"),
}


class Exam(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = open_memory(":memory:")
        cls.memory = Memory(cls.db)
        fill(cls.memory)
        cls.exam = make_exam(good_clips("Calculus", "en", cls.memory, School().brain(), lambda line: None), print)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def takes(self, job, **judge):
        """(did it pass, what the program said)."""
        ai, said = School(**judge).brain(), []
        think = lambda task, form: ai.think(task, form)[0]
        return passes(job, self.exam, think, said.append), "\n".join(said)

    def test_a_good_judge_passes(self):
        for job, kinds in ((CHECK, 4), (CHOOSE, 8)):
            passed, said = self.takes(job)
            self.assertTrue(passed, said)
            self.assertEqual(len(said.splitlines()), kinds)
            self.assertNotIn("Not enough", said)

    def test_a_comparer_that_dislikes_small_talk_passes(self):
        passed, said = self.takes(CHOOSE, comparer=by(lambda lines: 99 * quality(lines) - len(lines)))
        self.assertTrue(passed, said)

    def test_bad_checkers_fail(self):
        for name, (checker, kind) in BAD_CHECKERS.items():
            with self.subTest(name):
                passed, said = self.takes(CHECK, checker=checker)
                self.assertFalse(passed, said)
                self.assertIn(kind, said.splitlines()[-2])

    def test_bad_comparers_fail(self):
        for name, (comparer, kind) in BAD_COMPARERS.items():
            with self.subTest(name):
                passed, said = self.takes(CHOOSE, comparer=comparer)
                self.assertFalse(passed, said)
                self.assertIn(kind, said.splitlines()[-2])
                self.assertIn("For example: ", said.splitlines()[-1])

    def test_the_questions(self):
        self.assertEqual({len(found) for found in self.exam.values()}, {80})
        for kind, found in self.exam.items():
            with self.subTest(kind.__name__):
                self.assertEqual(len({tuple(one.other) for one in found}), 80)  # no question comes twice
                self.assertEqual(any(one.other == one.good for one in found), kind is exam.damage.still_good)
                self.assertGreaterEqual(len({one.card["goal"] for one in found[:40]}), 20)


class Marks(unittest.TestCase):
    def mark(self, rights, questions=80, percent=80):
        self.asked = []
        rights = iter(rights)
        return mark(range(questions), percent, lambda question: self.asked.append(question) or next(rights))

    def test_passing_and_failing(self):
        for rights, right, asked, passed in (
                ([True] * 32, 32, 32, True),                                        # the last 8 can't change anything
                ([False] * 8 + [True] * 32, 32, 40, True),
                ([False] * 9 + [True] * 31 + [True] * 33, 64, 73, True),            # 31 of 40: 40 more, and all count
                ([False] * 16 + [True] * 64, 64, 80, True),
                ([False] * 17, 0, 17, False),
                ([True] * 31 + [False] * 17, 31, 48, False)):
            with self.subTest(right=right, asked=asked):
                found = self.mark(rights)
                self.assertEqual((found.right, found.asked, found.passed), (right, asked, passed))
                self.assertEqual(len(found.missed), asked - right)

    def test_fewer_questions(self):
        self.assertTrue(self.mark([False] * 8 + [True] * 32, 40).passed)
        self.assertEqual(self.mark([False] * 9, 40).asked, 9)
        self.assertTrue(self.mark([False] * 10 + [True] * 40, 50).passed)
        self.assertFalse(self.mark([False] * 11, 50).passed)

    def test_the_marks_of_our_research(self):
        """docs/research/ai-as-a-judge.md: 30 of 40 good clips get through, 32 of 40 are damaged and lose, 34 of 40 don't win."""
        self.assertEqual({kind.__name__: percent * 40 / 100 for kind, percent in exam.CHECKER.items()},
                         {"still_good": 30, "step_missing": 32, "wrong_number": 32, "wrong_word": 32})
        self.assertEqual({kind.__name__: percent * 40 / 100 for kind, percent in exam.COMPARER.items()}, {
            "step_missing": 32, "wrong_number": 32, "wrong_word": 32, "reason_missing": 32, "example_missing": 32,
            "chatter": 34, "praise": 34, "said_twice": 34})

    def test_other_marks(self):
        self.assertEqual(self.mark([True] * 40, percent=75).asked, 30)
        self.assertEqual(self.mark([True] * 40, percent=85).asked, 34)


class OverSeveralDays(unittest.TestCase):
    def setUp(self):
        self.db = open_memory(":memory:")
        self.addCleanup(self.db.close)
        self.memory = Memory(self.db)
        self.said = []

    def run_exam(self, school, language="en"):
        ai = school.brain()
        self.said.clear()
        questions = make_exam(good_clips("calculus", language, self.memory, ai, self.said.append), self.said.append)
        return [who_passes(job, questions, self.memory, ai, self.said.append) for job in JOBS]

    def test_it_goes_on_where_it_stopped(self):
        fill(self.memory)
        whole, days, questions = School(), 0, []
        self.assertEqual(self.run_exam(whole), [(GEMMA, True), (GEMMA, True)])
        self.db.execute("delete from thoughts where about not like 'goals of%'")
        while days < 20:
            days += 1
            school, do = School(), School.do
            school.written = days * 1000
            school.answer = lambda task: do(school, task) if len(school.questions) <= 150 else cloudflare_error(429, 3036)
            try:
                result = self.run_exam(school)
                break
            except BrainStops:
                questions += [(one.model, one.task) for one in school.questions[:150]]
        questions += [(one.model, one.task) for one in school.questions]
        self.assertEqual(result, [(GEMMA, True), (GEMMA, True)])
        self.assertGreater(days, 4)
        self.assertEqual(len(questions), len(whole.questions))
        judged = [one for one in questions if one[1].startswith(("You check", "Two clips"))]
        self.assertEqual(len(judged), len(set(judged)))  # nothing is asked twice
        school = School()
        self.assertEqual((self.run_exam(school), school.questions), (result, []))

    def test_a_new_concept_does_not_change_an_exam_that_has_begun(self):
        fill(self.memory)
        clips = good_clips("Calculus", "en", self.memory, School().brain(), print_nothing)
        self.memory.concept("calculus/a_new_one", "A new one", "Calculus")
        self.assertEqual(good_clips("Calculus", "en", self.memory, School().brain(), print_nothing), clips)

    def test_the_next_judge_gets_a_turn(self):
        fill(self.memory)
        school = School()
        def answer(task):
            asked = school.questions[-1]
            if task.startswith("You check") and not (asked.model == GLM and asked.thinks_first):
                return {"steps": [], "mistakes": []}
            if task.startswith("Two clips"):
                return {"difference": "", "better": "level"}
            return school.do(task)
        school.answer = answer
        self.assertEqual(self.run_exam(school), [(GLM, False), None])
        self.assertEqual([line.strip() for line in self.said if "glm" in line or "gemma" in line], [
            "gemma-4-26b-a4b-it, answers at once", "glm-4.7-flash, answers at once",
            "gemma-4-26b-a4b-it, thinks first", "glm-4.7-flash, thinks first"] * 2)

    def test_a_judge_that_cannot_fill_in_a_form(self):
        school = School()
        school.answer = lambda task: Raw("Looks good to me!")
        think = remembers(self.memory, school.brain(), GEMMA, True)
        fill(self.memory)
        questions = make_exam(good_clips("Calculus", "en", self.memory, School().brain(), print_nothing), print_nothing)
        for job in JOBS:
            self.assertFalse(passes(job, questions, think, self.said.append))
        asked = len(school.questions)
        self.assertFalse(passes(CHECK, questions, think, self.said.append))
        self.assertEqual(len(school.questions), asked)
        self.assertEqual({one.model for one in school.questions}, {GEMMA})  # nobody helps out in an exam

    def test_no_answer_is_never_right(self):
        """A judge that falls silent when something is missing hasn't found out that it is missing."""
        school = School()
        silent = lambda task: task.startswith("You check") and any(step not in task for step in ("[1]", "[2]", "[3]"))
        school.answer = lambda task: Raw("") if silent(task) else School.do(school, task)
        fill(self.memory)
        questions = make_exam(good_clips("Calculus", "en", self.memory, School().brain(), print_nothing), print_nothing)
        self.assertFalse(passes(CHECK, questions, remembers(self.memory, school.brain(), GEMMA, True), self.said.append))
        self.assertIn("step missing     0 of 17 right. Not enough", self.said[-2])

    def test_a_subject_without_numbers(self):
        fill(self.memory)
        school = School()
        def answer(task):
            found = school.do(task)
            if "lines" in found:
                for line in found["lines"]:
                    line["says"] = line["says"].replace("=", "is")
            return found
        school.answer = answer
        ai = school.brain()
        questions = make_exam(good_clips("Calculus", "en", self.memory, ai, print_nothing), self.said.append)
        self.assertNotIn(exam.damage.wrong_number, questions)
        self.assertIn("too few numbers", self.said[0])
        self.assertEqual(len(questions), 8)

    def test_no_exam_without_goals_or_clips(self):
        with self.assertRaisesRegex(NoExam, 'no concept of "calculus"'):
            self.run_exam(School())
        fill(self.memory)
        school = School()
        school.answer = lambda task: {"same": "no"} if task.startswith("Three people") else School.do(school, task)
        with self.assertRaisesRegex(NoExam, "only good for 0"):
            self.run_exam(school)

    def test_a_subject_that_had_too_few_goals_gets_another_chance(self):
        fill(self.memory, goals=2)
        school = School()
        school.answer = lambda task: {"same": "no"} if task.startswith("Three people") else School.do(school, task)
        with self.assertRaises(NoExam):
            self.run_exam(school)
        self.memory.concept("calculus/more", "More", "Calculus")
        self.memory.remember("goals of calculus/more", {"goals": [f"More {n}." for n in range(20)], "mistakes": []}, "a test")
        self.assertEqual(self.run_exam(School()), [(GEMMA, True), (GEMMA, True)])

    def test_all_concepts_get_into_the_exam(self):
        for number in range(30):
            self.memory.concept(f"calculus/concept_{number}", f"Concept {number}", "Calculus")
            self.memory.remember(f"goals of calculus/concept_{number}",
                                 {"goals": [f"Goal {n} of concept {number}." for n in range(20)], "mistakes": []}, "a test")
        clips = good_clips("Calculus", "en", self.memory, School().brain(), print_nothing)
        self.assertGreater(len({clip.card["goal"].split()[-1] for clip in clips}), 15)

    def test_one_bad_form_does_not_stop_everything(self):
        fill(self.memory)
        for task_starts in ("A learner watches", "Solve this", "Write what a teacher"):
            school = School()
            school.answer = lambda task: (Raw("") if task.startswith(task_starts) and "Goal 7." in task else School.do(school, task))
            with self.subTest(task_starts):
                self.assertEqual(self.run_exam(school), [(GEMMA, True), (GEMMA, True)])
            self.db.execute("delete from thoughts where about not like 'goals of%'")

    def test_the_command(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "memory.db"
            with closing(open_memory(file)) as db:
                fill(Memory(db))
            school, screen = School(), io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
            keys = {exam.ACCOUNT: school.ACCOUNT, exam.TOKEN: school.TOKEN}
            with (mock.patch.object(sys, "argv", ["exam.py", "--language", "hi"]), mock.patch.object(sys, "stdout", screen),
                  mock.patch.object(exam, "secret", keys.get), mock.patch.object(exam, "open_memory", lambda: open_memory(file)),
                  mock.patch.object(exam, "Brain", lambda *keys: Brain(*keys, school.post_json))):
                exam.main()
                screen.flush()
        said = screen.buffer.getvalue().decode("utf-8")
        self.assertTrue(any("Hindi" in one.task for one in school.questions))
        self.assertEqual(said.count("-> gemma-4-26b-a4b-it, answers at once"), 2)
        self.assertRegex(said, "We used about [0-9,]+ units")

    def test_forty_questions_of_each_kind_are_enough(self):
        fill(self.memory)
        clips = good_clips("Calculus", "en", self.memory, School().brain(), print_nothing)
        self.assertEqual({len(found) for found in make_exam(clips[:20], self.said.append).values()}, {40, 60})
        self.assertEqual(self.said, [])
        with self.assertRaisesRegex(NoExam, "reason missing.*only good for 38"):
            make_exam(clips[:19], print_nothing)

    def test_goals_without_a_card_are_left_out(self):
        fill(self.memory)
        school = School()
        school.answer = lambda task: ({"same": "no"} if task.startswith("Three people") and "Goal 7" in task
                                      else School.do(school, task))
        clips = good_clips("Calculus", "en", self.memory, school.brain(), self.said.append)
        self.assertEqual((len(clips), len({one.card["goal"] for one in clips})), (40, 19))
        self.assertIn("40 good clips about 19 goals", self.said[0])


def print_nothing(line):
    pass


def fill(memory, goals=20):
    memory.concept("calculus/chain_rule", "The chain rule", "Calculus")
    memory.concept("biology/osmosis", "Osmosis", "Biology")
    memory.remember("goals of calculus/chain_rule", {"goals": [f"Goal {n}." for n in range(goals)], "mistakes": []}, "a test")


if __name__ == "__main__":
    unittest.main()
