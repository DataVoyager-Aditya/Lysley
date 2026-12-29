import unittest

from memory import Memory, open_memory
from sarvam import SarvamError
from tests.fakes import FakeSarvam, in_turn, translated
from tongues import Translator


class Translating(unittest.TestCase):
    def setUp(self):
        db = open_memory(":memory:")
        self.addCleanup(db.close)
        self.memory = Memory(db)

    def lines(self, lines, *answers, language="ta", known=()):
        self.ai = FakeSarvam(in_turn(*({str(number): line for number, line in enumerate(answer, 1)} for answer in answers)) if answers else translated)
        return Translator(self.ai.brain(), self.memory).lines(lines, language, known)

    def test_every_line_once(self):
        for asked in (1, 0):  # the second time, it is in the memory
            self.assertEqual(self.lines(["Thread the needle", 'Print "x²"\nthen stop']), ["ta: Thread the needle", 'ta: Print "x²"\nthen stop'])
            self.assertEqual([(one.model, one.thinks_first) for one in self.ai.questions], [("sarvam-105b", False)] * asked)
        self.lines(["Thread the needle"], language="hi")
        self.assertIn("into Hindi", self.ai.questions[0].task)

    def test_what_needs_no_translation(self):
        self.assertEqual((self.lines(["Thread the needle"], language="en"), self.lines([])), (["Thread the needle"], []))
        self.assertEqual(self.ai.questions, [])

    def test_the_same_names_in_the_whole_lesson(self):
        self.lines(["Raise it"], known=[("The needle", "ஊசி"), ("The eye", "துளை")])
        self.assertIn("The needle = ஊசி\nThe eye = துளை\n", self.ai.questions[0].task)
        self.lines(["Lower it"])
        self.assertNotIn("FROM THE SAME LESSON", self.ai.questions[0].task)

    def test_it_hands_in_the_other_lines(self):
        """This really happened, as long as we asked for a list."""
        known = [("The needle", "ஊசி"), ("The eye", "துளை")]
        self.assertEqual(self.lines(["Up", "Down"], ["ஊசி", "துளை"], ["மேலே", "கீழே"], known=known), ["மேலே", "கீழே"])
        self.assertIn("Translate the others", self.ai.questions[1].task)
        self.assertEqual(self.lines(["The needle"], ["ஊசி"], known=known), ["ஊசி"])

    def test_a_translation_with_a_wrong_shape(self):
        up, down = "Up", "Down"
        for wrong, remark in ((["மேலே", " "], "empty"), (["அங்கே", "அங்கே"], "are the same now")):
            with self.subTest(remark):
                self.setUp()
                self.assertEqual(self.lines([up, down], wrong, ["மேலே", "கீழே"]), ["மேலே", "கீழே"])
                self.assertIn(remark, self.ai.questions[1].task)
                self.setUp()
                with self.assertRaisesRegex(SarvamError, "didn't translate all lines"):
                    self.lines([up, down], wrong, wrong, wrong)
        self.assertEqual(self.lines(["Stop", "Turn", "stop."], ["நில்", "திருப்பு", "நில்"]), ["நில்", "திருப்பு", "நில்"])  # they are the same in English


if __name__ == "__main__":
    unittest.main()
