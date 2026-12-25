"""The only file that talks to Gemini, Google's own AI. It watches videos for us, and it does nothing else.

Gemini is the only AI we know that can open a YouTube link, because both belong to Google. We send the link, which
minutes to watch, a task in words and a form. Gemini fills in the form and sends it back.

Three rules:

- Gemini only opens public YouTube videos, with the function that Google made for it. MAY_WATCH switches it off.
- Nothing about a learner ever goes to Gemini. On the free plan, Google learns from what we send, and people may read it.
- Gemini only works for the app for adults. Google forbids it in apps that under-18s are likely to use.
"""

import time

import web
from brain import read_form
from settings import why_missing

KEY = "GEMINI_API_KEY"
ADDRESS = "https://generativelanguage.googleapis.com/v1beta/interactions"
REVISION = "2026-05-20"  # the version of this address that we know. Google's own examples send it along

# The switch for watching. Google offers this function to everybody: aistudio.google.com/docs/video-understanding. The founders
# switched it on for our own trials on 24 Dec 2026. YouTube hasn't told us yet if an app may use it for its learners. Letter 3 in
# docs/letters.md asks that before launch. If YouTube says no, set this to False: then no video is opened any more.
MAY_WATCH = True

# The first one watches. Another one takes the second look, so that nobody checks their own work. If one is busy, gone or has
# answered enough questions for today, the next one gets a turn. Google shows how many are free only inside AI Studio. Others
# report 500 a day for the small models, called "lite", and 20 for the big one (December 2026).
MODELS = ("gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.1-flash-lite")

PICTURES_A_SECOND = 1  # how often Gemini looks at the screen. This is Google's normal speed
WAITS = (20, 70)       # seconds, when a model is busy. Some limits count per minute, so the second wait is longer than one
LONGEST_ANSWER = 65_536  # tokens, the most that these models can write

SWITCHED_OFF = "Watching is switched off. The switch is MAY_WATCH in search/eyes.py."
WRONG_KEY = f"Google doesn't accept the {KEY} in search/.env. Copy it again: all of it, no spaces."
OTHER_KEY = f"The {KEY} in search/.env is a key for something else. Gemini needs a key of its own, from aistudio.google.com/apikey."
NOT_VERIFIED = "Google wants to verify the project of the Gemini key with a phone first: aistudio.google.com/docs/verification."
BLOCKED_KEY = f"Google has blocked the {KEY} in search/.env. Look at aistudio.google.com/apikey, and make a new one."
NOTHING_LEFT = "Gemini has answered all the free questions of today. There are new ones at midnight in California."
GONE = "Google doesn't have these Gemini models any more. Put new ones into MODELS in search/eyes.py."


class EyesError(Exception):
    """Gemini couldn't do this one task. Perhaps it can't open this video."""


class EyesBusy(EyesError):
    """No model has answered. That may be because of this video, or because Gemini is down. The next video will show it."""


class EyesStop(EyesError):
    """Every other video would fail as well."""


class _NoMoreToday(EyesError):
    """This model has nothing to do with it any more. Perhaps another one has."""


class Eyes:
    def __init__(self, key, watch_time, post_json=web.post_json, wait=time.sleep):
        self.key = key
        self.watch_time = watch_time  # counts the hours of today (quota.py)
        self.post_json = post_json
        self.wait = wait
        self.done_for_today = {}      # models that won't answer any more in this run, and why
        self.tokens = 0               # what Gemini has read and written so far, in short pieces of words, pictures and sound

    def check(self):
        """Stop if we may not watch, or can't."""
        if not MAY_WATCH:
            raise EyesStop(SWITCHED_OFF)
        if not self.key:
            raise EyesStop(f"To watch videos, the AI needs Gemini. {why_missing(KEY)}")

    def watch(self, video, start, end, task, form, not_by=()):
        """What Gemini says about some minutes of a YouTube video, and the name of the model that watched them.

        start, end  seconds from the beginning of the video
        not_by      the models that must not do this
        """
        self.check()
        models = [model for model in MODELS if model not in not_by]
        if not models:
            raise EyesError("There is no other model that could look at this.")
        self.watch_time.check(end - start)
        troubles, waits = [], WAITS
        for model in models:
            if model not in self.done_for_today:
                try:
                    return self._send(model, video, start, end, task, form, waits), model
                except EyesStop:
                    raise
                except EyesError as problem:
                    troubles.append(problem)
                    if isinstance(problem, EyesBusy):
                        waits = ()  # we have waited long enough
        if all(model in self.done_for_today for model in models):
            raise EyesStop(GONE if all(self.done_for_today[model] == GONE for model in models) else NOTHING_LEFT)
        about_this_video = [problem for problem in troubles if type(problem) is EyesError]
        raise about_this_video[0] if about_this_video else next(problem for problem in troubles if isinstance(problem, EyesBusy))

    def _send(self, model, video, start, end, task, form, waits):
        """One question to one model. Returns the form it filled in."""
        question = {
            "model": model,
            "store": False,  # Google needn't keep it for us
            "generation_config": {"thinking_level": "low", "max_output_tokens": LONGEST_ANSWER},
            "input": [
                {"type": "text", "text": task},
                {"type": "video", "uri": f"https://www.youtube.com/watch?v={video}",
                 "processing": {"type": "static", "start_offset": f"{start}s", "end_offset": f"{end}s", "fps": PICTURES_A_SECOND}},
            ],
            "response_format": {"type": "text", "mime_type": "application/json", "schema": form},
        }
        for wait in (*waits, None):
            try:
                reply = self.post_json(ADDRESS, question, {"x-goog-api-key": self.key, "Api-Revision": REVISION})
                break
            except web.WebError as problem:
                codes, message = _what_google_said(problem)
                gone = problem.status == 404 and "model" in message.lower()
                if gone or "per day" in message or "quota_exceeded" in codes and "per minute" not in message:
                    self.done_for_today[model] = GONE if gone else NOTHING_LEFT
                    raise _NoMoreToday(message) from None
                if wait is None or not problem.temporary or problem.too_slow:
                    raise _in_plain_words(problem, codes, message) from None
                self.wait(wait)
        try:
            self.tokens += reply["usage"]["total_tokens"]
            self.watch_time.note(end - start)  # it has watched, even if we can't use its answer
            said = "".join(part["text"] for step in reply["steps"] if step["type"] == "model_output"
                           for part in step["content"] if part["type"] == "text")
            if reply["status"] != "completed":
                raise EyesError(f"Gemini didn't get to the end of its answer ({reply['status']}).")
        except (KeyError, TypeError):
            raise EyesError("Gemini's answer had a shape that we don't know.") from None
        answer = read_form(said, form)
        if answer is None:
            raise EyesError("Gemini didn't fill in the form.")
        return answer


def _what_google_said(problem):
    """The codes and the message in Google's error. A wrong key comes back in an older shape, with the code in "details"."""
    error = problem.body.get("error")
    error = error if isinstance(error, dict) else {}
    details = [one for one in error.get("details") or [] if isinstance(one, dict)]
    return {str(error.get("code")), *(str(one.get("reason")) for one in details)}, str(error.get("message") or "")


def _in_plain_words(problem, codes, message):
    if problem.status == 401 or codes & {"API_KEY_INVALID", "authentication"}:
        return EyesStop(WRONG_KEY)
    if "API_KEY_SERVICE_BLOCKED" in codes:
        return EyesStop(OTHER_KEY)
    if "CONSUMER_SUSPENDED" in codes:
        return EyesStop(BLOCKED_KEY)
    if "FREE_TIER_VERIFICATION_REQUIRED" in codes or "FREE_TIER_VERIFICATION_REQUIRED" in message:
        return EyesStop(NOT_VERIFIED)
    return (EyesBusy if problem.temporary else EyesError)(f"{problem}. {message}".strip())
