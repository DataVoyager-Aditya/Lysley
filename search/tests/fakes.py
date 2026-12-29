"""Stand-ins for Sarvam and YouTube: the same questions and the same shapes of answers, but no internet.

They are as strict as the real ones. A question that the real ones would refuse makes the test fail. The shapes come from Sarvam's own
description of its API (docs.sarvam.ai/openapi/apis.json) and from real answers of YouTube, both of December 2026.
"""

import json
import re
from collections import namedtuple

import web
from brain import IN_WORDS, MODELS, Brain
from languages import LANGUAGES
from prism import Prism
from sarvam import Sarvam
from youtube import seconds_long

SARVAM, STORE = "https://api.sarvam.ai", "https://sarvamfiles.blob.core.windows.net/jobs"
LANGUAGE_CODES = {"bn-IN", "en-IN", "gu-IN", "hi-IN", "kn-IN", "ml-IN", "mr-IN", "od-IN", "pa-IN", "ta-IN", "te-IN"}


def in_turn(*answers):
    """For a stand-in that gives these answers one after the other."""
    answers = list(answers)
    return lambda *task: answers.pop(0)


def nothing_wrong(task):
    """What GLM says if it finds no mistake in a text (facts.py): it hands in the same text again."""
    text = task.split("exactly\nwhat it says.\n\n")[1].split("\n\nGo through it line by line")[0]
    return {"mistakes": [], "corrected": json.loads(text)}


def translated(task):
    """What Sarvam 105B hands in for a translation (tongues.py): "hi: " and the English line, if it is into Hindi."""
    language = re.match(r"Put these lines of a lesson into (\w+),", task)[1]
    code = next(code for code, (name, *_) in LANGUAGES.items() if name == language)
    return {number: f"{code}: {line}" for number, line in json.loads(task[task.rindex("\n{\n"):]).items()}


def sarvam_error(status, code="", message=""):
    """An error, in the shape Sarvam sends it."""
    return web.WebError(f"api.sarvam.ai answered with error {status}", status,
                        {"error": {"message": message, "code": code, "request_id": "20261226_1"}})


class Pocket:
    """A purse that is never empty."""

    def __init__(self):
        self.paid = []

    def check(self, coming=0):
        assert coming >= 0

    def pay(self, product, rupees):
        assert rupees >= 0
        self.paid.append((product, rupees))

    def spent(self):
        return sum(rupees for _, rupees in self.paid)


Question = namedtuple("Question", "model task thinks_first")


class FakeSarvam:
    """
    answer  for the AIs that write: gets the task and returns the form, filled in, or an error to raise
    decide  for Prism: gets the text and one question, and returns how likely "yes" is. For a choice, it also gets the options
            and returns how likely each one is
    """

    KEY = "sarvam key"

    def __init__(self, answer=None, decide=None):
        self.answer = answer
        self.decide = decide or (lambda text, question: 1.0)
        self.questions, self.decisions = [], []
        self.problems = []      # errors to raise first, one for each time we ask
        self.says = {}          # the sound that somebody brings to Saaras -> what is said in it, or an error message
        self.jobs = {}
        self.polls = 2          # how often Saaras says that it isn't ready yet

    def door(self, purse=None, wait=lambda seconds: None):
        return Sarvam(self.KEY, purse or Pocket(), self, wait)

    def brain(self, wait=lambda seconds: None):
        return Brain(self.door(wait=wait))

    def prism(self):
        return Prism(self.door())

    # The internet, as web.py shows it to us

    def get_json(self, address, parameters=None, headers=None):
        assert parameters is None
        if address.startswith(STORE):
            assert not headers, "our key is only for Sarvam itself"
            job = re.fullmatch(rf"{STORE}/(\w+)/0\.json\?sig=down", address)[1]
            assert self.jobs[job]["state"] == "Completed"
            return self.jobs[job]["result"]
        job = re.fullmatch(rf"{SARVAM}/speech-to-text/job/v1/(\w+)/status", address)[1]
        self._door(headers)
        return self._status(self.jobs[job], job)

    def post_json(self, address, question, headers=None):
        self._door(headers)
        json.dumps(question)
        path = address.removeprefix(SARVAM)
        if path == "/v2/chat/completions":
            return self._write(question)
        if path == "/v2/systemone":
            return self._decide(question)
        return self._listen(path, question)

    def put_file(self, address, data, kind):
        job = re.fullmatch(rf"{STORE}/(\w+)/lesson\.aac\?sig=up", address)[1]
        assert kind == "audio/aac" and isinstance(data, bytes) and data
        assert self.jobs[job]["state"] == "waits for the file"
        self.jobs[job].update(sound=data, state="has the file")

    def _door(self, headers):
        assert headers == {"api-subscription-key": self.KEY}
        if self.problems:
            problem = self.problems.pop(0)
            if problem:
                raise problem

    # The AIs that write

    def _write(self, question):
        assert set(question) - {"reasoning_effort", "response_format"} == {"model", "messages", "max_tokens"}
        assert question["model"] in MODELS
        assert question["max_tokens"] == 16_000  # Sarvam's own limit is 2,048, and an AI that thinks may never get to the answer
        message, = question["messages"]
        assert set(message) == {"role", "content"} and message["role"] == "user"
        effort = question["reasoning_effort"]
        assert effort in {"sarvam-105b": ("none", "high"), "glm5.3-flash": ("low", "high")}[question["model"]]  # GLM refuses "none"
        if effort == "high":  # with a "response_format", the real ones answer at once, whatever the effort is
            assert "response_format" not in question
            task, _, schema = message["content"].rpartition("\n\n" + IN_WORDS)
            schema = json.loads(schema)
        else:
            task, wanted = message["content"], question["response_format"]
            assert set(wanted) == {"type", "json_schema"} and wanted["type"] == "json_schema"
            assert set(wanted["json_schema"]) == {"name", "schema", "strict"} and wanted["json_schema"]["strict"] is True
            schema = wanted["json_schema"]["schema"]
        good_form(schema)

        self.questions.append(Question(question["model"], task, effort == "high"))
        answer = self.answer(task)
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, Raw):
            return answer.reply
        fits(answer, schema)
        return Raw(json.dumps(answer, ensure_ascii=False)).reply

    # Prism

    def _decide(self, question):
        assert set(question) == {"model", "state", "questions"} and question["model"] == "sarvam-prism"
        assert question["state"].strip() and question["questions"]
        self.decisions.append((question["state"], question["questions"]))
        answers = {}
        for name, one in question["questions"].items():
            assert one["instructions"].strip()
            if one["type"] == "noul":
                assert set(one) == {"type", "instructions"}
                answers[name] = {"type": "noul", "noul": self.decide(question["state"], one["instructions"])}
            else:
                assert set(one) == {"type", "instructions", "criteria"} and one["type"] == "choice" and len(one["criteria"]) > 1
                chances = self.decide(question["state"], one["instructions"], one["criteria"])
                best = max(chances, key=chances.get)
                answers[name] = {"type": "choice", "choice": best, "confidence": chances[best], "probabilities": chances}
        return {"model": "sarvam-prism", "answers": answers, "usage": {"input_tokens": 1_000_000, "output_tokens": 0}}

    # Saaras

    def _listen(self, path, question):
        way = path.removeprefix("/speech-to-text/job/v1")
        if way == "":
            assert set(question) == {"job_parameters"}
            wanted = question["job_parameters"]
            assert set(wanted) == {"model", "mode", "language_code", "timestamp_granularity", "keyterms"}
            assert (wanted["model"], wanted["mode"], wanted["timestamp_granularity"]) == ("saaras:v4", "transcribe", "word")
            assert wanted["language_code"] in LANGUAGE_CODES | {"unknown"}
            assert len(wanted["keyterms"]) <= 50 and all(0 < len(term) <= 64 for term in wanted["keyterms"])
            job = f"job{len(self.jobs) + 1}"
            self.jobs[job] = {"state": "new", "polls": self.polls, "terms": wanted["keyterms"]}
            return {"job_id": job, "storage_container_type": "Azure", "job_parameters": wanted, "job_state": "Accepted"}
        if way == "/upload-files":
            job, = self._of(question, "lesson.aac", "new", "waits for the file")
            return {"job_id": job, "job_state": "Accepted", "storage_container_type": "Azure",
                    "upload_urls": {"lesson.aac": {"file_url": f"{STORE}/{job}/lesson.aac?sig=up", "file_metadata": None}}}
        if way == "/download-files":
            job, = self._of(question, "0.json", "Completed", "Completed")
            return {"job_id": job, "job_state": "Completed", "storage_container_type": "Azure",
                    "download_urls": {"0.json": {"file_url": f"{STORE}/{job}/0.json?sig=down", "file_metadata": None}}}
        job = re.fullmatch(r"/(\w+)/start", way)[1]
        assert question == {} and self.jobs[job]["state"] == "has the file"
        self.jobs[job]["state"] = "Running"
        return self._status(self.jobs[job], job)

    def _of(self, question, file, before, after):
        assert question == {"job_id": question["job_id"], "files": [file]}
        assert self.jobs[question["job_id"]]["state"] == before
        self.jobs[question["job_id"]]["state"] = after
        return [question["job_id"]]

    def _status(self, job, name):
        answer, detail = {"job_id": name, "storage_container_type": "Azure", "created_at": "", "updated_at": ""}, []
        if job["state"] == "Running":
            job["polls"] -= 1
            if job["polls"] < 0:
                said = self.says[job["sound"]]
                bad = isinstance(said, str)
                job.update(state="Failed" if bad else "Completed", result=None if bad else {"request_id": "1", "transcript": "", **said})
        if job["state"] in ("Completed", "Failed"):
            bad = job["state"] == "Failed"
            detail = [{"inputs": [{"file_name": "lesson.aac", "file_id": "0"}], "state": "API Error" if bad else "Success",
                       "outputs": None if bad else [{"file_name": "0.json", "file_id": "0"}],
                       "error_message": self.says[job["sound"]] if bad else "", "exception_name": None}]
        return {**answer, "job_state": job["state"], "job_details": detail, "total_files": 1}


class Raw:
    """An answer of an AI that writes, just as Sarvam sends it."""

    def __init__(self, said, **more):
        self.reply = {"id": "chatcmpl-1", "object": "chat.completion", "created": 1, "model": "one of them", "choices": [
            {"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": said, "reasoning_content": "Hm. {"}}],
            "usage": {"prompt_tokens": 100_000, "completion_tokens": 10_000, "total_tokens": 110_000}, **more}


def said(*words, language="hi-IN", seconds=0.4, begin=0.0):
    """What Saaras writes about a recording: every word with its time. A number between the words is a pause, in seconds."""
    found, at = [], begin
    for word in words:
        if isinstance(word, str):
            found.append({"text": word, "start": round(at, 2), "end": round(at + seconds, 2)})
        at += seconds if isinstance(word, str) else word
    return {"language_code": language, "words": found}


def video(title="How to thread a sewing machine", channel="A Teacher", length="PT10M", description="", language="", **status):
    """One video, in the shape YouTube sends it."""
    said = {"defaultAudioLanguage": language} if language else {}  # YouTube leaves it out if the owner said nothing
    return {
        "snippet": {"title": title, "description": description, "channelId": "UC1", "channelTitle": channel, "liveBroadcastContent": "none", **said},
        "contentDetails": {"duration": length, "caption": "false", "contentRating": {}},
        "status": {"uploadStatus": "processed", "privacyStatus": "public", "embeddable": True, "madeForKids": False, **status},
        "statistics": {"viewCount": "1", "likeCount": "1"},
    }


def youtube_error(status, code="", message=""):
    """An error, in the shape Google sends it. Codes IN_CAPITALS come in another list than the rest."""
    errors, details = [{"reason": "someReason"}], [{"@type": "Help"}]
    (details if code.isupper() else errors).append({"reason": code})
    return web.WebError(f"youtube.googleapis.com answered with error {status}", status,
                        {"error": {"message": message, "errors": errors, "details": details}})


class FakeYouTube:
    KEY = "youtube key"

    def __init__(self):
        self.videos = {}    # id -> video(...)
        self.searches = {}  # words -> the ids that it finds
        self.problems = []  # errors to raise first, one for each call
        self.calls = []     # (method, parameters)

    def get_json(self, address, parameters=None, headers=None):
        method = address.removeprefix("https://youtube.googleapis.com/youtube/v3/")
        assert headers == {"X-Goog-Api-Key": self.KEY} and self.KEY not in str(parameters), "our key travels in a header"
        self.calls.append((method, parameters))
        if self.problems:
            raise self.problems.pop(0)
        return _only(_paths(parameters["fields"]), {"search": self._search, "videos": self._facts}[method](parameters))

    def _search(self, asked):
        assert set(asked) == {"part", "type", "q", "maxResults", "relevanceLanguage", "regionCode", "videoDuration", "videoEmbeddable",
                              "videoSyndicated", "safeSearch", "fields"}
        assert (asked["part"], asked["type"], asked["videoEmbeddable"], asked["safeSearch"]) == ("snippet", "video", "true", "strict")
        assert asked["q"].strip() and 0 < asked["maxResults"] <= 50 and len(asked["relevanceLanguage"]) == 2
        shortest, longest = {"any": (0, 1e9), "short": (0, 240), "medium": (240, 1200), "long": (1200, 1e9)}[asked["videoDuration"]]
        found = [one for one in self.searches.get(asked["q"], []) if one not in self.videos
                 or shortest <= seconds_long(self.videos[one]["contentDetails"]["duration"]) <= longest]
        return {"items": [{"id": {"kind": "youtube#video", "videoId": one}} for one in found[:asked["maxResults"]]]} if found else {}

    def _facts(self, asked):
        assert set(asked) == {"part", "id", "fields"}
        ids, parts = asked["id"].split(","), asked["part"].split(",")
        assert 0 < len(ids) <= 50 and len(set(ids)) == len(ids)
        return {"items": [{"id": one, **{part: self.videos[one][part] for part in parts}} for one in ids if one in self.videos]}


def _paths(fields):
    """The parts that "fields" names: "items(id,snippet/title)" names items/id and items/snippet/title."""
    named, groups = [], [""]
    for piece in re.findall(r"[\w/]+|[()]", fields):
        if piece == "(":
            groups.append(named.pop() + "/")
        elif piece == ")":
            groups.pop()
        else:
            named.append(groups[-1] + piece)
    assert groups == [""], "a bracket is missing in fields"
    return named


def _only(named, answer, above=""):
    """What YouTube does with "fields": it sends the parts we name and leaves out the rest."""
    if isinstance(answer, list):
        return [_only(named, one, above) for one in answer]
    kept = {}
    for name, part in answer.items():
        path = above + name
        if path in named:
            kept[name] = part
        elif any(other.startswith(path + "/") for other in named):
            kept[name] = _only(named, part, path + "/")
    return kept


def good_form(form):
    """The parts of JSON Schema that we use. More of them could be too much for the model."""
    allowed = {"object": {"properties", "required", "additionalProperties"}, "array": {"items"}, "string": {"enum"}}
    assert set(form) <= allowed[form["type"]] | {"type", "description"}, f"not allowed in a form: {set(form)}"
    if form["type"] == "object":
        assert form["additionalProperties"] is False and set(form["required"]) == set(form["properties"])
        for part in form["properties"].values():
            good_form(part)
    elif form["type"] == "array":
        good_form(form["items"])


def fits(answer, form):
    """What a test hands in must fit the form. If it shouldn't, use Raw."""
    kind = {"object": dict, "array": list, "string": str}[form["type"]]
    assert isinstance(answer, kind), f"{answer!r} is not a {form['type']}"
    if kind is dict:
        assert set(answer) == set(form["properties"]), f"{set(answer) ^ set(form['properties'])} doesn't fit the form"
        for name, part in answer.items():
            fits(part, form["properties"][name])
    elif kind is list:
        for one in answer:
            fits(one, form["items"])
    assert answer in form.get("enum", [answer]), f"{answer!r} is not one of the choices"
