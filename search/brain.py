"""Asks the two AIs that think and write. Both run at Sarvam.

  sarvam-105b   Sarvam's own large model, made for Indian languages. It does nearly everything here
  glm5.3-flash  an open model that Sarvam runs in its Token Factory. It looks for mistakes in what the first one wrote (facts.py), because
                two models rarely make the same mistake, and it steps in when the first one is too busy

We send a task in words, together with a form. The AI fills in the form and sends it back. Our code can look it over and ask again
with a remark, like a teacher does with homework.

Sarvam can force an answer into a form, but then Sarvam 105B doesn't think, whatever we ask for. We found this out in December 2026: with a
form it got a small sum wrong, and without one it got it right. So if an AI shall think first, we only describe the form in words.
"""

import json

from purse import READING_AND_WRITING
from sarvam import SarvamError, SarvamStops

PATH = "/v2/chat/completions"
MODELS = ("sarvam-105b", "glm5.3-flash")  # the first one that isn't too busy gets the task
SECOND_OPINION = MODELS[::-1]        # for looking at what the first one wrote

MOST_TRIES = 3           # how often the AI may hand in one form
LEAST_THINKING = {"sarvam-105b": "none", "glm5.3-flash": "low"}  # GLM can't do without
LONGEST_ANSWER = 16_000  # tokens, together with what the AI thinks before it answers

IN_WORDS = "Answer only with one JSON object, without any other text. It has to fit this JSON Schema:\n"


class Brain:
    def __init__(self, sarvam):
        self.sarvam = sarvam

    def think(self, task, form, check=lambda answer: None, quickly=False, models=MODELS):
        """The AI's answer, as a dict in the shape of the form, and the name of the model that gave it.

        check    gets the answer and says in words what is wrong with it, or None. The AI then tries
                 again. After the third try we take what we have.
        quickly  the AI answers at once. Otherwise it thinks first, which is slower and better for hard tasks.
        models   who may answer: the first one of them that isn't too busy.
        """
        question = task
        for _ in range(MOST_TRIES):
            answer, model = self._ask(question, form, quickly, models)
            remark = check(answer)
            if remark is None:
                break
            question = f"{task}\n\nYour last answer was:\n{json.dumps(answer, ensure_ascii=False)}\n\n{remark}"
        return answer, model

    def _ask(self, question, form, quickly, models):
        """Ask one model after the other, until one of them fills in the form.

        An AI that thinks first can get lost in its thoughts, or forget the form. So its second try is without.
        """
        troubles = []
        for model in models:
            for thinks_first in (not quickly, False):
                try:
                    return self._send(model, question, form, thinks_first), model
                except SarvamStops as problem:  # asking the same model again wouldn't help
                    troubles.append(problem)
                    break
                except SarvamError as problem:
                    troubles.append(problem)
        if len(models) == 1:  # the last try decides: a bad form first and then no credits left means that everything has to stop
            raise troubles[-1]
        # If one of them did answer, the next task may work. If none did, it would fail as well.
        raise next((one for one in troubles if not isinstance(one, SarvamStops)), troubles[0])

    def _send(self, model, question, form, thinks_first):
        """One question to one model. Returns the form it filled in."""
        task = {"model": model, "max_tokens": LONGEST_ANSWER}
        if thinks_first:
            task["messages"] = [{"role": "user", "content": f"{question}\n\n{IN_WORDS}{json.dumps(form, ensure_ascii=False)}"}]
            task["reasoning_effort"] = "high"
        else:
            task["messages"] = [{"role": "user", "content": question}]
            task["response_format"] = {"type": "json_schema", "json_schema": {"name": "form", "schema": form, "strict": True}}
            task["reasoning_effort"] = LEAST_THINKING[model]
        reply = self.sarvam.ask(PATH, task)
        try:
            used, (reading, writing) = reply.get("usage") or {}, READING_AND_WRITING[model]
            self.sarvam.purse.pay(model, ((used.get("prompt_tokens") or 0) * reading
                                          + (used.get("completion_tokens") or 0) * writing) / 1_000_000)
            answer = read_form(reply["choices"][0]["message"]["content"] or "", form)
        except (KeyError, IndexError, TypeError, AttributeError):
            raise SarvamError("The AI's answer had a shape that we don't know.") from None
        if answer is None:
            raise SarvamError("The AI didn't fill in the form.")
        return answer


# A form is a JSON Schema: a standard way to say which parts an answer has. These make one.

TEXT = {"type": "string"}


def form(**parts):
    """A form with these parts. All of them must be filled in, and the AI can't add others."""
    return {"type": "object", "properties": parts, "required": list(parts), "additionalProperties": False}


def many(part):
    return {"type": "array", "items": part}


def one_of(*choices):
    return {"type": "string", "enum": list(choices)}


def explain(part, words):
    """The same part, with a remark for the AI about what belongs in it."""
    return {**part, "description": words}


def read_form(said, form):
    """The form in what an AI said, or None if it isn't filled in the right way."""
    try:
        answer = json.loads(said[said.find("{"):said.rfind("}") + 1])
        json.dumps(answer, ensure_ascii=False).encode()  # half an emoji can't be saved
    except (ValueError, RecursionError):  # it isn't JSON, or it is only brackets inside brackets
        return None
    return answer if _fits(answer, form) else None


def _fits(answer, form):
    """True if every part of the form is there and nothing else."""
    if form["type"] == "object":
        return isinstance(answer, dict) and set(answer) == set(form["properties"]) and all(
            _fits(answer[name], part) for name, part in form["properties"].items())
    if form["type"] == "array":
        return isinstance(answer, list) and all(_fits(one, form["items"]) for one in answer)
    return isinstance(answer, str) and answer in form.get("enum", [answer])
