import json
import unittest
from unittest import mock

from brain import MODELS, BrainError
from cards import card_for, cards_of, levels_of, questions_for, too_few_sayings, words_for, wrong_card, wrong_questions, wrong_step_words
from memory import Memory, open_memory
from tests.fakes import FakeAI, Raw, cloudflare_error, in_turn
from tests.school import card
from understand import Concept

GOAL = ("Differentiate (3x + 1)^5", "The chain rule", "Calculus")
YES, NO = {"same": "yes"}, {"same": "no"}
ANSWER = {"answer": "15(1 + 3x)^4"}


class Cards(unittest.TestCase):
    def setUp(self):
        self.db = open_memory(":memory:")
        self.addCleanup(self.db.close)
        self.memory = Memory(self.db)

    def card(self, *answers):
        self.ai = FakeAI(in_turn(*answers))
        return card_for(*GOAL, self.memory, self.ai.brain())

    def test_a_card_is_written_once(self):
        self.assertEqual(self.card(card(), ANSWER, ANSWER, YES), {**card(), "goal": GOAL[0]})
        self.assertEqual(self.card(), {**card(), "goal": GOAL[0]})

    def test_both_models_solve_the_task_without_seeing_the_card(self):
        self.card(card(), {"answer": "one"}, {"answer": "two"}, YES)
        written, first, second, same = self.ai.questions
        self.assertEqual([first.model, second.model], list(MODELS))
        for solved in (first, second):
            self.assertIn(card()["task"], solved.task)
            self.assertNotIn("15(3x + 1)^4", solved.task)
        for answer in ("15(3x + 1)^4", "one", "two"):
            self.assertIn(answer, same.task)

    def test_a_task_with_different_answers_gets_replaced(self):
        better = card(task="An easier one")
        self.assertEqual(self.card(card(), ANSWER, ANSWER, NO, better, ANSWER, ANSWER, YES)["task"], "An easier one")
        self.assertIn(card()["task"], self.ai.questions[4].task)

    def test_no_card_is_better_than_a_wrong_one(self):
        self.assertIsNone(self.card(*[card(), ANSWER, ANSWER, NO] * 3))
        self.assertIsNone(self.card())  # and we don't try again in every run

    def test_the_shape_of_a_card(self):
        for steps in (list("abc"), list("abcdef")):
            self.assertIsNone(wrong_card(card(steps=steps)))
        self.assertIsNone(wrong_card(card(answer="∞")))
        for wrong, remark in ((card(steps=["One", "Two"]), "2 steps"), (card(steps=list("abcdefg")), "7 steps"),
                              (card(steps=["Add.", "Multiply.", "add"]), "the same"), (card(steps=["a", "b", " "]), "empty"),
                              (card(answer=" "), "empty"), (card(knows=""), "empty")):
            self.assertIn(remark, wrong_card(wrong))
        self.assertEqual(self.card(card(steps=[]), card(), ANSWER, ANSWER, YES)["steps"], card()["steps"])
        with self.assertRaises(BrainError):  # nobody could try a task, so we ask again in the next run
            self.card_again(*[card(steps=[])] * 9)
        self.assertNotIn("not everybody who solved it", self.ai.questions[-1].task)
        self.assertEqual(self.card(card(), ANSWER, ANSWER, YES)["steps"], card()["steps"])

    def card_again(self, *answers):
        self.memory.forget(f"the card for {GOAL[1]} ({GOAL[2]}): {GOAL[0]}")
        return self.card(*answers)


SAYINGS = {"1": ["The inner function is u.", "So what's inside?", "Inside: u"], "2": ["Differentiate the outer one.", "Do the outside.", "Outside: 5u^4"],
           "3": ["Multiply the two.", "Now times each other.", "dy/du times du/dx"]}
WORDS = {"1": ["inner", "inside"], "2": ["outer", "outside"], "3": ["multipl", "times"]}
CARD = {**card(), "goal": GOAL[0]}


def question(number, **changed):
    return {"question": f"Differentiate (x + {number})^2", "solution": "Work it out.", "answer": f"2(x + {number})", **changed}


def two(first, second):
    return {"questions": [question(first), question(second)]}


class MoreAboutTheCard(unittest.TestCase):
    def setUp(self):
        self.db = open_memory(":memory:")
        self.addCleanup(self.db.close)
        self.memory = Memory(self.db)

    def ask(self, what, *answers, subject="Calculus", language="en"):
        self.ai = FakeAI(in_turn(*answers))
        return what(CARD, subject, language, self.memory, self.ai.brain())

    def levels(self, goals, *answers):
        self.ai = FakeAI(in_turn(*answers))
        return levels_of("The chain rule", "Calculus", goals, self.memory, self.ai.brain())

    def test_the_level_of_each_goal(self):
        found = {"Do it": "school", "Prove it": "college"}
        self.assertEqual(self.levels(["Do it", "Prove it"], {"1": "school", "2": "college"}), found)
        self.assertIn("1. Do it\n2. Prove it", self.ai.questions[0].task)
        self.assertEqual(self.levels(["Prove it", "Do it"]), found)  # remembered, whatever the order
        self.assertEqual(self.levels(["Do it", "A new one"], {"1": "school", "2": "graduate"})["A new one"], "graduate")

    def test_words_are_tried_on_lines_that_were_written_before(self):
        wrong = {**WORDS, "1": ["inner"], "2": ["outer", "outside", "u"]}
        self.assertEqual(self.ask(words_for, SAYINGS, wrong, WORDS), [WORDS[step] for step in "123"])
        lines, first, second = [one.task for one in self.ai.questions]
        for task in (lines, first):
            self.assertIn("1. Name the inner function\n2. Differentiate the outer one", task)
        self.assertNotIn("So what's inside?", first)  # or the words would only fit these lines
        self.assertIn('Step 1 has no word for this line: "So what\'s inside?"', second)
        self.assertEqual(self.ask(words_for), [WORDS[step] for step in "123"])  # remembered

    def test_useless_words_are_not_remembered(self):
        general = {"1": ["inner", "the", "="], "2": ["outer", "the"], "3": ["multipl", "times", "the"]}
        lines = {"1": ["the inner one"] * 3, "2": ["the outer one"] * 3, "3": ["multiply the two"] * 3}
        self.assertEqual(self.ask(words_for, lines, *[general] * 3), [["inner"], ["outer"], ["multipl", "times"]])
        self.memory.forget(f"words of the steps in en for: {CARD['goal']} {CARD['task']}")
        for useless in ({**general, "2": ["the"]}, {**general, "2": []}):  # every clip or no clip would have this step
            with self.assertRaises(BrainError):
                self.ask(words_for, *[useless] * 3)
        self.assertEqual(self.ask(words_for, {"1": ["inner"], "2": ["outer"], "3": ["multipl"]}), [["inner"], ["outer"], ["multipl"]])

    def test_too_few_lines_are_asked_for_again(self):
        self.ask(words_for, {**SAYINGS, "2": ["Only one."]}, SAYINGS, WORDS)
        self.assertIn("These steps need 3 lines each: 2.", self.ai.questions[1].task)

    def test_hindi_needs_words_in_hindi_letters(self):
        lines = {"1": ["andar wala"] * 3, "2": ["bahar wala"] * 3, "3": ["guna karo"] * 3}
        english, hindi = {"1": ["andar"], "2": ["bahar"], "3": ["guna"]}, {"1": ["andar", "अंदर"], "2": ["bahar", "बाहर"], "3": ["guna", "गुणा"]}
        self.assertEqual(self.ask(words_for, lines, english, hindi, language="hi"), list(hindi.values()))
        self.assertIn("Step 2 has no words in Hindi letters.", self.ai.questions[-1].task)
        self.assertNotIn("in English letters.", self.ai.questions[-1].task.split("Please correct")[1])
        self.memory.forget(f"words of the steps in hi for: {CARD['goal']} {CARD['task']}")
        with self.assertRaisesRegex(BrainError, "in the letters of Hindi"):
            self.ask(words_for, *[english] * 3, language="hi")

    def test_every_language_has_its_own_words(self):
        self.ask(words_for, SAYINGS, WORDS)
        hindi = {"1": ["अंदर", "andar"], "2": ["बाहर", "outer"], "3": ["गुणा", "multipl"]}
        lines = {"1": ["अंदर वाला फलन", "अन्दर नहीं, andar", "अंदर"], "2": ["बाहर वाला", "बाहर", "बाहर का"], "3": ["गुणा करो", "गुणा", "गुणा करके"]}
        self.assertEqual(self.ask(words_for, lines, hindi, language="hi"), list(hindi.values()))
        for asked in self.ai.questions:
            self.assertIn("in Hindi letters and in English letters", asked.task)

    def test_what_is_wrong_with_the_lines_and_the_words(self):
        self.assertIsNone(too_few_sayings(SAYINGS))
        self.assertIn("3 lines each: 2.", too_few_sayings({**SAYINGS, "2": ["One.", " ", "Two."]}))
        self.assertIsNone(wrong_step_words(WORDS, SAYINGS))
        self.assertIn("Step 3 has no word", wrong_step_words({**WORDS, "3": ["?!"]}, SAYINGS))  # signs alone find nothing

    def test_a_word_may_be_in_two_steps_but_not_in_most_of_them(self):
        lines = {"1": ["the inner function"], "2": ["the outer function"], "3": ["multiply them"], "4": ["check the result"]}
        words = {"1": ["inner", "function"], "2": ["outer", "function"], "3": ["multipl"], "4": ["check"]}
        self.assertIsNone(wrong_step_words(words, lines))
        remark = wrong_step_words({**words, "3": ["multipl", "the"]}, lines)
        self.assertIn('"the" doesn\'t show that step 3 is there. It is also in lines of most other steps.', remark)

    def test_no_word_has_to_find_a_line_that_is_only_a_formula(self):
        for formula in ("y = 16x - 31", "3 sin^2 x cos x", "(uv)' = u'v + uv'", "15(3x + 1)^4.", "2x/(x²+1)।"):
            self.assertIsNone(wrong_step_words({"1": ["slope"]}, {"1": ["The slope is 16.", formula]}), formula)
        for line in ("Slope = 16.", "ढलान = 16।"):
            self.assertIn("Step 1 has no word", wrong_step_words({"1": ["point"]}, {"1": [line]}))

    def test_the_cards_of_a_whole_concept(self):
        concept = Concept("calculus/chain_rule", "The chain rule", "Calculus", "hi", ["Do it", "Prove it", "Use it"], [], [], [], [])
        remarks, levels = [], {"1": "school", "2": "college", "3": "graduate"}
        card = {part: CARD[part] for part in ("knows", "steps", "task", "solution", "answer", "mistake")}

        def answer(task):
            if "<goal>Prove it</goal>" in task:
                return cloudflare_error(400, 5006, "too long")
            return levels if "At which level" in task else ANSWER if task.startswith("Solve") else YES if task.startswith("Three") else card
        with mock.patch("cards.words_for", lambda card, subject, language, *_: [[card["goal"], subject, language]]):
            found = cards_of(concept, self.memory, FakeAI(answer).brain(), remarks.append)
        self.assertEqual(found["Do it"], {**card, "goal": "Do it", "level": "school", "words": [["Do it", "Calculus", "hi"]]})
        self.assertIsNone(found["Prove it"])  # one bad goal doesn't block the others
        self.assertEqual(found["Use it"]["level"], "graduate")
        self.assertEqual(list(found), concept.goals)
        self.assertEqual(sum("Goal 2 has to wait" in remark for remark in remarks), 1, remarks)

        self.memory.forget("levels of calculus/chain_rule")
        levels["1"] = "College"  # not one of the choices
        with mock.patch("cards.words_for", lambda *_: []):
            again = cards_of(concept, self.memory, FakeAI(lambda task: Raw(json.dumps(levels)) if "At which level" in task else answer(task)).brain(), remarks.append)
        self.assertEqual((again["Do it"]["level"], again["Do it"]["task"]), ("", card["task"]))  # the cards are good without it

    def test_one_strange_answer_is_asked_again_in_the_same_run(self):
        concept, strange = Concept("calculus/chain_rule", "The chain rule", "Calculus", "en", ["Do it", "Use it"], [], [], [], []), [1]
        found = mock.Mock(side_effect=lambda goal, *_: (_ for _ in ()).throw(BrainError("strange")) if goal == "Do it" and strange.pop() else CARD)
        with mock.patch("cards.words_for", lambda *_: []), mock.patch("cards.levels_of", lambda *_: {}), mock.patch("cards.card_for", found):
            strange[:] = [0, 1]
            cards = cards_of(concept, self.memory, FakeAI(None).brain(), lambda remark: None)
        self.assertEqual(([bool(cards[goal]) for goal in cards], found.call_count), ([True, True], 3))

    def test_two_questions_for_the_learner(self):
        self.assertEqual(self.ask(questions_for, two(1, 2), ANSWER, ANSWER, YES, ANSWER, ANSWER, YES), two(1, 2)["questions"])
        written, *solving = [one.task for one in self.ai.questions]
        self.assertIn(CARD["task"], written)
        for solved in solving[0:2]:
            self.assertIn("(x + 1)^2", solved)
            self.assertNotIn("2(x + 1)", solved)  # nobody sees the answer before solving it
        self.assertEqual(self.ask(questions_for), two(1, 2)["questions"])
        self.ask(questions_for, two(3, 4), ANSWER, ANSWER, YES, ANSWER, ANSWER, YES, language="hi")
        self.assertIn("this language: Hindi", self.ai.questions[0].task)

    def test_a_question_without_a_sure_answer_is_replaced(self):
        agreed, not_agreed = (ANSWER, ANSWER, YES), (ANSWER, ANSWER, NO)
        found = self.ask(questions_for, two(1, 2), *not_agreed, *agreed, two(1, 3), two(3, 4), *agreed, *agreed)
        self.assertEqual(found, two(2, 3)["questions"])
        self.assertIn("(x + 1)^2", self.ai.questions[7].task)  # so that it doesn't write the bad one again
        self.assertIn("the same as the task or as another", self.ai.questions[8].task)

    def test_fewer_questions_are_better_than_a_wrong_one(self):
        agreed, not_agreed = (ANSWER, ANSWER, YES), (ANSWER, ANSWER, NO)
        answers = (two(1, 2), *agreed, *not_agreed, two(3, 4), *not_agreed, *not_agreed, two(5, 6), *not_agreed, *not_agreed)
        self.assertEqual(self.ask(questions_for, *answers), [question(1)])
        self.assertEqual(self.ask(questions_for), [question(1)])  # and we don't try again in every run

    def test_a_third_question_is_left_out(self):
        for third in (question(3), question(2), question(3, answer=" ")):  # whatever is wrong with it
            three = {"questions": [question(1), question(2), third]}
            self.assertEqual(self.ask(questions_for, three, ANSWER, ANSWER, YES, ANSWER, ANSWER, YES), three["questions"][:2])
            self.memory.forget(f"test questions in en for: {CARD['goal']} {CARD['task']}")

    def test_questions_with_a_wrong_shape_are_not_remembered(self):
        with self.assertRaises(BrainError):
            self.ask(questions_for, *[{"questions": [question(1)]}] * 9)
        self.assertNotIn("We had these questions before", self.ai.questions[-1].task)  # there were none
        self.assertEqual(self.ask(questions_for, two(1, 2), ANSWER, ANSWER, YES, ANSWER, ANSWER, YES), two(1, 2)["questions"])

    def test_the_shape_of_the_questions(self):
        self.assertIsNone(wrong_questions([question(1), question(2)], ["Differentiate (x - 1)^2"]))  # only the sign is different
        self.assertIsNone(wrong_questions([question(1), question(2), question(3)], []))  # we only take the first two
        for questions, remark in (([question(1)], "1 questions"), ([question(1), question(1)], "the same"), ([question(1), question(9)], "the same"),
                                  ([question(1), question(2, answer=" ")], "empty")):
            self.assertIn(remark, wrong_questions(questions, ["Differentiate (x + 9)^2"]))


if __name__ == "__main__":
    unittest.main()
