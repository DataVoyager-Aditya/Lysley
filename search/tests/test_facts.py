import unittest

from brain import SECOND_OPINION, TEXT, form
from facts import corrected
from sarvam import SarvamError
from tests.fakes import FakeSarvam, in_turn, nothing_wrong

FORM = form(says=TEXT)
WRONG, RIGHT = {"says": "Lower the foot to open the discs."}, {"says": "Raise the foot to open the discs. ऊपर"}


def found(text, serious):
    return {"mistakes": [{"wrong": "The discs", "right": "The other way round", "serious": serious}], "corrected": text}


class Correcting(unittest.TestCase):
    def correct(self, text, *answers, check=lambda text: None):
        self.ai = FakeSarvam(in_turn(*answers) if answers else nothing_wrong)
        return corrected(text, FORM, "this sentence", "Threading", "Sewing", self.ai.brain(), check)

    def test_a_text_without_mistakes_stays_as_it_is(self):
        self.assertEqual(self.correct(RIGHT), RIGHT)
        (model, task, thinks_first), = self.ai.questions
        self.assertEqual((model, thinks_first), (SECOND_OPINION[0], True))
        for words in ("Is there a mistake in this sentence?", "Threading (Sewing)", RIGHT["says"]):
            self.assertIn(words, task)

    def test_after_a_serious_mistake_we_ask_once_more(self):
        self.assertEqual(self.correct(WRONG, found(RIGHT, "yes"), found(RIGHT, "no")), RIGHT)
        self.assertIn(RIGHT["says"], self.ai.questions[1].task)
        self.assertEqual(self.correct(WRONG, found(RIGHT, "no")), RIGHT)  # but not after a small one
        self.assertEqual(self.correct(WRONG, found(WRONG, "yes"), found(RIGHT, "yes")), RIGHT)  # and not a third time

    def test_the_corrected_text_must_have_the_right_shape(self):
        def check(text):
            return None if "discs" in text["says"] else "It says nothing about the discs."
        nothing = found({"says": ""}, "yes")
        self.assertEqual(self.correct(WRONG, nothing, found(RIGHT, "no"), check=check), RIGHT)
        self.assertIn("It says nothing about the discs.", self.ai.questions[1].task)
        with self.assertRaisesRegex(SarvamError, "couldn't correct"):
            self.correct(WRONG, *[nothing] * 3, check=check)


if __name__ == "__main__":
    unittest.main()
