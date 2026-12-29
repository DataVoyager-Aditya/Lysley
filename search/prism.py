"""Sarvam Prism, a small AI that decides. It doesn't write. It says how likely each answer is, from 0 to 1.

That suits a judge better than an AI that writes: we see how sure it is, we choose ourselves where "yes" begins, and one
question costs a small part of a paisa. It reads the text once, however many questions we ask about it.
"""

from purse import DECIDING
from sarvam import SarvamError

PATH = "/v2/systemone"
MODEL = "sarvam-prism"
YES = 0.5  # from here on, an answer counts as yes


class Prism:
    def __init__(self, sarvam):
        self.sarvam = sarvam

    def chances(self, text, questions):
        """How likely each answer is yes: {name of the question: 0 to 1}.

        questions  {name: the question}
        """
        answers = self._decide(text, {name: {"type": "noul", "instructions": question} for name, question in questions.items()})
        return {name: _chance(answers[name].get("noul")) for name in questions}

    def choose(self, text, question, options):
        """How likely each option is the right one: {option: 0 to 1}.

        options  {option: when it is the right one}
        """
        answer = self._decide(text, {"one": {"type": "choice", "instructions": question, "criteria": options}})["one"]
        chances = answer.get("probabilities")
        if not isinstance(chances, dict) or set(chances) != set(options):
            raise SarvamError("Prism's answer had a shape that we don't know.")
        return {option: _chance(chances[option]) for option in options}

    def _decide(self, text, questions):
        if not questions:
            return {}
        reply = self.sarvam.ask(PATH, {"model": MODEL, "state": text, "questions": questions})
        try:
            self.sarvam.purse.pay("Sarvam Prism", reply["usage"]["input_tokens"] * DECIDING / 1_000_000)
            return {name: dict(reply["answers"][name]) for name in questions}
        except (KeyError, TypeError, ValueError):
            raise SarvamError("Prism's answer had a shape that we don't know.") from None


def _chance(number):
    if isinstance(number, bool) or not isinstance(number, (int, float)) or not 0 <= number <= 1:
        raise SarvamError("Prism's answer had a shape that we don't know.")
    return number
