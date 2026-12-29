import contextlib
import unittest

from memory import Memory, open_memory
from sarvam import SarvamError
from tests.fakes import FakeSarvam, nothing_wrong
from understand import CantTeach, Concept, concepts_in, searches_for, study


class Understanding(unittest.TestCase):
    def setUp(self):
        db = open_memory(":memory:")
        self.addCleanup(db.close)
        self.db = db
        self.memory = Memory(db)
        self.wishes = {"concepts": [{"name": "The chain rule", "subject": "Calculus"}], "sorry": ""}
        self.goals = ["Differentiate (3x + 1)^5"]
        self.searches = ["chain rule in tamil", "செயின் ரூல்", "chain rule calculus"]
        self.ai = FakeSarvam(self.answer)
        self.brain = self.ai.brain()

    def answer(self, task):
        if "Somebody wrote to a learning app" in task:
            return self.wishes
        if "Which things" in task:
            return {"goals": self.goals}
        if task.startswith("Is there a mistake"):
            return nothing_wrong(task)
        if "We found nothing yet" in task:
            return {"searches": ["chain rule with roots", " ", "why chain rule"]}
        assert task.startswith("We look for lessons about") and "on YouTube" in task
        return {"searches": self.searches}

    def tasks(self):
        """The searches come first. In truth, they and the goals are worked out at the same time."""
        assert all(one.thinks_first for one in self.ai.questions)  # these are the hard tasks
        return sorted((one.task for one in self.ai.questions), key=lambda task: not task.startswith("We look for"))

    def test_a_wish(self):
        self.assertEqual(concepts_in("chain rule pls", self.memory, self.brain), [("The chain rule", "Calculus")])
        self.assertIn("<wish>chain rule pls</wish>", self.tasks()[0])
        self.assertIn("know already: none", self.tasks()[0])
        concepts_in("Chain rule, PLS!", self.memory, self.brain)  # the same wish. The AI needn't think again
        self.assertEqual(len(self.tasks()), 1)
        concepts_in("calculus", self.memory, self.brain)
        self.assertIn("know already: The chain rule (Calculus)", self.tasks()[1])

    def test_two_scales_are_two_concepts(self):
        self.wishes = {"sorry": "", "concepts": [{"name": f"{note} major scale", "subject": "Music"} for note in ("B", "B♭", "F", "F♯")]}
        self.assertEqual([name[:2].strip() for name, _ in concepts_in("major scales", self.memory, self.brain)], ["B", "B♭", "F", "F♯"])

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
        concept = study("The chain rule", "Calculus", "ta", self.memory, self.brain)
        self.assertEqual(concept, Concept("calculus/chain_rule", "The chain rule", "Calculus", ["Differentiate (3x + 1)^5"],
                                          ["chain rule in tamil", "செயின் ரூல்", "chain rule calculus"]))
        self.assertIn("understands Tamil and English", self.tasks()[0])
        self.assertIn('such as "python for loop in tamil"', self.tasks()[0])
        self.assertEqual(study("The chain rule", "Calculus", "ta", self.memory, self.brain), concept)
        self.assertEqual(len(self.tasks()), 3)
        study("The chain rule", "Calculus", "en", self.memory, self.brain)
        self.assertIn("All three are for lessons in English", self.tasks()[1])
        self.assertEqual(len(self.tasks()), 4)  # the goals are the same in every language

    def test_glm_corrects_the_goals(self):
        answer = self.answer
        self.ai.answer = lambda task: answer(task) if not task.startswith("Is there a mistake") else {
            "mistakes": [{"wrong": "^5", "right": "^4", "serious": "no"}], "corrected": {"goals": ["Differentiate (3x + 1)^4"]}}
        self.assertEqual(study("The chain rule", "Calculus", "en", self.memory, self.brain).goals, ["Differentiate (3x + 1)^4"])
        self.assertEqual(study("The chain rule", "Calculus", "ta", self.memory, self.brain).goals, ["Differentiate (3x + 1)^4"])

    def test_searches_for_goals_without_a_lesson(self):
        concept, goals = Concept("calculus/chain_rule", "The chain rule", "Calculus", [], []), ["Differentiate a root", "Explain why"]
        for _ in range(2):
            self.assertEqual(searches_for(goals, concept, "hi", self.memory, self.brain), ["chain rule with roots", "why chain rule"])
        self.assertEqual(len(self.tasks()), 1)
        self.assertIn("- Differentiate a root\n- Explain why", self.tasks()[0])
        self.assertIn('with "in hindi" at the end', self.tasks()[0])
        searches_for(goals, concept, "en", self.memory, self.brain)
        self.assertIn("They are for lessons in English.", self.tasks()[1])

    def test_an_empty_list_is_never_remembered(self):
        for part, empty, good in (("goals", [], ["Differentiate"]), ("goals", ["?"], ["Differentiate"]), ("searches", ["", "!"], ["chain rule"])):
            with self.subTest(part, empty=empty):
                self.setUp()
                setattr(self, part, empty)
                with self.assertRaisesRegex(SarvamError, "empty list. Run the same command again"):
                    study("The chain rule", "Calculus", "en", self.memory, self.brain)
                self.assertTrue(any(f'The list "{part}" is empty. Please fill it in' in task for task in self.tasks()))
                setattr(self, part, good)
                study("The chain rule", "Calculus", "en", self.memory, self.brain)

    def test_lines_without_words_are_left_out_and_too_many_as_well(self):
        self.goals, self.searches = ["", "Differentiate"], ["-", *(f"rule {number}" for number in range(20)), "rule 1"]
        concept = study("The chain rule", "Calculus", "en", self.memory, self.brain)
        self.assertEqual(concept.goals, ["Differentiate"])
        self.assertEqual(concept.searches, ["rule 0", "rule 1", "rule 2"])


if __name__ == "__main__":
    unittest.main()
