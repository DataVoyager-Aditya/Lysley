"""The door to Sarvam. Every product we use shares the same budget and error handling.

  brain.py      Sarvam 105B thinks and writes. GLM 5.3 Flash from Sarvam's Token Factory looks for mistakes
  prism.py      Sarvam Prism decides: yes or no, or one of several, and how sure it is
  ears.py       Saaras listens and writes down every word, with its time
"""

import time

import web
from credentials import APIKeys
from purse import PurseEmpty
from settings import why_missing

KEY = "SARVAM_API_KEY"
HOME = "https://api.sarvam.ai"
WAITS = (3, 15, 40)  # seconds, when Sarvam is busy or we were too fast. Its limits count per minute

NOTHING_LEFT = "The credits at Sarvam are used up. Look at indus.sarvam.ai."
WRONG_KEY = f"Sarvam doesn't accept the {KEY} in search/.env. Copy it again: all of it, no spaces."


class SarvamError(Exception):
    """Sarvam couldn't do this one task."""


class SarvamStops(SarvamError):
    """Every other task would fail as well: a wrong key, no credits, or no answer."""


class Sarvam:
    def __init__(self, key, purse, online=web, wait=time.sleep):
        self.keys = APIKeys(key)
        self.purse = purse
        self.online = online
        self.wait = wait

    def ask(self, path, data=None, coming=0):
        """Send data to one of Sarvam's addresses and return the answer. Without data, we only look something up.

        coming  what this will cost, in rupees, if we know it before
        """
        if not self.keys:
            raise SarvamStops(f"For this, we need Sarvam. {why_missing(KEY)}")
        if data is not None:
            try:
                self.purse.check(coming)
            except PurseEmpty as problem:
                raise SarvamStops(str(problem)) from None
        def send(key):
            headers = {"api-subscription-key": key}
            if data is None:
                return self.online.get_json(HOME + path, headers=headers)
            return self.online.post_json(HOME + path, data, headers)

        for wait in (*WAITS, None):
            try:
                return self.keys.request(send, _key_rejected)
            except web.WebError as problem:
                if wait is None or not problem.temporary or problem.too_slow or _no_credits(problem):
                    raise _in_plain_words(problem) from None
                self.wait(wait)


def _key_rejected(problem):
    if _no_credits(problem):
        return False
    error = problem.body.get("error")
    code = str(error.get("code") or "").casefold() if isinstance(error, dict) else ""
    return problem.status == 401 or (problem.status == 403 and code in {"invalid_api_key_error", "api_key_expired", "api_key_expired_error"})


def _no_credits(problem):
    error = problem.body.get("error")
    return problem.status == 402 or isinstance(error, dict) and error.get("code") == "insufficient_quota_error"


def _in_plain_words(problem):
    error = problem.body.get("error")
    said = str(error.get("message") or "") if isinstance(error, dict) else str(error or problem.body.get("message") or "")
    if problem.status in (401, 403):
        return SarvamStops(WRONG_KEY)
    if _no_credits(problem):
        return SarvamStops(NOTHING_LEFT)
    if problem.temporary and not problem.too_slow:
        return SarvamStops(f"Sarvam doesn't answer right now. Try again in a few minutes. ({problem}. {said})")
    return SarvamError(f"{problem}. {said}".strip())
