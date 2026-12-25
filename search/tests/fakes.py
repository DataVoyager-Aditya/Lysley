"""Stand-ins for the real services: the same questions and the same shapes of answers, but no internet.

They are as strict as the real ones. A question that the real ones would refuse makes the test fail.
"""

import json
import re
from collections import namedtuple

import web
from brain import Brain
from eyes import Eyes
from notes import clock
from quota import WatchTime
from words import plain


def video(title="The chain rule", channel="UC-somebody", length="PT10M", **status):
    """One video, in the shape YouTube sends it."""
    return {
        "snippet": {"title": title, "channelId": channel, "channelTitle": f"{channel} channel",
                    "liveBroadcastContent": "none"},
        "contentDetails": {"duration": length, "contentRating": {}},
        "status": {"uploadStatus": "processed", "privacyStatus": "public",
                   "embeddable": True, "madeForKids": False, **status},
    }


def refusal(status, code="", message=""):
    """An error, in the shape Google sends it. Codes IN_CAPITALS come in another list than the rest."""
    errors, details = [{"reason": "someReason"}], [{"@type": "Help"}]
    (details if code.isupper() else errors).append({"reason": code})
    return web.WebError(f"youtube.googleapis.com answered with error {status}", status,
                        {"error": {"message": message, "errors": errors, "details": details}})


def paths(fields):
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


def only(named, answer, above=""):
    """What YouTube does with "fields": it sends the parts we name and leaves out the rest."""
    if isinstance(answer, list):
        return [only(named, one, above) for one in answer]
    kept = {}
    for name, part in answer.items():
        path = above + name
        if path in named:
            kept[name] = part
        elif any(other.startswith(path + "/") for other in named):
            kept[name] = only(named, part, path + "/")
    return kept


class FakeYouTube:
    def __init__(self):
        self.videos = {}     # video id -> video(...)
        self.channels = {}   # @handle, or an old user name -> (channel id, channel name)
        self.playlists = {}  # playlist id -> list of video ids
        self.searches = {}   # words, or (words, channel id) -> list of video or playlist ids
        self.refused = {}    # words, or (words, channel id) -> the error this search always gives
        self.problems = []   # errors to raise first, one per call
        self.down_after = float("inf")  # after this many calls, nothing works any more
        self.calls = []      # everything we were asked: (method, parameters, headers)

    def get_json(self, address, parameters=None, headers=None):
        method = address.rsplit("/", 1)[1]
        self.calls.append((method, parameters, headers))
        if self.problems:
            raise self.problems.pop(0)
        if len(self.calls) > self.down_after:
            raise refusal(503)
        answer = {"channels": self.answer_channels, "playlistItems": self.answer_playlist_items,
                  "videos": self.answer_videos, "search": self.answer_search}[method](parameters)
        return only(paths(parameters["fields"]), answer)

    def answer_channels(self, parameters):
        (way, value), = [(name, parameters[name]) for name in ("id", "forHandle", "forUsername") if name in parameters]
        assert value.startswith("@") == (way == "forHandle")
        for address, (channel_id, name) in self.channels.items():
            if value == (channel_id if way == "id" else address):
                return {"items": [{"id": channel_id, "snippet": {"title": name}}]}
        return {}  # YouTube sends no "items" at all

    def answer_playlist_items(self, parameters):
        if parameters["playlistId"] not in self.playlists:
            raise refusal(404, "playlistNotFound", "The playlist cannot be found.")
        ids = self.playlists[parameters["playlistId"]]
        start, size = int(parameters.get("pageToken", 0)), parameters["maxResults"]
        answer = {"pageInfo": {"totalResults": len(ids)}, "items": [
            {"snippet": {"title": self.videos[v]["snippet"]["title"], "resourceId": {"videoId": v}}}
            for v in ids[start:start + size]]}
        if start + size < len(ids):
            answer["nextPageToken"] = str(start + size)
        return answer

    def answer_videos(self, parameters):
        parts = parameters["part"].split(",")
        return {"items": [{"id": v, **{part: self.videos[v][part] for part in parts}}
                          for v in parameters["id"].split(",") if v in self.videos]}

    def answer_search(self, parameters):
        words, channel_id = parameters["q"], parameters.get("channelId")
        question = (words, channel_id) if channel_id else words
        if question in self.refused:
            raise self.refused[question]
        if parameters["type"] == "channel":  # finds every channel that has one of the words in its name
            return {"items": [{"id": {"channelId": channel_id}, "snippet": {"title": name}}
                              for channel_id, name in self.channels.values()
                              if set(plain(words).split()) & set(plain(name).split())]}
        ids = self.searches.get(question, [])
        kind = f"{parameters['type']}Id"  # videoId or playlistId
        return {"items": [{"id": {kind: one}} for one in ids[:parameters["maxResults"]]]}


def in_turn(*answers):
    """For a stand-in that gives these answers one after the other."""
    answers = list(answers)
    return lambda task: answers.pop(0)


def cloudflare_error(status, code=0, message=""):
    """An error, in the shape Cloudflare sends it."""
    return web.WebError(f"api.cloudflare.com answered with error {status}", status,
                        {"result": None, "success": False, "errors": [{"code": code, "message": message}], "messages": []})


Question = namedtuple("Question", "model task thinks_first")


class FakeAI:
    """Fills in the forms. "answer" is a function: it gets the task and returns what to hand in, or an error to raise."""

    ACCOUNT, TOKEN = "023e105f4ecef8ad9ca31a8372d0c353", "cloudflare token"

    def __init__(self, answer):
        self.answer = answer
        self.questions = []

    def brain(self, wait=lambda seconds: None):
        return Brain(self.ACCOUNT, self.TOKEN, self.post_json, wait)

    def post_json(self, address, question, headers=None):
        assert address == f"https://api.cloudflare.com/client/v4/accounts/{self.ACCOUNT}/ai/v1/chat/completions"
        assert headers == {"Authorization": f"Bearer {self.TOKEN}"}
        assert set(question) == {"model", "messages", "response_format", "chat_template_kwargs", "max_completion_tokens"}
        assert question["model"] in ("@cf/google/gemma-4-26b-a4b-it", "@cf/zai-org/glm-4.7-flash")
        assert question["max_completion_tokens"] == 16_000  # without it, an AI that thinks may never get to the answer
        message, = question["messages"]
        assert set(message) == {"role", "content"} and message["role"] == "user"
        wanted = question["response_format"]
        assert set(wanted) == {"type", "json_schema"} and wanted["type"] == "json_schema"
        assert set(wanted["json_schema"]) == {"name", "schema", "strict"} and wanted["json_schema"]["strict"] is True
        good_form(wanted["json_schema"]["schema"])
        thinks_first, = question["chat_template_kwargs"].values()
        assert set(question["chat_template_kwargs"]) == {"enable_thinking"} and isinstance(thinks_first, bool)

        self.questions.append(Question(question["model"], message["content"], thinks_first))
        answer = self.answer(message["content"])
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, Raw):
            return answer.reply
        fits(answer, wanted["json_schema"]["schema"])
        return Raw(json.dumps(answer, ensure_ascii=False)).reply


class Raw:
    """An answer just as Cloudflare sends it. It doesn't promise that a form is filled in the right way."""

    def __init__(self, said, **more):
        self.reply = {"id": "chatcmpl-1", "object": "chat.completion", "created": 1, "model": "one of them", "choices": [
            {"index": 0, "finish_reason": "stop", "logprobs": None,
             "message": {"role": "assistant", "content": said, "refusal": None, "reasoning_content": "Hm. {"}}],
            "usage": {"prompt_tokens": 100_000, "completion_tokens": 10_000, "total_tokens": 110_000}, **more}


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


def tavily_error(status, message=""):
    return web.WebError(f"api.tavily.com answered with error {status}", status, {"detail": {"error": message}})


class FakeWeb:
    """The web, as Tavily shows it to us, and the robots.txt files of its sites."""

    def __init__(self):
        self.pages = {}     # what somebody searches for -> {address: text}
        self.robots = {}    # site -> its robots.txt, or None if the site refuses to answer. Other sites have none
        self.threads = {}   # what we search for in discussions -> {address: (title, a few lines)}
        self.thread_problems, self.thread_searches = [], []
        self.problems = []  # errors to raise first, one per search
        self.searches = []  # everything we were asked
        self.visits = []    # the sites whose robots.txt we fetched

    def post_json(self, address, question, headers=None):
        assert address == "https://api.tavily.com/search"
        assert headers == {"Authorization": "Bearer tavily key"}
        if "include_domains" in question:
            return self._threads(question)
        assert set(question) == {"query", "search_depth", "max_results", "include_raw_content", "exclude_domains", "safe_search"}
        assert question["search_depth"] == "basic"  # "advanced" costs double
        assert question["query"] and len(question["query"]) <= 1500 and 0 < question["max_results"] <= 20
        assert question["include_raw_content"] == "markdown" and question["safe_search"] is True
        assert len(question["exclude_domains"]) <= 150
        self.searches.append(question["query"])
        if self.problems:
            raise self.problems.pop(0)
        found = self.pages.get(question["query"], {})
        return {"query": question["query"], "answer": None, "images": [], "response_time": 1.2, "results": [
            {"title": "A page", "url": url, "content": text[:200], "score": 0.9, "raw_content": text, "id": "a3f9c2-04"}
            for url, text in list(found.items())[:question["max_results"]]
            if not any(f".{url.split('/')[2]}".endswith(f".{site}") for site in question["exclude_domains"])]}

    def _threads(self, question):
        sites = question["include_domains"]
        assert question == {"query": question["query"], "search_depth": "basic", "max_results": 20, "safe_search": True,
                            "include_raw_content": False, "include_domains": sites}
        assert 0 < len(sites) <= 300
        self.thread_searches.append((question["query"], *sites))
        if self.thread_problems:
            raise self.thread_problems.pop(0)
        return {"query": question["query"], "results": [
            {"title": title, "url": url, "content": lines, "score": 0.9, "raw_content": None}
            for url, (title, lines) in self.threads.get(question["query"], {}).items()
            if any(f"//{site}/" in url or f".{site}/" in url for site in sites)]}

    def get_robots_txt(self, site):
        assert not re.search("reddit|ycombinator|stackexchange|stackoverflow", site), "we never visit them"
        self.visits.append(site)
        return self.robots.get(site, "")


def gemini_error(status, code="", message=""):
    """An error, in the shape of Gemini's newer address. A wrong key still comes back in the older shape: a list, with the code inside."""
    error = {"code": code, "message": message}
    if code.isupper():
        error = {"code": status, "message": message, "status": "INVALID_ARGUMENT", "details": [{"@type": "ErrorInfo", "reason": code}]}
    return web.WebError(f"generativelanguage.googleapis.com answered with error {status}", status, {"error": error})


Scene = namedtuple("Scene", "starts ends goal lines")  # some minutes of a make-believe video, and what is said there
Watching = namedtuple("Watching", "model video start end task form")


class FakeGemini:
    """Watches make-believe videos and tells the truth about them, unless a test wants something else."""

    KEY = "gemini key"

    def __init__(self, lessons=None):
        self.lessons = lessons or {}  # video -> its scenes. Gemini can't open any other video
        self.invents = {}             # (video, goal) -> lines that aren't there, but it notes them
        self.careless = set()         # models that say in the second look that everything is fine
        self.from_the_part = False    # some models count the time from the beginning of the part
        self.problems = []            # errors to raise first, one per question
        self.refuses = {}             # model or video, or (video, start) -> the error that it always gives
        self.questions = []

    def eyes(self, db, wait=lambda seconds: None):
        return Eyes(self.KEY, WatchTime(db), self.post_json, wait)

    def post_json(self, address, question, headers=None):
        assert address == "https://generativelanguage.googleapis.com/v1beta/interactions"
        assert headers == {"x-goog-api-key": self.KEY, "Api-Revision": "2026-05-20"}
        assert set(question) == {"model", "store", "generation_config", "input", "response_format"} and question["store"] is False
        assert question["model"] in ("gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.1-flash-lite")
        assert question["generation_config"] == {"thinking_level": "low", "max_output_tokens": 65_536}
        words, film = question["input"]
        assert set(words) == {"type", "text"} and words["type"] == "text"
        assert set(film) == {"type", "uri", "processing"} and film["type"] == "video"
        cut = film["processing"]
        assert set(cut) == {"type", "start_offset", "end_offset", "fps"} and cut["type"] == "static" and cut["fps"] == 1
        start, end = (int(re.fullmatch(r"(\d+)s", cut[side])[1]) for side in ("start_offset", "end_offset"))
        assert 0 <= start < end
        wanted = question["response_format"]
        assert set(wanted) == {"type", "mime_type", "schema"} and (wanted["type"], wanted["mime_type"]) == ("text", "application/json")
        good_form(wanted["schema"])
        video = re.fullmatch(r"https://www\.youtube\.com/watch\?v=([\w-]+)", film["uri"])[1]

        self.questions.append(Watching(question["model"], video, start, end, words["text"], wanted["schema"]))
        if self.problems:
            problem = self.problems.pop(0)
            if isinstance(problem, Exception):
                raise problem
            return problem
        for one in (question["model"], video, (video, start)):
            if one in self.refuses:
                raise self.refuses[one]
        if video not in self.lessons:
            raise gemini_error(400, "invalid_request", "Cannot fetch content from the provided URL.")
        scenes = [scene for scene in self.lessons[video] if scene.starts < end and start < scene.ends]
        look = self.second_look if words["text"].startswith("Somebody watched") else self.watch
        answer = look(words["text"], scenes, question["model"], video, start, end)
        fits(answer, wanted["schema"])
        return self.reply(json.dumps(answer, ensure_ascii=False))

    @staticmethod
    def reply(said, status="completed"):
        return {"id": "interaction-1", "status": status, "usage": {"total_tokens": 1000, "total_input_tokens": 900}, "steps": [
            {"type": "thought", "content": [{"type": "text", "text": "Hm. {"}]},
            {"type": "model_output", "content": [{"type": "text", "text": said}]}]}

    def watch(self, task, scenes, model, video, start, end):
        assert f"from {clock(start)} to {clock(end)}" in task
        goals = dict(reversed(line.split(". ", 1)) for line in re.findall(r"^\d+\. .*$", task, re.MULTILINE))
        early = start if self.from_the_part else 0
        return {"clips": [
            {"goal": goals[scene.goal], "start": clock(scene.starts - early), "end": clock(scene.ends - early),
             "lines": [{"says": line, "shows": ""} for line in (*scene.lines, *self.invents.get((video, scene.goal), []))]}
            for scene in scenes if scene.goal in goals and start <= scene.starts and scene.ends <= end]}

    def second_look(self, task, scenes, model, video, start, end):
        there = {line for scene in scenes for line in scene.lines}
        if model in self.careless:
            return {"wrong": []}
        return {"wrong": [number for number, line in (one.split(". ", 1) for one in re.findall(r"^\d+\. .*$", task, re.MULTILINE)) if line not in there]}
