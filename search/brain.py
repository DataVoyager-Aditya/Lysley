"""The only file that talks to the AI. It does the thinking and the reading for us, and it is free.

The AI is called Gemma. Google made it and gave it away, so other companies may run it too. We use it
at Cloudflare, which gives everybody 10,000 units a day for free. Cloudflare doesn't keep what we send
and doesn't train an AI with it.

We send a task in words, together with a form. The AI fills in the form and sends it back. Our code
can look it over and ask again with a remark, like a teacher does with homework.
"""

import json
import re
import time

import web
from settings import why_missing

ACCOUNT, TOKEN = "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN"
ADDRESS = "https://api.cloudflare.com/client/v4/accounts/{}/ai/v1/chat/completions"
FREE_UNITS = 10_000  # a day. Cloudflare calls them neurons

# The AIs we use, the best one first. If Cloudflare takes one away, or if it is too busy, the next one gets a turn.
# The numbers are what it costs to read and to write a million tokens, in units. A token is a short piece of a word.
MODELS = {"@cf/google/gemma-4-26b-a4b-it": (9_091, 27_273), "@cf/zai-org/glm-4.7-flash": (5_500, 36_400)}

MOST_TRIES = 3           # how often the AI may hand in one form
WAITS = (5, 25)          # seconds, when a model is too busy
LONGEST_ANSWER = 16_000  # tokens, together with what the AI thinks before it answers

WRONG_ACCOUNT = (f"The {ACCOUNT} in search/.env can't be right. An account ID has 32 characters: digits, and letters from a to f. "
                 "Did the two Cloudflare lines get mixed up?")
WRONG_TOKEN = "Cloudflare doesn't accept the account ID or the token in search/.env. Copy both again: all of it, no spaces."
NOTHING_LEFT = ("Today's free units for the AI are used up. There are new ones at 5:30 in the morning in India, or at the "
                "latest a day after we used them. Run the same command again then: it goes on where it stopped.")
# How Cloudflare says that. Its manual gives the number 3036, but people also get 4006.
SAYS_NOTHING_LEFT = re.compile(r'[cC]ode": (3036|4006)\b|daily free allocation')


class BrainError(Exception):
    """The AI couldn't do this one task."""


class BrainStops(BrainError):
    """Every other task would fail as well: a wrong key, nothing left for today, or no answer."""


class Brain:
    def __init__(self, account, token, post_json=web.post_json, wait=time.sleep):
        self.account = account
        self.token = token
        self.post_json = post_json
        self.wait = wait
        self.units = 0  # what we have used so far

    def think(self, task, form, check=lambda answer: None, quickly=False, only=None):
        """The AI's answer, as a dict in the shape of the form, and the name of the model that gave it.

        check    gets the answer and says in words what is wrong with it, or None. The AI then tries
                 again. After the third try we take what we have.
        quickly  the AI answers at once. Otherwise it thinks first, which is slower and better for hard tasks.
        only     the one model that may answer. Otherwise it is the best one that isn't too busy.
        """
        question = task
        for _ in range(MOST_TRIES):
            answer, model = self._ask(question, form, quickly, [only] if only else MODELS)
            remark = check(answer)
            if remark is None:
                break
            question = f"{task}\n\nYour last answer was:\n{json.dumps(answer, ensure_ascii=False)}\n\n{remark}"
        return answer, model

    def _ask(self, question, form, quickly, models):
        """Ask one model after the other, until one of them fills in the form.

        An AI that thinks first can get lost in its thoughts and hand in nothing. So its second try is without.
        """
        for name, value in ((ACCOUNT, self.account), (TOKEN, self.token)):
            if not value:
                raise BrainStops(f"The AI has to think about this, and for that it needs Cloudflare. {why_missing(name)}")
        if not re.fullmatch("[0-9a-f]{32}", self.account):
            raise BrainStops(WRONG_ACCOUNT)
        troubles = []
        for model in models:
            for thinks_first in (not quickly, False):
                try:
                    return self._send(model, question, form, thinks_first), model
                except BrainError as problem:
                    troubles.append(problem)
        if len(models) == 1:  # the last try decides: a bad form first and then no units left means that it can try again
            raise troubles[-1]
        # If one of them did answer, the next task may work. If none did, it would fail as well.
        raise next((one for one in troubles if not isinstance(one, BrainStops)), troubles[0])

    def _send(self, model, question, form, thinks_first):
        """One question to one model. Returns the form it filled in."""
        for wait in (*WAITS, None):
            try:
                reply = self.post_json(ADDRESS.format(self.account), {
                    "model": model,
                    "messages": [{"role": "user", "content": question}],
                    "response_format": {"type": "json_schema", "json_schema": {"name": "form", "schema": form, "strict": True}},
                    "chat_template_kwargs": {"enable_thinking": thinks_first},
                    "max_completion_tokens": LONGEST_ANSWER,
                }, {"Authorization": f"Bearer {self.token}"})
                break
            except web.WebError as problem:
                if wait is None or not problem.temporary or problem.too_slow or _nothing_left(problem):
                    raise _in_plain_words(problem) from None
                self.wait(wait)
        try:
            used, (reading, writing) = reply.get("usage") or {}, MODELS[model]
            self.units += ((used.get("prompt_tokens") or 0) * reading + (used.get("completion_tokens") or 0) * writing) / 1_000_000
            answer = read_form(reply["choices"][0]["message"]["content"] or "", form)
        except (KeyError, IndexError, TypeError, AttributeError):
            raise BrainError("The AI's answer had a shape that we don't know.") from None
        if answer is None:  # Cloudflare doesn't promise that an answer fits, so we look ourselves
            raise BrainError("The AI didn't fill in the form.")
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


def _nothing_left(problem):
    """True if today's free units are used up."""
    return bool(SAYS_NOTHING_LEFT.search(json.dumps(problem.body)))


def _in_plain_words(problem):
    if problem.status == 401:
        return BrainStops(WRONG_TOKEN)
    if _nothing_left(problem):
        return BrainStops(NOTHING_LEFT)
    if problem.temporary:
        return BrainStops(f"The free AI doesn't answer right now. Try again in a few minutes. ({problem})")
    errors = problem.body.get("errors")
    errors = errors if isinstance(errors, list) else []
    said = " ".join(str(one.get("message") or "") for one in errors if isinstance(one, dict))
    kind = BrainError if problem.status in (400, 413) else BrainStops  # 400 and 413 are about this one question
    return kind(f"{problem}. {said}".strip())
