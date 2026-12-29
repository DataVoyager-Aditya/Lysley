import unittest

import damage
from damage import CHATTER, PRAISE, Clip, questions, wrong_clip, write_clip
from memory import Memory, open_memory
from tests.fakes import FakeSarvam, in_turn
from tests.school import card, clip

CARD = {**card(), "goal": "Differentiate (3x + 1)^5"}
MANY = 99


def a_clip(*lines, slips=(), language="en", name="a"):
    return Clip(name, language, CARD, list(lines) or [(one["part"], one["says"]) for one in clip()["lines"]], list(slips))


def changed(**parts):
    return {**clip(), **parts}


class Writing(unittest.TestCase):
    def setUp(self):
        self.db = open_memory(":memory:")
        self.addCleanup(self.db.close)
        self.memory = Memory(self.db)

    def write(self, *answers, number=1, language="hi"):
        self.ai = FakeSarvam(in_turn(*answers))
        return write_clip(CARD, number, language, self.memory, self.ai.brain())

    def test_a_clip_is_written_once(self):
        first = self.write(clip())
        self.assertEqual((first.card, first.language, len(first.lines), len(first.slips)), (CARD, "hi", 7, 3))
        for part in ("1. " + CARD["steps"][0], "3. " + CARD["steps"][2], CARD["goal"], "Hindi"):
            self.assertIn(part, self.ai.questions[0].task)
        self.assertEqual(self.write(), first)
        self.assertNotEqual(self.write(clip("2"), number=2), first)
        self.assertNotEqual(self.write(clip("3"), language="en"), first)

    def test_what_our_code_cannot_use(self):
        lines, slips = clip()["lines"], clip()["slips"]
        self.assertIsNone(wrong_clip(clip(), CARD))
        for wrong, remark in (
                (changed(lines=[line for line in lines if line["part"] != "step 2"]), 'no line for "step 2"'),
                (changed(lines=[line for line in lines if line["part"] != "reason"]), 'no line for the "reason"'),
                (changed(lines=[line for line in lines if line["part"] != "example"]), 'no line for the "example"'),
                (changed(lines=[{**line, "says": " "} if line["part"] == "step 2" else line for line in lines]), '"step 2"'),
                (changed(slips=slips[:2]), "Three slips"),
                (changed(slips=[*slips, {"right": "not there", "wrong": "x"}]), "exactly once"),
                (changed(slips=[*slips, {"right": "Clip 1", "wrong": "x"}]), "exactly once"),
                (changed(slips=[*slips, {"right": " ", "wrong": "x"}]), "exactly once"),
                (changed(slips=[*slips, {"right": "a small change", "wrong": "x"}]), "in a line of a step"),
                (changed(slips=[*slips, {"right": "it sits", "wrong": "It sits!"}]), "changes nothing"),
                (changed(slips=[*slips, {"right": "it sits", "wrong": " "}]), "changes nothing")):
            with self.subTest(remark):
                self.assertIn(remark, wrong_clip(wrong, CARD))
        self.assertIsNone(wrong_clip(changed(slips=[*slips, {"right": "y' = 5u", "wrong": "y = 5u"}]), CARD))

    def test_the_ai_may_correct_a_clip(self):
        self.assertEqual(len(self.write(changed(slips=[]), clip()).slips), 3)

    def test_after_three_tries(self):
        bad_slip = changed(slips=[*clip()["slips"], {"right": "not there", "wrong": "x"}])
        self.assertEqual(len(self.write(*[bad_slip] * 3).slips), 3)  # the good slips are still good
        no_step = changed(lines=[line for line in clip()["lines"] if line["part"] != "step 2"])
        self.assertIsNone(self.write(*[no_step] * 3, number=2))


class Damaging(unittest.TestCase):
    def of(self, kind, *clips):
        return questions(kind, clips or [a_clip(slips=[("sits inside", "sits outside")])], MANY)

    def parts(self, lines):
        parts = {one["says"]: one["part"] for one in clip()["lines"]}
        return [parts.get(line, line) for line in lines]

    def test_a_step_is_missing(self):
        found = self.of(damage.step_missing)
        self.assertEqual(sorted(self.parts(one.other) for one in found), [
            ["other", "step 1", "step 1", "step 2"], ["other", "step 1", "step 1", "step 3"], ["other", "step 2", "step 3"]])
        for one in found:  # the reason or the example could give the step away
            self.assertEqual(self.parts(one.good), ["other", "step 1", "step 1", "step 2", "step 3"])

    def test_the_reason_or_the_example_is_missing(self):
        for kind, part, other in ((damage.reason_missing, "reason", "example"), (damage.example_missing, "example", "reason")):
            for one in self.of(kind):
                self.assertEqual([line for line in self.parts(one.good) if line != part], self.parts(one.other))
                self.assertIn(part, self.parts(one.good))
            self.assertEqual(sorted(other in self.parts(one.good) for one in self.of(kind)), [False, True])
            self.assertEqual(self.of(kind, a_clip(("step 1", "One."), ("step 2", "Two."))), [])

    def test_a_wrong_number(self):
        for says, *wrong in (("y = 5u^4", "y = 6u^4", "y = 4u^4"), ("y' = -9x", "y' = -8x"), ("y = 15 and 2 = x", "y = 25 and 2 = x"),
                             ("y ≈ 0.5", "y ≈ 1.5"), ("6 CO2 → C6H12O6", "6 CO2 → C7H12O6", "6 CO2 → C5H12O6"),
                             ("y = ५x", "y = ६x", "y = ४x"), ("dy/dx = cos(3x) · 3", "dy/dx = cos(4x) · 3", "dy/dx = cos(2x) · 3")):
            with self.subTest(says):
                found = [one for name in range(20)
                         for one in self.of(damage.wrong_number, a_clip(("other", "Hello."), ("step 1", says), name=str(name)))]
                self.assertEqual({tuple(one.good) for one in found}, {("Hello.", says)})
                self.assertEqual({tuple(one.other) for one in found}, {("Hello.", line) for line in wrong})
        for part, says in (("step 1", "Now comes step 2"), ("step 1", "y = u, and this is step 2"), ("step 1", "y = x²"),
                           ("example", "y = 2"), ("other", "y = 2")):
            self.assertEqual(self.of(damage.wrong_number, a_clip((part, says))), [])
        self.assertEqual(len(self.of(damage.wrong_number, a_clip(("step 1", "y = 2, so x = 3")))), 2)

    def test_a_wrong_word(self):
        one, = self.of(damage.wrong_word)
        self.assertEqual([(a, b) for a, b in zip(one.good, one.other) if a != b],
                         [("[1] Clip 1: it sits inside.", "[1] Clip 1: it sits outside.")])

    def test_lines_that_teach_nothing(self):
        for language in ("en", "hi"):
            for kind, lines, how_many in ((damage.chatter, CHATTER, 2), (damage.praise, PRAISE, 3)):
                for one in self.of(kind, a_clip(language=language)):
                    added = [line for line in one.other if line not in one.good]
                    self.assertEqual([line for line in one.other if line in one.good], one.good)
                    self.assertEqual(len(added), how_many)
                    self.assertLessEqual(set(added), set(lines[language]))

    def test_lines_that_are_said_twice(self):
        for one in self.of(damage.said_twice):
            self.assertEqual(list(dict.fromkeys(one.other)), one.good)
            self.assertEqual(len(one.other), len(one.good) + 3)

    def test_clips_that_are_still_good(self):
        small_talk, untouched, only_steps = sorted(self.of(damage.still_good), key=lambda one: -len(one.other))
        self.assertEqual(len(small_talk.other), 9)
        self.assertEqual(untouched.other, untouched.good)
        self.assertEqual(self.parts(only_steps.other), ["other", "step 1", "step 1", "step 2", "step 3"])

    def test_the_questions_are_different_and_always_the_same_ones(self):
        clips = [a_clip(name=str(number)) for number in range(5)]
        found = self.of(damage.step_missing, *clips)
        self.assertEqual(len(found), 15)
        self.assertEqual(found, self.of(damage.step_missing, *clips))
        self.assertGreater(len({one.what for one in found[:5]}), 1)  # not always the first step
        self.assertEqual(questions(damage.step_missing, clips, 7), found[:7])
        self.assertEqual(questions(damage.step_missing, [], 7), [])

    def test_clips_that_can_be_damaged_in_more_ways_than_others(self):
        one, two = a_clip(name="one", slips=[("sits inside", "sits outside")]), a_clip(name="two", slips=[
            ("sits inside", "sits outside"), ("multiply both", "add both"), ("the inner function", "the outer function")])
        self.assertEqual(len(self.of(damage.wrong_word, one, two)), 4)
        self.assertEqual(len(self.of(damage.wrong_word, two, one)), 4)

    def test_a_long_clip_gets_more_small_talk(self):
        long = a_clip(*[("step 1", f"Line {number}.") for number in range(15)])
        for one in self.of(damage.chatter, long):
            self.assertEqual(len(one.other), 20)
        for one in self.of(damage.said_twice, long):
            self.assertEqual(len(one.other), 20)


if __name__ == "__main__":
    unittest.main()
