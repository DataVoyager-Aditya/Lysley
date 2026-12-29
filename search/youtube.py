"""The only file that talks to YouTube. It uses two calls of the official YouTube Data API:

  search    YouTube's own search for videos                                  costs 1 of 100 searches a day
  details   facts about up to 50 videos: title, description, length, rules   costs 1 of 10,000 units a day

What this file never asks for: likes, views and comments. YouTube's rules forbid making a score out of them, so we don't even
download them. A test makes sure it stays that way. YouTube also forbids taking its videos or their sound, so nobody here tries.
"""

import json
import re
import time

import web
from credentials import APIKeys
from languages import from_youtube, youtubes_code
from quota import NEW_DAY, QuotaError
from settings import why_missing
from words import plain

KEY = "YOUTUBE_API_KEY"
ADDRESS = "https://youtube.googleapis.com/youtube/v3/"
COUNTRY = "IN"  # results and restrictions as seen from India
PAGE_SIZE = 50  # the most YouTube gives per call

# "fields" tells YouTube to send only the parts we name, so nothing else ever reaches us.
VIDEO_FIELDS = (
    "items(id,"
    "snippet(title,description,channelTitle,defaultAudioLanguage,liveBroadcastContent),"
    "contentDetails(duration,regionRestriction,contentRating/ytRating),"
    "status(uploadStatus,privacyStatus,embeddable,madeForKids))"
)

SECONDS_IN = {"D": 24 * 60 * 60, "H": 60 * 60, "M": 60, "S": 1}

KEY_PROBLEMS = {
    "API_KEY_INVALID": f"YouTube says the {KEY} in search/.env is not valid. Copy it again: all of it, no spaces.",
    "API_KEY_EXPIRED": f"YouTube says the {KEY} in search/.env has expired.",
    "SERVICE_DISABLED": "The key works, but 'YouTube Data API v3' is not switched on for its project. "
                        "Switch it on at console.cloud.google.com, under APIs & Services, Library.",
    "API_KEY_SERVICE_BLOCKED": "The key is restricted to other APIs. Add 'YouTube Data API v3' to its allowed list.",
    "API_KEY_HTTP_REFERRER_BLOCKED": "The key only works from certain websites. Set its application restrictions to None.",
    "API_KEY_IP_ADDRESS_BLOCKED": "The key only works from certain computers. Set its application restrictions to None.",
}
KEY_PROBLEMS["keyInvalid"] = KEY_PROBLEMS["API_KEY_INVALID"]
KEY_PROBLEMS["keyExpired"] = KEY_PROBLEMS["API_KEY_EXPIRED"]


class YouTubeError(Exception):
    """We can't reach YouTube, or it doesn't accept our key. Everything that we found so far is saved."""


class YouTube:
    """
    quota  counts the calls (quota.py)
    saved  remembers the answers for some days, so asking the same thing again costs nothing (store.py)
    """

    def __init__(self, key, quota, saved, online=web, wait=time.sleep):
        self.keys = APIKeys(key)
        self.quota = quota
        self.saved = saved
        self.online = online
        self.wait = wait

    def search(self, words, language, length="any"):
        """YouTube's search for videos. Returns ids, in YouTube's order.

        length  one of YouTube's groups: short (under 4 minutes), medium (4 to 20), long (over 20) or any
        """
        parameters = {"part": "snippet", "type": "video", "q": words, "maxResults": PAGE_SIZE, "relevanceLanguage": youtubes_code(language),
                      "regionCode": COUNTRY, "videoDuration": length, "videoEmbeddable": "true", "videoSyndicated": "true",
                      "safeSearch": "strict", "fields": "items/id/videoId"}
        question = "search " + " ".join(f"{name}={value}" for name, value in sorted(parameters.items()))
        answer = self.saved.get(question)
        if answer is None:
            answer = self._ask("search", parameters)
            self.saved.put({question: answer})
        return [item["id"]["videoId"] for item in answer.get("items", [])]

    def details(self, video_ids):
        """Facts about many videos, as {video id: facts}. The facts are None if a video is gone."""
        answers = {video: self.saved.get(_question_about(video)) for video in video_ids}
        unknown = [video for video, answer in answers.items() if answer is None]
        for start in range(0, len(unknown), PAGE_SIZE):
            some = unknown[start:start + PAGE_SIZE]
            reply = self._ask("videos", {"part": "snippet,contentDetails,status", "id": ",".join(some), "fields": VIDEO_FIELDS})
            found = {item["id"]: item for item in reply.get("items", [])}
            fresh = {video: found.get(video, {}) for video in some}  # YouTube leaves out videos that are gone
            self.saved.put({_question_about(video): answer for video, answer in fresh.items()})
            answers.update(fresh)
        return {video: _simplify(answer) if answer else None for video, answer in answers.items()}

    def cached_candidates(self, topics, limit=40):
        """Recently fetched videos by subject, for reuse when new searches are unavailable."""
        phrases = [plain(topic) for topic in topics if len(plain(topic)) >= 3]
        terms = {word for phrase in phrases for word in phrase.split() if len(word) >= 4}
        terms -= {"introduction", "tutorial", "fundamentals", "basics", "beginner", "using", "with", "from", "learn"}
        candidates = []
        rows = self.saved.db.execute(
            "select answer from saved_answers where question like ? order by saved_at desc limit 2000",
            ("video % " + VIDEO_FIELDS,))
        for row in rows:
            item = json.loads(row[0])
            title = " " + plain(item.get("snippet", {}).get("title", "")) + " "
            if item.get("id") and (any(f" {phrase} " in title for phrase in phrases) or len(terms.intersection(title.split())) >= 2):
                candidates.append(item["id"])
                if len(candidates) >= limit:
                    break
        return candidates

    def _ask(self, method, parameters):
        if not self.keys:
            raise YouTubeError(f"For this, we need a key for YouTube. {why_missing(KEY)}")

        def send(key):
            self.quota.spend("search" if method == "search" else "other", method)
            return self.online.get_json(ADDRESS + method, parameters, {"X-Goog-Api-Key": key})

        for attempt in (1, 2, 3):
            try:
                return self.keys.request(send, _key_rejected)
            except web.WebError as problem:
                if _allowance_is_gone(problem):
                    raise QuotaError(f"YouTube says today's allowance is used up. There is a new one {NEW_DAY}.") from None
                if attempt == 3 or not _may_work_in_a_moment(problem):
                    raise _in_plain_words(problem) from None
                self.wait(2 ** attempt)  # 2 seconds, then 4


def _question_about(video):
    """What we save a video's facts under. If VIDEO_FIELDS changes, we ask YouTube afresh."""
    return f"video {video} {VIDEO_FIELDS}"


def seconds_long(duration):
    """Turn YouTube's way of writing a length, like "PT1H2M10S", into seconds: 3730."""
    return sum(int(number) * SECONDS_IN[unit] for number, unit in re.findall(r"(\d+)([DHMS])", duration or ""))


def _simplify(item):
    """Only the facts we need, under plain names."""
    snippet, content, status = (item.get(part, {}) for part in ("snippet", "contentDetails", "status"))
    region = content.get("regionRestriction", {})
    allowed = region.get("allowed")  # missing means "everywhere"
    return {
        "title": snippet.get("title", ""),
        "description": snippet.get("description", ""),
        "channel": snippet.get("channelTitle", ""),
        "language": from_youtube(snippet.get("defaultAudioLanguage") or ""),  # "" = not said
        "seconds": seconds_long(content.get("duration")),
        "live": snippet.get("liveBroadcastContent", "none") != "none",
        "public": status.get("privacyStatus") == "public" and status.get("uploadStatus") == "processed",
        "embeddable": status.get("embeddable") is True,
        "made_for_kids": status.get("madeForKids") is True,
        "age_restricted": content.get("contentRating", {}).get("ytRating") == "ytAgeRestricted",
        "plays_here": (allowed is None or COUNTRY in allowed) and COUNTRY not in region.get("blocked", []),
    }


def _allowance_is_gone(problem):
    """YouTube says this in two ways: a "quotaExceeded" code, or error 429 with "... per day"."""
    codes, message = _what_google_said(problem)
    return "quotaExceeded" in codes or (problem.status == 429 and "per day" in message)


def _key_rejected(problem):
    codes, _ = _what_google_said(problem)
    return not _allowance_is_gone(problem) and bool(codes & {"API_KEY_INVALID", "API_KEY_EXPIRED", "keyInvalid", "keyExpired"})


def _may_work_in_a_moment(problem):
    """After a hiccup, or when YouTube says that we are asking too fast."""
    return problem.temporary or "rateLimitExceeded" in _what_google_said(problem)[0]


def _in_plain_words(problem):
    codes, message = _what_google_said(problem)
    known = next((KEY_PROBLEMS[code] for code in codes if code in KEY_PROBLEMS), None)
    return YouTubeError(known or f"{problem}. {message}".strip())


def _what_google_said(problem):
    """The reason codes and the message inside Google's error. The codes are in two lists."""
    error = problem.body.get("error")
    if not isinstance(error, dict):
        return set(), ""
    return {entry.get("reason") for entry in error.get("errors", []) + error.get("details", [])}, error.get("message", "")
