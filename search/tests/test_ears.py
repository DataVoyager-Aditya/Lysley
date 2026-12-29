import unittest

from ears import Ears, Line, MOST_WORDS, lines_from
from sarvam import SarvamError, SarvamStops
from tests.fakes import FakeSarvam, said, sarvam_error
from web import WebError

SOUND = b"the sound of a lesson"


class Listening(unittest.TestCase):
    def setUp(self):
        self.sarvam, self.waits = FakeSarvam(), []
        self.sarvam.says[SOUND] = said("सुई", "में", "धागा", "डालिए।", "Now", "press", "the", "pedal.")
        self.door = self.sarvam.door()
        self.ears = Ears(self.door, self.sarvam, self.waits.append)

    def test_a_lesson(self):
        lines, spoken = self.ears.listen(SOUND, 600, ["sewing machine", "x" * 99, *["word"] * 60])
        self.assertEqual((spoken, lines), ("hi", [Line("सुई में धागा डालिए।", 0.0, 1.6), Line("Now press the pedal.", 1.6, 3.2)]))
        self.assertEqual(self.waits, [5, 5])
        product, rupees = self.door.purse.paid[0]
        self.assertEqual((product, round(rupees, 2), len(self.door.purse.paid)), ("Saaras", 4.9, 1))

    def test_it_can_also_send_whole_sentences(self):
        self.sarvam.says[SOUND] = {"language_code": "en-IN", "segments": [{"text": "Hello and welcome to this lesson.", "start": 0, "end": 2}]}
        self.assertEqual(self.ears.listen(SOUND, 60), ([Line("Hello and welcome to this lesson.", 0, 2)], "en"))

    def test_nobody_speaks(self):
        self.sarvam.says[SOUND] = {"language_code": None, "words": []}
        self.assertEqual(self.ears.listen(SOUND, 60), ([], ""))

    def test_it_cannot_understand_the_file(self):
        self.sarvam.says[SOUND] = "Unsupported file"
        with self.assertRaisesRegex(SarvamError, "couldn't listen to this recording. Unsupported file") as caught:
            self.ears.listen(SOUND, 60)
        self.assertNotIsInstance(caught.exception, SarvamStops)  # the next lesson may work

    def test_it_needs_too_long(self):
        self.sarvam.polls = 10_000
        with self.assertRaisesRegex(SarvamError, "too long"):
            self.ears.listen(SOUND, 60)
        self.assertEqual(sum(self.waits), 30 * 60)

    def test_problems_on_the_way(self):
        self.sarvam.problems = [None, sarvam_error(402)]
        with self.assertRaisesRegex(SarvamStops, "credits"):
            self.ears.listen(SOUND, 60)
        self.sarvam.put_file = lambda *file: (_ for _ in ()).throw(WebError("The store is closed", 403))
        with self.assertRaisesRegex(SarvamError, "between us and Saaras. The store is closed"):
            self.ears.listen(SOUND, 60)
        self.assertEqual(self.door.purse.paid, [])  # we only pay for what was started
        self.sarvam.put_file = lambda *file: (_ for _ in ()).throw(ValueError("Not a place where Sarvam stores files"))
        with self.assertRaisesRegex(SarvamError, "a shape that we don't know"):
            self.ears.listen(SOUND, 60)


class Lines(unittest.TestCase):
    def says(self, *words, **more):
        return [line.says for line in lines_from(said(*words, **more)["words"])]

    def test_where_a_line_ends(self):
        self.assertEqual(self.says("a", "b", "c", "d.", "e", "f", "g", "h"), ["a b c d.", "e f g h"])
        self.assertEqual(self.says("a", "b", "c", "d", 1, "e", "f"), ["a b c d", "e f"])  # a pause
        self.assertEqual(self.says("a", "b", "c", "d", 0.5, "e", "f"), ["a b c d e f"])
        self.assertEqual(self.says("Yes.", "Now", "we", "start।", "Go."), ["Yes. Now we start।", "Go."])  # no line of one word
        self.assertEqual([len(line.split()) for line in self.says(*["word"] * 70)], [MOST_WORDS, MOST_WORDS, 10])
        self.assertEqual(self.says(), [])

    def test_words_without_a_time(self):
        words = said("a", "b", "c", "d.", "e")["words"]
        for word in (words[1], words[3]):
            word.update(start=None, end=None)
        self.assertEqual(lines_from(words), [Line("a b c d.", 0.0, 1.2), Line("e", 1.6, 2.0)])
        words[4].update(start=0.1, end=0.2)  # time never runs backwards
        self.assertEqual(lines_from(words)[1], Line("e", 1.2, 1.2))


if __name__ == "__main__":
    unittest.main()
