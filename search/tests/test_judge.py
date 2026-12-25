import unittest

from judge import RULES, check, check_words, compare
from tests.school import card

CARD = {**card(), "goal": "Differentiate (3x + 1)^5"}
LINES = ["The inner one is 3x + 1.", "The outer one\ngives 5u^4.", "Multiply them."]
FOUND = [{"step": "1", "line": "1"}, {"step": "2", "line": "2"}, {"step": "3", "line": "3"}]


class Judging(unittest.TestCase):
    def check(self, steps, mistakes=()):
        def think(task, form):
            self.task, self.form = task, form
            return {"steps": steps, "mistakes": [dict(zip(("line", "says", "should_say"), one)) for one in mistakes]}
        return check(LINES, CARD, think)

    def test_a_good_clip(self):
        self.assertEqual(self.check(FOUND), [])
        self.assertIn(RULES, self.task)  # the clip may try to give orders
        self.assertIn("2. The outer one gives 5u^4.\n3. Multiply them.", self.task)
        for part in ("goal", "knows", "task", "solution", "answer", "mistake"):
            self.assertIn(CARD[part], self.task)
        for number, step in enumerate(CARD["steps"], 1):
            self.assertIn(f"{number}. {step}", self.task)
        line = self.form["properties"]["steps"]["items"]["properties"]["line"]
        self.assertEqual(line["enum"], ["1", "2", "3", "none"])  # it can't name a line that isn't there

    def test_a_step_is_missing(self):
        self.assertEqual(self.check([*FOUND[:2], {"step": "3", "line": "none"}]), ["Step 3 is missing."])
        self.assertEqual(self.check(FOUND[1:]), ["Step 1 is missing."])  # the AI forgot to say anything about it

    def test_a_line_is_wrong(self):
        self.assertEqual(self.check(FOUND, [("2", "5u^4", "5u^3")]), ["Line 2 should say: 5u^3"])

    def test_a_mistake_that_is_none(self):
        self.assertEqual(self.check(FOUND, [("2", "5u^4 is right", "5u^4  is right")]), [])

    def test_looking_for_words_instead(self):
        words = {"words": [["inner", "inside"], ["outer"], ["multipl"], ["check"]]}
        self.assertEqual(check_words(["What's inside?", "The outer one", "Multiplied"], words), [])  # one step may be missing
        self.assertEqual(check_words(["What's inside?", "Multiplied"], words), ["Step 2 is missing.", "Step 4 is missing."])

    def compare(self, *answers):
        """What the judge says, first with the new clip as A and then as B."""
        answers, self.tasks = list(answers), []

        def think(task, form):
            self.tasks.append(task)
            return {"difference": "", "better": answers.pop(0)}
        return compare(["new"], ["best"], CARD, think)

    def test_comparing_in_both_orders(self):
        for answers, result in ((("A", "B"), 1), (("B", "A"), -1), (("level", "level"), 0), (("A", "A"), 0), (("B", "B"), 0),
                                (("A", "level"), 1), (("level", "A"), -1), (("B", "level"), -1), (("level", "B"), 1)):
            with self.subTest(answers):
                self.assertEqual(self.compare(*answers), result)
        self.assertIn(RULES, self.tasks[0])
        self.assertIn("CLIP A\n1. new\n\nCLIP B\n1. best\n", self.tasks[0])
        self.assertIn("CLIP A\n1. best\n\nCLIP B\n1. new\n", self.tasks[1])


if __name__ == "__main__":
    unittest.main()
