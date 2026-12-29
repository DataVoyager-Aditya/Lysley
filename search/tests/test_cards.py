import random
import unittest

from brain import MODELS, SECOND_OPINION
from cards import LETTERS, NONE_OF_THEM, card_for, levels_of, questions_for, titles_of, wrong_card, wrong_questions
from memory import Memory, open_memory
from sarvam import SarvamError
from tests.fakes import FakeSarvam, in_turn, sarvam_error
from tests.school import card

GOAL = ("Differentiate (3x + 1)^5", "The chain rule", "Calculus")


def found(text, *mistakes, serious="yes"):
    """What GLM says about a card: its mistakes, and the corrected card."""
    return {"mistakes": [{"wrong": one, "right": "The other way round", "serious": serious} for one in mistakes], "corrected": text}


class CardTest(unittest.TestCase):
    def setUp(self):
        self.db = open_memory(":memory:")
        self.addCleanup(self.db.close)
        self.memory = Memory(self.db)


class Cards(CardTest):
    def card(self, *answers):
        self.ai = FakeSarvam(in_turn(*answers))
        return card_for(*GOAL, self.memory, self.ai.brain())

    def test_a_card_is_written_once(self):
        self.assertEqual(self.card(card(), found(card())), {**card(), "goal": GOAL[0]})
        self.assertEqual(self.card(), {**card(), "goal": GOAL[0]})

    def test_somebody_else_corrects_it(self):
        better = card(answer="The right one")
        self.assertEqual(self.card(card(), found(better, "The answer"), found(better))["answer"], "The right one")
        written, first, second = self.ai.questions
        self.assertNotEqual(written.model, first.model)
        self.assertEqual((first.model, second.model), (SECOND_OPINION[0],) * 2)
        self.assertIn("15(3x + 1)^4", first.task)
        self.assertIn("The right one", second.task)  # the correction could have a mistake as well
        self.assertEqual(self.card()["answer"], "The right one")

    def test_the_shape_of_a_card(self):
        for steps in (list("abc"), list("abcdef")):
            self.assertIsNone(wrong_card(card(steps=steps)))
        self.assertIsNone(wrong_card(card(answer="∞")))
        for wrong, remark in ((card(steps=["One", "Two"]), "2 steps"), (card(steps=list("abcdefg")), "7 steps"),
                              (card(steps=["Add.", "Multiply.", "add"]), "the same"), (card(steps=["a", "b", " "]), "empty"),
                              (card(answer=" "), "empty"), (card(knows=""), "empty")):
            self.assertIn(remark, wrong_card(wrong))
        self.assertEqual(self.card(card(steps=[]), card(), found(card()))["steps"], card()["steps"])

    def test_a_card_that_never_gets_right_is_not_remembered(self):
        with self.assertRaises(SarvamError):
            self.card_again(*[card(steps=[])] * 3)
        with self.assertRaises(SarvamError):
            self.card_again(card(), *[found(card(steps=[]), "A step")] * 3)
        self.assertEqual(self.card(card(), found(card()))["steps"], card()["steps"])

    def card_again(self, *answers):
        self.memory.forget(f"the card for {GOAL[1]} ({GOAL[2]}): {GOAL[0]}")
        return self.card(*answers)


CARD = {**card(), "goal": GOAL[0]}


def question(number, **changed):
    return {"question": f"Differentiate (x + {number})^2", "solution": "Work it out.", "answer": f"2(x + {number})",
            "wrong": [f"x + {number}", f"2x + {number}", "2"], **changed}


def four(*numbers):
    return {"questions": [question(number) for number in numbers or (1, 2, 3, 4)]}


def shown(number, **changed):
    """The same question as the learner sees it."""
    one = question(number, **changed)
    choices = [one["answer"], *one["wrong"]]
    random.Random(one["question"]).shuffle(choices)
    return {"question": one["question"], "choices": choices, "right": choices.index(one["answer"]), "solution": one["solution"]}


def chooses(*answers, given_away=()):
    """An AI that chooses an answer for each of four questions. None is the right one."""
    return {str(number): {"right": LETTERS[[*shown(number)["choices"], NONE_OF_THEM].index(answer or f"2(x + {number})")],
                          "given_away": "yes" if number in given_away else "no"} for number, answer in enumerate(answers, 1)}


ALL_RIGHT = chooses(None, None, None, None)


class MoreAboutTheCard(CardTest):
    def ask(self, *answers):
        self.ai = FakeSarvam(in_turn(*answers))
        return questions_for(CARD, "Calculus", self.memory, self.ai.brain())

    def levels(self, goals, *answers):
        self.ai = FakeSarvam(in_turn(*answers))
        return levels_of("The chain rule", "Calculus", goals, self.memory, self.ai.brain())

    def test_the_level_of_each_goal(self):
        levels = {"Do it": "school", "Prove it": "college"}
        self.assertEqual(self.levels(["Do it", "Prove it"], {"1": "school", "2": "college"}), levels)
        self.assertIn("1. Do it\n2. Prove it", self.ai.questions[0].task)
        self.assertEqual(self.levels(["Prove it", "Do it"]), levels)  # remembered, whatever the order
        self.assertEqual(self.levels(["Do it", "A new one"], {"1": "school", "2": "graduate"})["A new one"], "graduate")

    def titles(self, goals, *answers):
        self.ai = FakeSarvam(in_turn(*answers))
        return titles_of("The chain rule", "Calculus", goals, self.memory, self.ai.brain())

    def test_a_short_title_for_each_goal(self):
        titles = {"Do it with two functions": "Two functions", "Prove it": "The proof"}
        self.assertEqual(self.titles(list(titles), {"1": "Two functions", "2": " The proof "}), titles)
        self.assertEqual(self.titles(["Prove it"]), {"Prove it": "The proof"})  # remembered
        long, same = {"1": "How to do it with two or three functions"}, {"1": "Same", "2": "same"}
        self.assertEqual(self.titles(["New"], long, {"1": "Short"}), {"New": "Short"})
        self.assertIn("Title 1 has 9 words", self.ai.questions[1].task)
        with self.assertRaises(SarvamError):
            self.titles(["A", "B"], same, same, same, same)

    def test_two_questions_for_the_learner(self):
        self.assertEqual(self.ask(four(), ALL_RIGHT), [shown(1), shown(2)])
        written, answered = self.ai.questions
        self.assertIn(CARD["task"], written.task)
        self.assertIn("Write 4 questions", written.task)
        self.assertEqual((written.model, answered.model), SECOND_OPINION)
        for number in (1, 4):
            self.assertIn(f"{number}. Differentiate (x + {number})^2\n", answered.task)
            for letter, choice in zip(LETTERS, [*shown(number)["choices"], NONE_OF_THEM]):
                self.assertIn(f"\n  {letter}. {choice}", answered.task)
        self.assertNotIn("Work it out", answered.task)  # nobody tells it which answer we think is right
        self.assertEqual(self.ask(), [shown(1), shown(2)])

    def test_nobody_answers_the_own_questions(self):
        busy = [sarvam_error(503)] * 4
        self.assertEqual(len(self.ask(*busy, four(), ALL_RIGHT)), 2)
        self.assertEqual([one.model for one in self.ai.questions[-2:]], list(MODELS))

    def test_the_right_answer_is_not_always_at_the_same_place(self):
        self.assertGreater(len({shown(number)["right"] for number in range(20)}), 3)

    def test_only_questions_with_a_sure_answer(self):
        for said, good in ((chooses("2", None, None, None), [2, 3]), (chooses(None, NONE_OF_THEM, "2", None), [1, 4]), (chooses(None, None, None, None, given_away=[1]), [2, 3]),
                           (chooses("2", "2", None, NONE_OF_THEM), [3]), (chooses(*["2"] * 4), [])):
            with self.subTest(good):
                self.setUp()
                self.assertEqual(self.ask(four(), said), [shown(number) for number in good])
                self.assertEqual(self.ask(), [shown(number) for number in good])  # and we don't try again in every run

    def test_more_than_we_asked_for_is_left_out(self):
        self.assertEqual(self.ask({"questions": [question(1, wrong=[*question(1)["wrong"], "0"]), *four(2, 3, 4, 4)["questions"]]}, ALL_RIGHT), [shown(1), shown(2)])

    def test_questions_with_a_wrong_shape_are_not_remembered(self):
        with self.assertRaises(SarvamError):
            self.ask(*[four(1, 2, 3)] * 3)
        self.assertIn("There are 3 questions. We need 4.", self.ai.questions[1].task)
        self.assertEqual(self.ask(four(), ALL_RIGHT), [shown(1), shown(2)])

    def test_the_shape_of_the_questions(self):
        self.assertIsNone(wrong_questions(four()["questions"], "Differentiate (x - 1)^2"))  # only the sign is different
        self.assertIsNone(wrong_questions(four(1, 2, 3, 4, 4)["questions"], ""))  # we only take the first four
        code = question(5, answer="[2, 3, 4]", wrong=["[[2, 3, 4]]", "2 3 4", "2, 3, 4"])  # this really happened: only the brackets are different
        self.assertIsNone(wrong_questions([code, *four(1, 2, 3)["questions"]], ""))
        for wrong, remark in ((question(1), "the same"), (question(9), "the same"), (question(2, answer=" "), "empty"), (question(2, wrong=["1", "3"]), "needs 3 wrong"),
                              (question(2, wrong=["1", "3", "3."]), "different"), (question(2, wrong=["2(x + 2)", "3", "4"]), "different")):
            with self.subTest(remark):
                self.assertIn(remark, wrong_questions([wrong, *four(1, 3, 4)["questions"]], "Differentiate (x + 9)^2"))


if __name__ == "__main__":
    unittest.main()
