import unittest
from unittest import mock

import eyes
import store
import web
from brain import TEXT, form
from eyes import MODELS, EyesBusy, EyesError, EyesStop
from quota import QuotaError
from tests.fakes import FakeGemini, gemini_error

FORM = form(says=TEXT)
GOOD = FakeGemini.reply('{"says": "hello"}')
FULL = gemini_error(429, "quota_exceeded", "You exceeded your current quota.")
BUSY = gemini_error(503, "service_unavailable", "The model is overloaded.")
CLOSED = gemini_error(400, "invalid_request", "Cannot fetch content.")


class Watching(unittest.TestCase):
    def setUp(self):
        self.db = store.open_database(":memory:")
        self.addCleanup(self.db.close)
        self.gemini, self.waits = FakeGemini(), []
        self.eyes = self.gemini.eyes(self.db, self.waits.append)

    def watch(self, *problems, **more):
        """What comes out if Gemini answers like this, one answer after the other."""
        self.gemini.problems = list(problems)
        with mock.patch("eyes.MAY_WATCH", True):
            return self.eyes.watch("video-1", 60, 180, "Watch this.", FORM, **more)

    def models(self):
        return [one.model for one in self.gemini.questions]

    def test_it_watches_some_minutes_and_counts_them(self):
        self.assertEqual(self.watch(GOOD), ({"says": "hello"}, MODELS[0]))
        asked, = self.gemini.questions  # FakeGemini has checked the shape
        self.assertEqual((asked.video, asked.start, asked.end, asked.task), ("video-1", 60, 180, "Watch this."))
        self.assertEqual((self.eyes.watch_time.used_today(), self.eyes.tokens), (120, 1000))

    def test_no_video_when_it_is_switched_off(self):
        with mock.patch("eyes.MAY_WATCH", False), self.assertRaisesRegex(EyesStop, "switched off"):
            self.eyes.watch("video-1", 0, 60, "Watch this.", FORM)
        self.assertEqual(self.gemini.questions, [])

    def test_no_key(self):
        self.eyes.key = None
        with self.assertRaisesRegex(EyesStop, "needs Gemini"):
            self.watch()

    def test_the_hours_of_today(self):
        self.eyes.watch_time.note(8 * 3600 - 119)
        with self.assertRaises(QuotaError):
            self.watch()
        self.assertEqual(self.gemini.questions, [])

    def test_a_model_without_free_questions_is_left_alone_for_the_rest_of_the_run(self):
        self.assertEqual(self.watch(FULL, GOOD)[1], MODELS[1])
        self.assertEqual(self.watch(GOOD)[1], MODELS[1])
        self.assertEqual(self.models(), [MODELS[0], MODELS[1], MODELS[1]])
        with self.assertRaisesRegex(EyesStop, "midnight in California"):
            self.watch(FULL, FULL)
        self.assertEqual(self.waits, [])

    def test_a_busy_model_gets_two_more_tries(self):
        self.assertEqual(self.watch(BUSY, BUSY, GOOD)[1], MODELS[0])
        self.assertEqual(self.waits, [20, 70])
        self.assertEqual(self.watch(BUSY, BUSY, BUSY, GOOD)[1], MODELS[1])
        self.waits.clear()
        with self.assertRaisesRegex(EyesBusy, "overloaded"):  # perhaps it is only this video, so it doesn't stop everything
            self.watch(*[BUSY] * 5)
        self.assertEqual(self.waits, [20, 70])  # one long wait is enough for all three
        self.assertEqual(self.gemini.problems, [])

    def test_used_up_is_not_the_fault_of_the_video(self):
        with self.assertRaises(EyesBusy):
            self.watch(FULL, *[BUSY] * 4)
        with self.assertRaisesRegex(EyesError, "Cannot fetch"):
            self.watch(BUSY, BUSY, BUSY, CLOSED)

    def test_too_many_questions_in_one_minute(self):
        self.assertEqual(self.watch(gemini_error(429, "quota_exceeded", "Limit: 250000 tokens per minute."), GOOD)[1], MODELS[0])
        self.assertEqual(self.waits, [20])

    def test_models_that_google_has_taken_away(self):
        gone = gemini_error(404, "not_found", "The model was not found.")
        self.assertEqual(self.watch(gone, GOOD)[1], MODELS[1])
        with self.assertRaisesRegex(EyesStop, "Put new ones into MODELS"):
            self.watch(gone, gone)

    def test_a_video_that_it_cannot_open(self):
        with self.assertRaisesRegex(EyesError, "Cannot fetch") as caught:
            self.watch(*[CLOSED] * 3)
        self.assertNotIsInstance(caught.exception, EyesStop)  # the next video may work
        self.assertEqual(self.models(), list(MODELS))
        self.assertEqual(self.eyes.watch_time.used_today(), 0)

    def test_somebody_else_takes_the_second_look(self):
        self.assertEqual(self.watch(GOOD, not_by=[MODELS[0]])[1], MODELS[1])
        with self.assertRaisesRegex(EyesError, "no other model"):
            self.watch(not_by=MODELS)

    def test_a_wrong_key_stops_everything(self):
        in_a_list = web.WebError("error 400", 400, {"error": {"code": 400, "message": "API key not valid.", "details": [{"reason": "API_KEY_INVALID"}]}})
        for problem, says in ((in_a_list, "doesn't accept"), (gemini_error(401, "authentication"), "doesn't accept"),
                              (gemini_error(403, "API_KEY_SERVICE_BLOCKED"), "a key for something else"),
                              (gemini_error(403, "FREE_TIER_VERIFICATION_REQUIRED"), "with a phone"),
                              (gemini_error(403, "CONSUMER_SUSPENDED"), "has blocked")):
            with self.subTest(says), self.assertRaisesRegex(EyesStop, says):
                self.watch(problem)
        self.assertEqual(len(self.gemini.questions), 5)  # no other model is asked

    def test_strange_answers(self):
        for reply, says in ((FakeGemini.reply('{"says": "hel', "incomplete"), "didn't get to the end"), ({"status": "completed"}, "shape"),
                            ([], "shape"), (FakeGemini.reply('{"says": 1}'), "fill in the form"), (FakeGemini.reply("Sure!"), "fill in the form")):
            with self.subTest(says), self.assertRaisesRegex(EyesError, says):
                self.watch(*[reply] * 3)
        self.assertEqual(self.eyes.watch_time.used_today(), 9 * 120)  # it has watched, so the minutes count


if __name__ == "__main__":
    unittest.main()
