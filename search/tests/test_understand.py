import contextlib
import unittest

from brain import BrainError
from memory import Memory, open_memory
from tests.fakes import FakeAI, in_turn
from understand import CantTeach, Concept, Search, concepts_in, study, title_words, wrong_words

TITLES = {"good": ["Chain rule made easy", "Function of a function"], "bad": ["Chain rule for probability"]}
WORDS = {"names": ["chain rule", "function of a function", "!"], "not_about": ["probability", ""],
         "searches": [{"words": "chain rule explained", "angle": "a first explanation", "length": "medium"}]}


class Understanding(unittest.TestCase):
    def setUp(self):
        db = open_memory(":memory:")
        self.addCleanup(db.close)
        self.db = db
        self.memory = Memory(db)
        self.wishes = {"concepts": [{"name": "The chain rule", "subject": "Calculus"}], "sorry": ""}
        self.goals = ["Differentiate (3x + 1)^5"]
        self.words = [WORDS]
        self.courses = ["calculus full course"]
        self.titles = TITLES
        self.ai = FakeAI(self.answer)
        self.brain = self.ai.brain()

    def answer(self, task):
        if "Somebody wrote to a learning app" in task:
            return self.wishes
        if "Which small things" in task:
            return {"goals": self.goals, "mistakes": []}
        if "write down titles" in task:
            return self.titles
        if "needs three lists" in task:
            return self.words.pop(0) if len(self.words) > 1 else self.words[0]
        assert "whole recorded courses" in task
        return {"searches": self.courses}

    def tasks(self):
        assert all(one.thinks_first for one in self.ai.questions)  # these are the hard tasks
        return [one.task for one in self.ai.questions]

    def test_a_wish(self):
        self.assertEqual(concepts_in("chain rule pls", self.memory, self.brain), [("The chain rule", "Calculus")])
        self.assertIn("<wish>chain rule pls</wish>", self.tasks()[0])
        self.assertIn("know already: none", self.tasks()[0])
        concepts_in("Chain rule, PLS!", self.memory, self.brain)  # the same wish. The AI needn't think again
        self.assertEqual(len(self.tasks()), 1)
        concepts_in("calculus", self.memory, self.brain)
        self.assertIn("know already: The chain rule (Calculus)", self.tasks()[1])

    def test_a_sign_makes_another_wish(self):
        for wish in ("solve x^2 = 4", "solve x^2 > 4", "learn c", "learn c++", "Solve x^2 > 4!"):
            concepts_in(wish, self.memory, self.brain)
        self.assertEqual(len(self.tasks()), 4)  # the last one is the same as the second

    def test_the_wish_itself_is_not_kept(self):
        concepts_in("I failed my exam, help me with the chain rule", self.memory, self.brain)
        for concepts in ([], self.wishes["concepts"]):  # what the AI says about it may repeat it
            self.wishes = {"concepts": concepts, "sorry": "Sorry that you failed."}
            with contextlib.suppress(CantTeach):
                concepts_in(f"I failed again, {len(concepts)}", self.memory, self.brain)
        self.assertNotIn("failed", "\n".join(self.db.iterdump()))

    def test_a_concept_keeps_the_name_it_got_first(self):
        concepts_in("chain rule", self.memory, self.brain)
        self.wishes = {"sorry": "", "concepts": [
            {"name": "Limits", "subject": "Calculus"}, {"name": "Chain Rule", "subject": "calculus"},
            {"name": "limits", "subject": "Calculus"}, {"name": "?", "subject": "Calculus"}, {"name": "Limits", "subject": ""}]}
        self.assertEqual(concepts_in("everything", self.memory, self.brain), [("Limits", "Calculus"), ("The chain rule", "Calculus")])

    def test_two_formulas_are_two_concepts(self):
        names = ["Integrals of 1/(x^2 + a^2)", "Integrals of 1/(x^2 - a^2)", "U-substitution"]
        self.wishes = {"sorry": "", "concepts": [{"name": name, "subject": "Calculus"} for name in (*names, "The u substitution")]}
        self.assertEqual(concepts_in("calculus", self.memory, self.brain), [(name, "Calculus") for name in names])

    def test_a_wish_nobody_can_teach(self):
        self.wishes = {"concepts": [], "sorry": "Sorry, we can't make a course about that."}
        with self.assertRaisesRegex(CantTeach, "can't make a course"):
            concepts_in("asdf", self.memory, self.brain)
        self.wishes = {"concepts": [{"name": "?", "subject": "Calculus"}], "sorry": ""}
        with self.assertRaisesRegex(CantTeach, "don't know how"):
            concepts_in("asdf", self.memory, self.brain)  # we don't remember a no, so the AI thinks about it again
        self.assertEqual((len(self.tasks()), self.memory.concepts()), (2, []))

    def test_studying_a_concept(self):
        concept = study("The chain rule", "Calculus", "en", self.memory, self.brain)
        self.assertEqual((concept.id, concept.goals, concept.course_searches),
                         ("calculus/chain_rule", ["Differentiate (3x + 1)^5"], ["calculus full course"]))
        self.assertEqual((concept.names, concept.not_about), (["chain rule", "function of a function"], ["probability"]))
        self.assertEqual(concept.searches, [Search("chain rule explained", "a first explanation", "medium")])
        self.assertEqual(study("The chain rule", "Calculus", "en", self.memory, self.brain), concept)
        self.assertEqual(len(self.tasks()), 4)

        study("The chain rule", "Calculus", "hi", self.memory, self.brain)
        self.assertEqual(len(self.tasks()), 7)  # the goals are the same in every language
        self.assertIn("in Hindi letters and in English letters", self.tasks()[5])
        self.assertNotIn("in Hindi letters", self.tasks()[2])
        study("Limits", "Calculus", "hi", self.memory, self.brain)
        self.assertEqual(len(self.tasks()), 10)  # and the courses are the same for the whole subject

    def test_the_ai_corrects_its_lists(self):
        self.words = [{**WORDS, "not_about": []}, {**WORDS, "names": ["chain rule"]}, WORDS]
        self.assertEqual(study("The chain rule", "Calculus", "en", self.memory, self.brain).not_about, ["probability"])
        self.assertIn('gets through: "Chain rule for probability"', self.tasks()[3])
        self.assertIn('none of the names: "Function of a function"', self.tasks()[4])

    def test_an_empty_list_is_never_remembered(self):
        search = WORDS["searches"][0]
        for part, empty, good in (("goals", [], ["Differentiate"]), ("goals", ["?"], ["Differentiate"]), ("courses", [""], ["course"]),
                                  ("titles", {**TITLES, "good": []}, TITLES), ("titles", {**TITLES, "bad": []}, TITLES),
                                  ("words", [{**WORDS, "names": ["..."]}], [WORDS]),  # it would be found in every title
                                  ("words", [{**WORDS, "searches": [{**search, "words": " "}]}], [WORDS])):
            with self.subTest(part, empty=empty):
                self.setUp()
                setattr(self, part, empty)
                with self.assertRaisesRegex(BrainError, "empty list. Run the same command again"):
                    study("The chain rule", "Calculus", "en", self.memory, self.brain)
                self.assertRegex(self.tasks()[-1], 'The list "(goals|good|bad|names|searches)" is empty. Please fill it in')
                setattr(self, part, good)
                study("The chain rule", "Calculus", "en", self.memory, self.brain)

    def test_lines_without_words_are_left_out(self):
        self.goals, self.courses = ["", "Differentiate"], ["course", "-"]
        self.words = [{**WORDS, "searches": [*WORDS["searches"], {"words": "", "angle": "", "length": "any"}]}]
        concept = study("The chain rule", "Calculus", "en", self.memory, self.brain)
        self.assertEqual((concept.goals, concept.course_searches, len(concept.searches)), (["Differentiate"], ["course"], 1))

    def test_the_ai_gets_no_more_searches_than_we_asked_for(self):
        self.courses = [f"course {number}" for number in range(9)]
        self.words = [{**WORDS, "searches": [{**WORDS["searches"][0], "words": f"rule {number}"} for number in range(9)]}]
        concept = study("The chain rule", "Calculus", "en", self.memory, self.brain)
        self.assertEqual([one.words for one in concept.searches], [f"rule {number}" for number in range(5)])
        self.assertEqual(concept.course_searches, [f"course {number}" for number in range(4)])


class WrongWords(unittest.TestCase):
    def test_every_kind_of_mistake(self):
        self.assertIsNone(wrong_words(WORDS, TITLES))
        for changes, words in (
            ({"names": ["chain rule"]}, 'none of the names: "Function of a function"'),
            ({"not_about": ["probability", "easy"]}, 'throws out: "Chain rule made easy"'),
            ({"not_about": []}, 'gets through: "Chain rule for probability"'),
        ):
            with self.subTest(words):
                self.assertIn(words, wrong_words({**WORDS, **changes}, TITLES))


class WordsInTitles(unittest.TestCase):
    """Which words in a title promise a goal."""

    def setUp(self):
        db = open_memory(":memory:")
        self.addCleanup(db.close)
        self.memory = Memory(db)

    def ask(self, *answers, language="en", goals=("Powers", "Prove it")):
        self.ai = FakeAI(in_turn(*answers))
        concept = Concept("calculus/chain_rule", "The chain rule", "Calculus", language, list(goals), ["chain rule", "function of a function"], [], [], [])
        return title_words(concept, self.memory, self.ai.brain())

    def test_words_for_each_goal(self):
        good = {"1": ["power", "bracket"], "2": ["proof", "prov"]}
        found = {"Powers": good["1"], "Prove it": good["2"]}
        self.assertEqual(self.ask({**good, "2": ["chain", "proof"]}, good), found)
        first, second = [one.task for one in self.ai.questions]
        self.assertIn("1. Powers\n2. Prove it", first)
        self.assertIn('take them out: "chain" (goal 2).', second)  # it is in every title
        self.assertEqual(self.ask(), found)  # remembered
        self.assertEqual(self.ask(goals=["Prove it", "Powers"]), found)  # whatever the order
        self.assertEqual(self.ask({"1": ["power"], "2": ["trig"]}, goals=["Powers", "Trig"])["Trig"], ["trig"])
        self.ask(good, language="hi")
        self.assertIn("in Hindi letters and in English letters", self.ai.questions[0].task)

    def test_a_goal_without_words(self):
        self.assertEqual(self.ask({"1": ["power"], "2": []}), {"Powers": ["power"], "Prove it": []})  # few titles name a reason
        self.memory.forget("title words for calculus/chain_rule in en")
        with self.assertRaises(BrainError):  # but if there are none at all, we ask again next time
            self.ask(*[{"1": [], "2": []}] * 3)
        goals = ["Powers", "Prove it", "Roots"]
        self.ask({"1": ["power"], "2": [], "3": []}, {"1": ["power"], "2": [], "3": ["root"]}, goals=goals)
        self.assertIn("Most goals have no words. Please try these again: 2, 3.", self.ai.questions[1].task)

    def test_words_that_promise_nothing_never_count(self):
        bad = {"1": ["power", "function"], "2": ["proof", "!"]}
        self.assertEqual(self.ask(bad, bad, bad), {"Powers": ["power"], "Prove it": ["proof"]})
