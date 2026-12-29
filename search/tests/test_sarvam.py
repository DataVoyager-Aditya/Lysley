"""The door to Sarvam, the purse and Prism."""

import unittest
from contextlib import closing
from unittest.mock import Mock, call

from purse import BUDGET, Purse, PurseEmpty, limit_from
from sarvam import Sarvam, SarvamError, SarvamStops
from store import open_library
from tests.fakes import FakeSarvam, Pocket, sarvam_error
from web import WebError

BUSY = sarvam_error(429, "rate_limit_exceeded_error", "Too fast")
QUESTION = {"model": "sarvam-prism", "state": "A text", "questions": {"a": {"type": "noul", "instructions": "Is it true?"}}}


class TheDoor(unittest.TestCase):
    def test_rejected_key_switches_to_backup_for_subsequent_calls(self):
        online = Mock()
        online.post_json.side_effect = [sarvam_error(403, "invalid_api_key_error"), {}, {}]
        client = Sarvam(("primary", "backup"), Pocket(), online)
        client.ask("/v2/systemone", QUESTION)
        client.ask("/v2/systemone", QUESTION)
        self.assertEqual(online.post_json.call_args_list, [
            call("https://api.sarvam.ai/v2/systemone", QUESTION, {"api-subscription-key": key})
            for key in ("primary", "backup", "backup")])

    def test_billing_or_forbidden_does_not_switch_keys(self):
        for problem in (sarvam_error(402, "insufficient_quota_error"), sarvam_error(403, "forbidden_error")):
            with self.subTest(problem.status):
                online = Mock()
                online.post_json.side_effect = problem
                with self.assertRaises(SarvamError):
                    Sarvam(("primary", "backup"), Pocket(), online).ask("/v2/systemone", QUESTION)
                online.post_json.assert_called_once()

    def ask(self, *problems, purse=None, coming=0):
        self.sarvam, self.waits = FakeSarvam(), []
        self.sarvam.problems = list(problems)
        return self.sarvam.door(purse, self.waits.append).ask("/v2/systemone", QUESTION, coming)["answers"]["a"]["noul"]

    def test_it_tries_again_when_sarvam_is_busy(self):
        self.assertEqual((self.ask(), self.waits), (1.0, []))
        self.assertEqual((self.ask(BUSY, WebError("No answer"), sarvam_error(503)), self.waits), (1.0, [3, 15, 40]))
        with self.assertRaisesRegex(SarvamStops, "Try again in a few minutes.*429. Too fast"):
            self.ask(*[BUSY] * 4)

    def test_problems_that_waiting_cannot_solve(self):
        for problem, kind, words in (
                (sarvam_error(403, "invalid_api_key_error", "Bad key"), SarvamStops, "doesn't accept the SARVAM_API_KEY"),
                (sarvam_error(401), SarvamStops, "doesn't accept"),
                (sarvam_error(402, "insufficient_quota_error"), SarvamStops, "credits at Sarvam are used up"),
                (sarvam_error(429, "insufficient_quota_error"), SarvamStops, "used up"),
                (sarvam_error(400, "invalid_request_error", "Input too long"), SarvamError, "error 400. Input too long$"),
                (sarvam_error(422), SarvamError, "error 422.$"),
                (WebError("Error 400", 400, {"error": "just words"}), SarvamError, "just words"),
                (WebError("Error 400", 400, {"message": "other words"}), SarvamError, "other words"),
                (WebError("No answer after 300 seconds", 408), SarvamError, "after 300 seconds")):
            with self.subTest(words), self.assertRaisesRegex(SarvamError, words) as caught:
                self.ask(*[problem] * 4)
            self.assertIs(type(caught.exception), kind)
            self.assertEqual(self.waits, [])

    def test_no_key_and_no_credits_ask_nothing(self):
        with self.assertRaisesRegex(SarvamStops, "SARVAM_API_KEY|no .env file"):
            Sarvam(None, Pocket(), None).ask("/v2/systemone", QUESTION)
        with closing(open_library(":memory:")) as db:
            purse = Purse(db, 10)
            self.ask(purse=purse, coming=9)
            for coming, spent in ((11, 0), (3, 8), (0, 10)):
                purse.pay("Saaras", spent)
                with self.subTest(coming), self.assertRaisesRegex(SarvamStops, "our own limit is 10. To raise it, change SARVAM_BUDGET"):
                    self.ask(coming=coming, purse=purse)
                self.assertEqual(self.sarvam.decisions, [])

    def test_the_purse(self):
        with closing(open_library(":memory:")) as db:
            purse = Purse(db)
            purse.check()
            for product, rupees in (("Saaras", 5), ("Prism", 0.25), ("Saaras", 2.5)):
                purse.pay(product, rupees)
            self.assertEqual((purse.spent(), purse.by_product()), (7.75, [("Saaras", 7.5), ("Prism", 0.25)]))
            self.assertRaises(PurseEmpty, purse.check, BUDGET)
        self.assertEqual([limit_from(text) for text in (None, "", "20", "2.5", "0", "a lot", "-5", "nan", "inf")],
                         [BUDGET, BUDGET, 20, 2.5, 0, BUDGET, BUDGET, BUDGET, BUDGET])


class Deciding(unittest.TestCase):
    def test_many_questions_at_once(self):
        sarvam = FakeSarvam(decide=lambda text, question: len(question) / 10)
        door = sarvam.door()
        prism = type(sarvam.prism())(door)
        self.assertEqual(prism.chances("A text", {"a": "One", "b": "Seven"}), {"a": 0.3, "b": 0.5})
        self.assertEqual((len(sarvam.decisions), door.purse.paid), (1, [("Sarvam Prism", 4.0)]))
        self.assertEqual(prism.chances("A text", {}), {})
        self.assertEqual(len(sarvam.decisions), 1)

    def test_one_of_several(self):
        prism = FakeSarvam(decide=lambda text, question, options: {"A": 0.75, "B": 0.25}).prism()
        self.assertEqual(prism.choose("Two clips", "Which one?", {"A": "The first", "B": "The second"}), {"A": 0.75, "B": 0.25})

    def test_answers_in_a_shape_we_do_not_know(self):
        for answer in (None, True, "yes", 1.5, -0.1, float("nan")):
            with self.subTest(answer), self.assertRaisesRegex(SarvamError, "a shape"):
                FakeSarvam(decide=lambda text, question: answer).prism().chances("A text", {"a": "One"})
        with self.assertRaisesRegex(SarvamError, "a shape"):
            FakeSarvam(decide=lambda text, question, options: {"A": 1}).prism().choose("x", "y", {"A": "The first", "B": "The second"})
        for reply in (None, {}, {"answers": {}}, {"answers": {"a": None}, "usage": {"input_tokens": 1}}, {"answers": {"a": {"noul": 1}}}):
            sarvam = FakeSarvam()
            sarvam._decide = lambda question: reply
            with self.subTest(reply), self.assertRaisesRegex(SarvamError, "a shape"):
                sarvam.prism().chances("A text", {"a": "One"})


if __name__ == "__main__":
    unittest.main()
