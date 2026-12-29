"""Listens to a recording with Saaras, Sarvam's AI that turns speech into text. It knows 22 Indian languages and English, also mixed.

For a long recording, Sarvam works like a laundry. We say that something is coming, bring it to a place that they name, tell them to
start, ask from time to time if it is ready, and fetch it. We get every word with its time, and make lines of about one sentence.

A minute costs 0.49 rupees. The course maker doesn't need this, because YouTube lets nobody take the sound of its videos.
"""

import time
from dataclasses import dataclass

import web
from languages import language_of
from purse import LISTENING
from sarvam import SarvamError

JOBS = "/speech-to-text/job/v1"
MODEL = "saaras:v4"
NAME = "lesson.aac"
SECONDS_BETWEEN = 5     # before we ask again if it is ready
MOST_QUESTIONS = 360    # half an hour
MOST_TERMS, LONGEST_TERM = 50, 64

ENDS = (".", "?", "!", "।", "॥", "|")
PAUSE = 0.8             # seconds of silence that end a line
FEWEST_WORDS, MOST_WORDS = 4, 30

STRANGE = "Saaras' answer had a shape that we don't know."


@dataclass
class Line:
    """About one sentence."""
    says: str
    starts: float  # seconds from the beginning of the recording
    ends: float


class Ears:
    def __init__(self, sarvam, online=web, wait=time.sleep):
        self.sarvam = sarvam
        self.online = online
        self.wait = wait

    def listen(self, sound, seconds, terms=()):
        """(the lines of a recording, its language).

        sound  an AAC file, as bytes
        terms  words that will probably come up, so that Saaras spells them right
        """
        cost = seconds / 60 * LISTENING
        try:
            job = self.sarvam.ask(JOBS, {"job_parameters": {
                "model": MODEL, "mode": "transcribe", "language_code": "unknown", "timestamp_granularity": "word",
                "keyterms": [term[:LONGEST_TERM] for term in terms][:MOST_TERMS]}}, cost)["job_id"]
            place = self.sarvam.ask(f"{JOBS}/upload-files", {"job_id": job, "files": [NAME]})["upload_urls"][NAME]["file_url"]
            self.online.put_file(place, sound, "audio/aac")
            self.sarvam.ask(f"{JOBS}/{job}/start", {})
            self.sarvam.purse.pay("Saaras", cost)
            result = self._when_ready(job)
            place = self.sarvam.ask(f"{JOBS}/download-files", {"job_id": job, "files": [result]})["download_urls"][result]["file_url"]
            said = self.online.get_json(place)
            return lines_from(said.get("words") or said.get("segments") or []), language_of(said.get("language_code") or "")
        except web.WebError as problem:
            raise SarvamError(f"Something went wrong between us and Saaras. {problem}") from None
        except (KeyError, IndexError, TypeError, AttributeError, ValueError):
            raise SarvamError(STRANGE) from None

    def _when_ready(self, job):
        """Wait until Saaras has finished. Returns the name of the file with the text."""
        for _ in range(MOST_QUESTIONS):
            self.wait(SECONDS_BETWEEN)
            status = self.sarvam.ask(f"{JOBS}/{job}/status")
            if status["job_state"] in ("Completed", "Failed"):
                break
        else:
            raise SarvamError("Saaras needs too long for this recording.")
        part = status["job_details"][0]
        if status["job_state"] == "Failed" or part["state"] != "Success":
            raise SarvamError(f"Saaras couldn't listen to this recording. {part.get('error_message') or ''}".strip())
        return part["outputs"][0]["file_name"]


def lines_from(words):
    """Lines of about one sentence, from a list of words with their times.

    A line ends after a full stop or a pause, or when it gets too long. Sometimes Saaras doesn't know the time of a word. Then we take
    the end of the word before it.
    """
    lines, held, at = [], [], 0.0
    for number, word in enumerate(words):
        says = " ".join(str(word["text"]).split())
        starts = max(at, float(at if word.get("start") is None else word["start"]))
        at = max(starts, float(starts if word.get("end") is None else word["end"]))
        if not says:
            continue
        held.append(Line(says, starts, at))
        following = next((one["start"] for one in words[number + 1:number + 2] if one.get("start") is not None), at)
        long_enough = sum(len(one.says.split()) for one in held) >= FEWEST_WORDS
        if long_enough and (says.endswith(ENDS) or following - at >= PAUSE) or len(held) >= MOST_WORDS:
            lines.append(_joined(held))
            held = []
    return lines + ([_joined(held)] if held else [])


def _joined(words):
    return Line(" ".join(word.says for word in words), round(words[0].starts, 2), round(words[-1].ends, 2))
