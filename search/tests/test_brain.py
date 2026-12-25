import unittest

from brain import MODELS, TEXT, Brain, BrainError, BrainStops, explain, form, many, one_of
from tests.fakes import FakeAI, Raw, cloudflare_error, in_turn
from web import WebError

FORM = form(animal=TEXT, sounds=many(one_of("moo", "meow")))
CAT, COW = {"animal": "cat", "sounds": ["meow"]}, {"animal": "Kuh 🐄", "sounds": ["moo"]}
GEMMA, GLM = MODELS
BUSY = cloudflare_error(429, 3040, "Capacity temporarily exceeded, please try again.")
GONE = cloudflare_error(410, 5028, "It was deprecated on 2027-01-15.")
TOO_SLOW = WebError("No answer from api.cloudflare.com after 300 seconds", 408)
NOTHING = Raw("")


class TalkingToTheAI(unittest.TestCase):
    def setUp(self):
        self.waits = []

    def brain(self, *answers):
        self.ai = FakeAI(in_turn(*answers))
        return self.ai.brain(self.waits.append)

    def asked(self):
        """Which models we asked, and if they could think first."""
        return [(one.model, one.thinks_first) for one in self.ai.questions]

    def test_thinking(self):
        self.assertEqual(self.brain(COW).think("Name an animal.", FORM), (COW, GEMMA))
        self.assertEqual(self.ai.questions, [(GEMMA, "Name an animal.", True)])
        self.assertEqual(self.brain(CAT).think("", FORM, quickly=True), (CAT, GEMMA))
        self.assertEqual(self.asked(), [(GEMMA, False)])

    def test_asking_one_model_only(self):
        self.assertEqual(self.brain(CAT).think("", FORM, only=GLM), (CAT, GLM))
        with self.assertRaises(BrainError):
            self.brain(NOTHING, NOTHING, CAT).think("", FORM, only=GEMMA)
        self.assertEqual(self.asked(), [(GEMMA, True), (GEMMA, False)])
        no_units = cloudflare_error(429, 3036)
        with self.assertRaises(BrainStops):  # so that nobody writes down that this model can't fill in a form
            self.brain(NOTHING, no_units).think("", FORM, only=GEMMA)

    def test_our_code_can_send_the_form_back(self):
        remarks = {"cat": "A bigger animal, please.", "Kuh 🐄": None}
        self.assertEqual(self.brain(CAT, COW).think("Name an animal.", FORM, lambda answer: remarks[answer["animal"]])[0], COW)
        for part in ("Name an animal.", '"animal": "cat"', "A bigger animal, please."):
            self.assertIn(part, self.ai.questions[1].task)

    def test_after_three_tries_we_take_what_we_have(self):
        self.assertEqual(self.brain(CAT, CAT, COW).think("Name an animal.", FORM, lambda answer: "No.")[0], COW)
        self.assertEqual(self.ai.questions[2].task.count("No."), 1)  # only the last answer goes back, not all of them

    def test_an_ai_that_gets_lost_in_its_thoughts_answers_without_thinking(self):
        for problem in (NOTHING, TOO_SLOW, cloudflare_error(408, 3007, "Request timeout"), WebError("Error 504", 504)):
            with self.subTest(problem):
                self.assertEqual(self.brain(problem, CAT).think("", FORM), (CAT, GEMMA))
                self.assertEqual((self.asked(), self.waits), ([(GEMMA, True), (GEMMA, False)], []))

    def test_an_answer_that_does_not_fit_the_form(self):
        for said in (None, "", "Sorry, no.", '{"animal": "ca', '{"animal": "cat"}', '{"animal": "cat", "sounds": ["woof"]}',
                     '{"animal": "cat", "sounds": ""}', '{"animal": 1, "sounds": []}', '{"animal": "cat", "sounds": [], "age": "4"}',
                     "[]", "null", "}{"):
            with self.subTest(said):
                self.assertEqual(self.brain(Raw(said), Raw(said), CAT).think("", FORM, quickly=True), (CAT, GLM))
                self.assertEqual(self.asked(), [(GEMMA, False), (GEMMA, False), (GLM, False)])
        with self.assertRaisesRegex(BrainError, "didn't fill in the form") as caught:
            self.brain(Raw(None), *[NOTHING] * 3).think("", FORM)
        self.assertNotIsInstance(caught.exception, BrainStops)  # the next task may work

    def test_an_answer_that_cannot_be_saved_or_read(self):
        half_an_emoji, only_brackets = '{"animal": "\\ud83d", "sounds": []}', '{"animal": ' + "[" * 100_000 + "}"
        for said in (half_an_emoji, only_brackets):
            self.assertEqual(self.brain(Raw(said), CAT).think("", FORM), (CAT, GEMMA))

    def test_an_answer_in_a_shape_we_do_not_know(self):
        for more in ({"choices": []}, {"choices": None}, {"choices": [{"message": None}]}, {"choices": [{"message": {"content": 5}}]},
                     {"choices": [{"text": "cat"}]}, {"usage": "many"}):
            with self.subTest(more):
                self.assertEqual(self.brain(Raw("", **more), CAT).think("", FORM), (CAT, GEMMA))
        with self.assertRaisesRegex(BrainError, "a shape that we don't know"):
            self.brain(*[Raw("", choices=None)] * 4).think("", FORM)

    def test_words_around_the_form_do_no_harm(self):
        self.assertEqual(self.brain(Raw('Sure!\n```json\n{"animal": "cat", "sounds": []}\n```')).think("", FORM)[0]["animal"], "cat")

    def test_a_hiccup(self):
        self.assertEqual(self.brain(BUSY, WebError("No answer"), CAT).think("", FORM), (CAT, GEMMA))
        self.assertEqual((self.asked(), self.waits), ([(GEMMA, True)] * 3, [5, 25]))

    def test_a_model_that_stays_busy_or_is_gone_gives_its_turn_to_the_next(self):
        ai = self.brain(*[BUSY] * 6, CAT, COW)
        self.assertEqual(ai.think("", FORM), (CAT, GLM))
        self.assertEqual(ai.think("", FORM), (COW, GEMMA))  # maybe it has more time for the next question
        self.waits.clear()
        for problem in (GONE, cloudflare_error(404, 3042), cloudflare_error(400, 5007, "No such model"), cloudflare_error(403, 5035)):
            with self.subTest(problem.body):
                self.assertEqual(self.brain(problem, problem, CAT).think("", FORM), (CAT, GLM))
                self.assertEqual(self.waits, [])

    def test_when_no_model_answers_everything_stops(self):
        with self.assertRaisesRegex(BrainStops, "doesn't answer right now.*error 429"):
            self.brain(*[BUSY] * 12).think("", FORM)
        with self.assertRaisesRegex(BrainStops, "doesn't answer right now.*after 300 seconds"):
            self.brain(*[TOO_SLOW] * 4).think("", FORM)
        with self.assertRaisesRegex(BrainStops, "error 410. It was deprecated on"):
            self.brain(*[GONE] * 4).think("", FORM)
        with self.assertRaisesRegex(BrainError, "didn't fill in the form") as caught:
            self.brain(TOO_SLOW, NOTHING, GONE, GONE).think("", FORM)
        self.assertNotIsInstance(caught.exception, BrainStops)  # Gemma does answer, so the next task may work

    def test_when_todays_units_are_used_up_it_says_when_there_are_new_ones(self):
        said = "you have used up your daily free allocation of 10,000 neurons"
        for problem in (cloudflare_error(429, 3036), cloudflare_error(429, 4006), cloudflare_error(429, 1, said),
                        WebError("Error 429", 429, {"internalCode": 4006, "httpCode": 429})):
            with self.subTest(problem.body), self.assertRaisesRegex(BrainStops, "used up. There are new ones at 5:30 in the morning"):
                self.brain(*[problem] * 4).think("", FORM)
        self.assertEqual(self.waits, [])

    def test_problems_that_waiting_cannot_solve(self):
        for problem, kind, words in (
            (cloudflare_error(401, 10000, "Authentication error"), BrainStops, "doesn't accept the account ID or the token"),
            (cloudflare_error(403, 3023, "Service unavailable for account"), BrainStops, "error 403. Service unavailable for account"),
            (cloudflare_error(400, 5006, "The question is too long"), BrainError, "error 400. The question is too long"),
            (cloudflare_error(413, 3006, None), BrainError, "error 413.$"),
            (WebError("Error 400", 400, {"errors": None}), BrainError, "Error 400.$"),
            (WebError("Error 400", 400, {"errors": 7}), BrainError, "Error 400.$"),
            (WebError("Error 400", 400, {"errors": ["no", {"message": 7}]}), BrainError, "Error 400. 7$"),
        ):
            with self.subTest(words), self.assertRaisesRegex(BrainError, words) as caught:
                self.brain(*[problem] * 4).think("", FORM)
            self.assertIs(type(caught.exception), kind)
        self.assertEqual(self.waits, [])

    def test_when_a_line_in_env_is_missing_or_wrong_it_asks_nothing(self):
        ai = FakeAI(in_turn())
        for account, token, words in ((None, "x", "CLOUDFLARE_ACCOUNT_ID|no .env file"), (ai.ACCOUNT, None, "CLOUDFLARE_API_TOKEN|no .env file"),
                                      (ai.TOKEN, ai.ACCOUNT, "two Cloudflare lines get mixed up"), ("a/../b", "x", "can't be right")):
            with self.subTest(words), self.assertRaisesRegex(BrainStops, words):
                Brain(account, token, ai.post_json).think("", FORM)
        self.assertEqual(ai.questions, [])

    def test_it_counts_the_units(self):
        ai = self.brain(CAT, NOTHING, NOTHING, COW, *[Raw('{"animal": "", "sounds": []}', usage=usage)
                                                      for usage in (None, {"prompt_tokens": None, "completion_tokens": None})])
        ai.think("", FORM)
        self.assertAlmostEqual(ai.units, 909.1 + 272.73)  # 100,000 tokens read and 10,000 written
        ai.think("", FORM)
        self.assertAlmostEqual(ai.units, 3 * (909.1 + 272.73) + 550 + 364)
        ai.think("", FORM)  # Cloudflare may leave the numbers out
        ai.think("", FORM)
        self.assertAlmostEqual(ai.units, 3 * (909.1 + 272.73) + 550 + 364)


class Forms(unittest.TestCase):
    def test_explain_adds_a_remark(self):
        self.assertEqual(explain(TEXT, "a name"), {"type": "string", "description": "a name"})
        self.assertEqual(TEXT, {"type": "string"})
