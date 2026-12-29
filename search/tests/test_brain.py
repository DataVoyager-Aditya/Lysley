import unittest

from brain import MODELS, TEXT, explain, form, many, one_of
from sarvam import SarvamError, SarvamStops
from tests.fakes import FakeSarvam, Raw, in_turn, sarvam_error
from web import WebError

FORM = form(animal=TEXT, sounds=many(one_of("moo", "meow")))
CAT, COW = {"animal": "cat", "sounds": ["meow"]}, {"animal": "Kuh 🐄", "sounds": ["moo"]}
SARVAM, GLM = MODELS
BUSY = sarvam_error(429, "rate_limit_exceeded_error", "Too many requests")
TOO_SLOW = WebError("No answer from api.sarvam.ai after 300 seconds", 408)
NOTHING = Raw("")


class TalkingToTheAI(unittest.TestCase):
    def setUp(self):
        self.waits = []

    def brain(self, *answers):
        self.ai = FakeSarvam(in_turn(*answers))
        self.ai.brain_in_use = self.ai.brain(self.waits.append)
        return self.ai.brain_in_use

    def asked(self):
        """Which models we asked, and if they could think first."""
        return [(one.model, one.thinks_first) for one in self.ai.questions]

    def test_thinking(self):
        self.assertEqual(self.brain(COW).think("Name an animal.", FORM), (COW, SARVAM))
        self.assertEqual(self.ai.questions, [(SARVAM, "Name an animal.", True)])
        self.assertEqual(self.brain(CAT).think("", FORM, quickly=True), (CAT, SARVAM))
        self.assertEqual(self.asked(), [(SARVAM, False)])

    def test_asking_one_model_only(self):
        self.assertEqual(self.brain(CAT).think("", FORM, models=[GLM]), (CAT, GLM))
        with self.assertRaises(SarvamError):
            self.brain(NOTHING, NOTHING, CAT).think("", FORM, models=[SARVAM])
        self.assertEqual(self.asked(), [(SARVAM, True), (SARVAM, False)])
        no_credits = sarvam_error(402)
        with self.assertRaises(SarvamStops):  # so that nobody writes down that this model can't fill in a form
            self.brain(NOTHING, no_credits).think("", FORM, models=[SARVAM])

    def test_our_code_can_send_the_form_back(self):
        remarks = {"cat": "A bigger animal, please.", "Kuh 🐄": None}
        self.assertEqual(self.brain(CAT, COW).think("Name an animal.", FORM, lambda answer: remarks[answer["animal"]])[0], COW)
        for part in ("Name an animal.", '"animal": "cat"', "A bigger animal, please."):
            self.assertIn(part, self.ai.questions[1].task)

    def test_after_three_tries_we_take_what_we_have(self):
        self.assertEqual(self.brain(CAT, CAT, COW).think("Name an animal.", FORM, lambda answer: "No.")[0], COW)
        self.assertEqual(self.ai.questions[2].task.count("No."), 1)  # only the last answer goes back, not all of them

    def test_an_ai_that_gets_lost_in_its_thoughts_answers_without_thinking(self):
        for problem in (NOTHING, TOO_SLOW, sarvam_error(400, "invalid_request_error", "Too long"), WebError("Error 504", 504)):
            with self.subTest(problem):
                self.assertEqual(self.brain(problem, CAT).think("", FORM), (CAT, SARVAM))
                self.assertEqual((self.asked(), self.waits), ([(SARVAM, True), (SARVAM, False)], []))

    def test_an_answer_that_does_not_fit_the_form(self):
        for said in (None, "", "Sorry, no.", '{"animal": "ca', '{"animal": "cat"}', '{"animal": "cat", "sounds": ["woof"]}',
                     '{"animal": "cat", "sounds": ""}', '{"animal": 1, "sounds": []}', '{"animal": "cat", "sounds": [], "age": "4"}',
                     "[]", "null", "}{"):
            with self.subTest(said):
                self.assertEqual(self.brain(Raw(said), Raw(said), CAT).think("", FORM, quickly=True), (CAT, GLM))
                self.assertEqual(self.asked(), [(SARVAM, False), (SARVAM, False), (GLM, False)])
        with self.assertRaisesRegex(SarvamError, "didn't fill in the form") as caught:
            self.brain(Raw(None), *[NOTHING] * 3).think("", FORM)
        self.assertNotIsInstance(caught.exception, SarvamStops)  # the next task may work

    def test_an_answer_that_cannot_be_saved_or_read(self):
        half_an_emoji, only_brackets = '{"animal": "\\ud83d", "sounds": []}', '{"animal": ' + "[" * 100_000 + "}"
        for said in (half_an_emoji, only_brackets):
            self.assertEqual(self.brain(Raw(said), CAT).think("", FORM), (CAT, SARVAM))

    def test_an_answer_in_a_shape_we_do_not_know(self):
        for more in ({"choices": []}, {"choices": None}, {"choices": [{"message": None}]}, {"choices": [{"message": {"content": 5}}]},
                     {"choices": [{"text": "cat"}]}, {"usage": "many"}):
            with self.subTest(more):
                self.assertEqual(self.brain(Raw("", **more), CAT).think("", FORM), (CAT, SARVAM))
        with self.assertRaisesRegex(SarvamError, "a shape that we don't know"):
            self.brain(*[Raw("", choices=None)] * 4).think("", FORM)

    def test_words_around_the_form_do_no_harm(self):
        self.assertEqual(self.brain(Raw('Sure!\n```json\n{"animal": "cat", "sounds": []}\n```')).think("", FORM)[0]["animal"], "cat")

    def test_a_model_that_stays_busy_gives_its_turn_to_the_next(self):
        ai = self.brain(*[BUSY] * 4, CAT, COW)
        self.assertEqual(ai.think("", FORM), (CAT, GLM))
        self.assertEqual((self.asked(), self.waits), ([(SARVAM, True)] * 4 + [(GLM, True)], [3, 15, 40]))
        self.assertEqual(ai.think("", FORM), (COW, SARVAM))  # maybe it has more time for the next question

    def test_when_no_model_answers_everything_stops(self):
        with self.assertRaisesRegex(SarvamStops, "doesn't answer right now.*error 429"):
            self.brain(*[BUSY] * 8).think("", FORM)
        with self.assertRaisesRegex(SarvamError, "didn't fill in the form") as caught:
            self.brain(NOTHING, NOTHING, *[BUSY] * 4).think("", FORM)
        self.assertNotIsInstance(caught.exception, SarvamStops)  # the first one does answer, so the next task may work

    def test_it_pays_for_every_answer(self):
        self.brain(CAT, NOTHING, NOTHING, COW, *[Raw('{"animal": "", "sounds": []}', usage=usage)
                                                 for usage in (None, {"prompt_tokens": None, "completion_tokens": None})])
        for _ in range(4):
            self.ai.brain_in_use.think("", FORM)
        paid = [(model, round(rupees, 4)) for model, rupees in self.ai.brain_in_use.sarvam.purse.paid]
        self.assertEqual(paid, [(SARVAM, 1.25)] * 3 + [(GLM, 1.8), (SARVAM, 0), (SARVAM, 0)])


class Forms(unittest.TestCase):
    def test_explain_adds_a_remark(self):
        self.assertEqual(explain(TEXT, "a name"), {"type": "string", "description": "a name"})
        self.assertEqual(TEXT, {"type": "string"})
