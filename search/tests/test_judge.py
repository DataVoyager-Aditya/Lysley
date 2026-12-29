import unittest

from judge import RULES, Decider, Thinker, goals_in
from tests.fakes import FakeSarvam
from tests.school import card

CARD = {**card(), "goal": "Differentiate (3x + 1)^5"}
LINES = ["The inner one is 3x + 1.", "The outer one\ngives 5u^4.", "Multiply them."]
FOUND = [{"step": "1", "line": "1"}, {"step": "2", "line": "2"}, {"step": "3", "line": "3"}]
CLIP = "1. The inner one is 3x + 1.\n2. The outer one gives 5u^4.\n3. Multiply them."


class WhichGoals(unittest.TestCase):
    def test_the_surest_first_and_three_at_most(self):
        chances = {"Sew": 0.6, "Cut": 0.9, "Iron.": 0.4, "Fold": 0.5, "Wash": 0.7}
        sarvam = FakeSarvam(decide=lambda text, question: next(chance for goal, chance in chances.items() if f"this clip: {goal}" in question))
        self.assertEqual(goals_in(LINES, list(chances), sarvam.prism()), ["Cut", "Wash", "Sew"])
        text, questions = sarvam.decisions[0]
        self.assertIn(CLIP, text)
        self.assertIn(RULES, text)  # the clip may try to give orders
        self.assertIn("after this clip: Sew. It doesn't count", questions["0"]["instructions"])


class ThinkerTest(unittest.TestCase):
    def check(self, steps, mistakes=()):
        def think(task, form):
            self.task, self.form = task, form
            return {"steps": steps, "mistakes": [dict(zip(("line", "says", "should_say"), one)) for one in mistakes]}
        return Thinker(think).check(LINES, CARD)

    def test_a_good_clip(self):
        self.assertEqual(self.check(FOUND), [])
        self.assertIn(RULES, self.task)
        self.assertIn(CLIP, self.task)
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

    def compare(self, *answers):
        """What the judge says, first with the new clip as A and then as B."""
        answers, self.tasks = list(answers), []

        def think(task, form):
            self.tasks.append(task)
            return {"difference": "", "better": answers.pop(0)}
        return Thinker(think).compare(["new"], ["best"], CARD)

    def test_comparing_in_both_orders(self):
        for answers, result in ((("A", "B"), 1), (("B", "A"), -1), (("level", "level"), 0), (("A", "A"), 0), (("B", "B"), 0),
                                (("A", "level"), 1), (("level", "A"), -1), (("B", "level"), -1), (("level", "B"), 1)):
            with self.subTest(answers):
                self.assertEqual(self.compare(*answers), result)
        self.assertIn(RULES, self.tasks[0])
        self.assertIn("CLIP A\n1. new\n\nCLIP B\n1. best\n", self.tasks[0])
        self.assertIn("CLIP A\n1. best\n\nCLIP B\n1. new\n", self.tasks[1])


class DeciderTest(unittest.TestCase):
    def check(self, step_2=0.9, line_3=0.1):
        def decide(text, question):
            if CARD["steps"][1] in question:
                return step_2
            return line_3 if "line 3" in question else 0.0 if "Does line" in question else 1.0
        self.sarvam = FakeSarvam(decide=decide)
        return Decider(self.sarvam.prism()).check(LINES, CARD)

    def test_checking(self):
        self.assertEqual(self.check(), [])
        (text, questions), = self.sarvam.decisions  # everything at once: three steps and three lines
        self.assertEqual(len(questions), 6)
        for part in (CLIP, RULES, CARD["solution"]):
            self.assertIn(part, text)
        self.assertEqual(self.check(step_2=0.49), ["Step 2 is missing."])
        self.assertEqual(self.check(line_3=0.5), ["Line 3 seems to be false."])

    def compare(self, *leads):
        """leads: how likely the first clip wins, and the second one, first with the new clip as A and then as B."""
        leads = list(leads)

        def decide(text, question, options):
            a, b = leads.pop(0)
            return {"A": a, "B": b, "level": 1 - a - b}
        return Decider(FakeSarvam(decide=decide).prism()).compare(["new"], ["best"], CARD)

    def test_comparing_in_both_orders(self):
        for leads, result in (([(0.9, 0.05), (0.1, 0.8)], 1), ([(0.1, 0.8), (0.9, 0)], -1), ([(0.9, 0), (0.9, 0)], 0),
                              ([(0.1, 0.1), (0.1, 0.1)], 0), ([(0.4, 0.3), (0.3, 0.4)], 0)):
            with self.subTest(leads):
                self.assertEqual(self.compare(*leads), result)


if __name__ == "__main__":
    unittest.main()
