import unittest
from unittest import mock

import store
from eyes import MODELS, EyesError, EyesStop
from notes import NotYet, clock, parts_of, seconds_in, second_look, texts, watch_part
from store import Clip
from tests.fakes import FakeGemini, Scene, gemini_error

FIRST = ["The inner function here is three x plus one.", "The outer function takes the fifth power of that.",
         "Multiply five u to the fourth by three.", "So y' = 15(3x + 1)^4."]
OTHER = ["Imagine two gears that turn each other around.", "Small wheels spin faster than big ones do.",
         "Every tiny change passes through both machines.", "Therefore rates get multiplied and never added."]


def clip(video="a", starts=100, ends=200, lines=FIRST, goal="Powers", model=MODELS[0]):
    return Clip(goal, video, starts, ends, [{"says": line, "shows": ""} for line in lines], model)


class Notes(unittest.TestCase):
    def setUp(self):
        self.db = store.open_database(":memory:")
        self.addCleanup(self.db.close)
        allowed = mock.patch("eyes.MAY_WATCH", True)
        allowed.start()
        self.addCleanup(allowed.stop)
        self.gemini = FakeGemini({"a": [Scene(100, 200, "Powers", FIRST), Scene(2000, 2100, "Why", OTHER)], "b": [Scene(5, 90, "Powers", OTHER)]})
        self.eyes = self.gemini.eyes(self.db)


class Times(unittest.TestCase):
    def test_times(self):
        for text, seconds in (("1:02:03", 3723), ("02:03", 123), ("123", 123), (" 0:00:59.6 ", 59), ("62:05", 3725),
                              ("", None), ("about 3", None), ("1:2:3:4", None), ("-5", None), ("१:०२", None)):
            self.assertEqual(seconds_in(text), seconds, text)
        self.assertEqual((clock(3723), clock(59), clock(43200)), ("1:02:03", "0:00:59", "12:00:00"))

    def test_long_videos_are_cut_into_parts_that_overlap(self):
        self.assertEqual(parts_of(600), [(0, 600)])
        self.assertEqual(parts_of(1800), [(0, 1800)])
        self.assertEqual(parts_of(60), [(0, 60)])
        self.assertEqual(parts_of(3420), [(0, 1380), (1020, 2400), (2040, 3420)])
        for seconds in (1801, 3421, 5400, 43_210):
            parts = parts_of(seconds)
            self.assertEqual((parts[0][0], parts[-1][1]), (0, seconds))
            for (start, end), (following, _) in zip(parts, parts[1:]):
                self.assertAlmostEqual(end - following, 360, delta=1)
                self.assertLessEqual(end - start, 1801)


class FirstLook(Notes):
    def test_the_clips_of_one_part(self):
        found = watch_part(self.eyes, "a", 0, 1800, ["Why", "Powers"])
        self.assertEqual(found, [clip()])
        self.assertIn("1. Why\n2. Powers", self.gemini.questions[0].task)
        self.assertEqual(watch_part(self.eyes, "a", 1620, 3420, ["Why"]), [clip(starts=2000, ends=2100, lines=OTHER, goal="Why")])

    def test_a_model_that_counts_from_the_beginning_of_the_part(self):
        self.gemini.from_the_part = True
        self.assertEqual(watch_part(self.eyes, "a", 1620, 3420, ["Why"]), [clip(starts=2000, ends=2100, lines=OTHER, goal="Why")])

    def test_one_bad_entry_doesnt_move_the_others(self):
        good = ("20:00", "21:00", [("Hello there", "")])
        for bad in (("0:00", "0:00", []), ("0:00", "0:30", [("", " ")]), ("9:40", "12:00", [("Too early", "")]), ("9:00", "50:00", [("Too long", "")])):
            self.assertEqual([(one.starts, one.ends) for one in self.answer(good, bad, good)], [(1200, 1260)] * 2)

    def answer(self, *entries):
        clips = [{"goal": "1", "start": start, "end": end, "lines": [{"says": says, "shows": shows} for says, shows in lines]}
                 for start, end, lines in entries]
        self.gemini.watch = lambda *_: {"clips": clips}
        return watch_part(self.eyes, "a", 600, 2400, ["Powers"])

    def test_entries_that_make_no_sense_are_left_out(self):
        line = [("Hello there", "")]
        for start, end, lines in (("20:00", "19:00", line), ("20:00", "20:10", line), ("20:00", "soon", line), ("50:00", "51:00", line),
                                  ("10:00", "39:00", line), ("20:00", "21:00", []), ("20:00", "21:00", [("?", " ")])):
            self.assertEqual(self.answer((start, end, lines)), [], (start, end, lines))
        kept, = self.answer(("20:00", "21:00", [("  Now\n look ", " y = x "), ("", "dy/dx"), ("", "")]))
        self.assertEqual(texts(kept), ["Now look [shows: y = x]", "[shows: dy/dx]"])

    def test_a_few_seconds_over_the_border(self):
        kept, = self.answer(("9:57", "40:03", [("Hello there", "")])) or [None]
        self.assertIsNone(kept)  # longer than 20 minutes
        kept, = self.answer(("9:57", "12:00", [("Hello there", "")]))
        self.assertEqual((kept.starts, kept.ends), (600, 720))


class SecondLook(Notes):
    def look(self, ours=None, *others):
        self.gemini.questions.clear()
        return second_look(self.eyes, ours or clip(), 2200, others or [clip("b", 5, 90, OTHER)])

    def shown(self):
        return [line.split(". ", 1)[1] for line in self.gemini.questions[0].task.splitlines() if line[:1].isdigit()]

    def answers(self, **says):
        """What some models say: a function gets the lines and returns those that are wrong. model1 is the second one in MODELS."""
        honest = self.gemini.second_look

        def second_look(task, scenes, model, *more):
            for number, name in enumerate(MODELS):
                if name == model and f"model{number}" in says:
                    lines = [line.split(". ", 1) for line in task.splitlines() if line[:1].isdigit()]
                    wrong = says[f"model{number}"]([line for _, line in lines])
                    return {"wrong": [number for number, line in lines if line in wrong]}
            return honest(task, scenes, model, *more)
        patch = mock.patch.object(self.gemini, "second_look", second_look)
        patch.start()
        self.addCleanup(patch.stop)

    def test_true_lines_stay(self):
        self.assertEqual(self.look(), clip().lines)
        asked, = self.gemini.questions
        self.assertEqual((asked.model, asked.video, asked.start, asked.end), (MODELS[1], "a", 95, 205))  # only these minutes, and somebody else
        self.assertEqual((len(self.shown()), len(set(self.shown()) & set(OTHER)), [line for line in self.shown() if line in FIRST]), (7, 3, FIRST))
        self.assertNotIn("another lesson", asked.task)  # that would be a hint

    def test_lines_that_were_made_up_are_taken_out(self):
        self.assertEqual(self.look(clip(lines=[FIRST[0], "And that is why everybody loves the chain rule.", *FIRST[1:]])), clip().lines)

    def test_a_model_that_overlooks_the_planted_lines_doesnt_count(self):
        self.gemini.careless = {MODELS[1]}
        self.assertEqual(self.look(), clip().lines)
        self.assertEqual([one.model for one in self.gemini.questions], [MODELS[1], MODELS[2]])
        self.gemini.careless = set(MODELS)
        self.assertIsNone(self.look())

    def test_two_of_three_are_enough(self):
        def finds(how_many):
            return lambda lines: [line for line in lines if line in OTHER][:how_many] + [FIRST[0]]
        self.answers(model1=finds(2))
        self.assertEqual(self.look(), clip().lines[1:])
        self.answers(model1=finds(1), model2=finds(1))
        self.assertIsNone(self.look())

    def test_a_model_that_calls_everything_wrong(self):
        self.answers(model1=lambda lines: lines)
        self.assertEqual(self.look(), clip().lines)  # we ask another one before we believe it
        self.answers(model1=lambda lines: lines, model2=lambda lines: lines)
        self.assertEqual(self.look(), [])
        self.answers(model1=lambda lines: lines, model2=lambda lines: [])
        self.assertEqual(self.look(), [])  # the other one didn't care, so its word doesn't count

    def test_where_the_planted_lines_come_from(self):
        def planted(*others):
            self.look(None, *others)
            return set(self.shown()) - set(FIRST)
        more = [f"{word} lines about something quite different" for word in ("Seven", "Eight", "Nine")]
        self.assertLess(planted(clip("c", 5, 90, more, goal="Why"), clip("b", 5, 90, OTHER)), set(OTHER))  # the same goal first
        self.assertEqual(planted(clip("a", 300, 400, more, goal="Why")), set(more))  # other minutes of the same video
        both = f"{FIRST[0]} {FIRST[1]}"  # it stands in two of our lines, so it is true here too
        for others in ([], [clip("a", 150, 400, more, goal="Why")], [clip("b", 5, 90, FIRST)], [clip("b", 5, 90, [both, *more[:2]])],
                       [clip("b", 5, 90, ["Yes.", "And now?", "OK."])]):
            with self.assertRaises(NotYet):
                second_look(self.eyes, clip(), 2200, others)

    def test_nobody_can_look_today(self):
        full = gemini_error(429, "quota_exceeded")
        self.gemini.refuses, self.gemini.careless = {MODELS[1]: full}, {MODELS[2]}
        with self.assertRaisesRegex(EyesError, "no other one today") as caught:  # one model could look, so only this clip has to wait
            self.look()
        self.assertNotIsInstance(caught.exception, EyesStop)
        self.gemini.refuses[MODELS[2]] = full
        self.eyes = self.gemini.eyes(self.db)
        with self.assertRaises(EyesStop):
            self.look()


if __name__ == "__main__":
    unittest.main()
