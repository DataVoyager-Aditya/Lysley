"""The only file that talks to YouTube. It uses four calls of the official YouTube Data API:

  search         YouTube's own search for videos, playlists or channels      costs 1 search call
  videos         facts about up to 50 videos: length, language, settings     costs 1 unit
  playlistItems  what is in a playlist, 50 videos at a time                  costs 1 unit
  channels       turns the address of a channel into its id and name         costs 1 unit

What this file never asks for: likes, views and comments. YouTube's rules forbid making a score
out of them, so we don't even download them. A test makes sure it stays that way.
"""

import re
import time
import urllib.parse

import web
from quota import NEW_DAY, QuotaError

KEY = "YOUTUBE_API_KEY"
ADDRESS = "https://youtube.googleapis.com/youtube/v3/"
COUNTRY = "IN"  # results and restrictions as seen from India
PAGE_SIZE = 50  # the most YouTube gives per call

# "fields" tells YouTube to send only the parts we name, so nothing else ever reaches us.
VIDEO_FIELDS = (
    "items(id,"
    "snippet(title,channelId,channelTitle,defaultAudioLanguage,liveBroadcastContent),"
    "contentDetails(duration,regionRestriction,contentRating/ytRating),"
    "status(uploadStatus,privacyStatus,embeddable,madeForKids))"
)

SECONDS_IN = {"D": 24 * 60 * 60, "H": 60 * 60, "M": 60, "S": 1}

KEY_PROBLEMS = {
    "API_KEY_INVALID":
        "YouTube says the key in search/.env is not valid. Copy it again: all of it, no spaces.",
    "SERVICE_DISABLED":
        "The key works, but 'YouTube Data API v3' is not switched on for its project. "
        "Switch it on at console.cloud.google.com, under APIs & Services, Library.",
    "API_KEY_SERVICE_BLOCKED":
        "The key is restricted to other APIs. Add 'YouTube Data API v3' to its allowed list.",
    "API_KEY_HTTP_REFERRER_BLOCKED":
        "The key only works from certain websites. Set its application restrictions to None.",
    "API_KEY_IP_ADDRESS_BLOCKED":
        "The key only works from certain computers. Set its application restrictions to None.",
}


class YouTubeError(Exception):
    """We can't reach YouTube, or it keeps failing."""


class YouTubeKeyError(YouTubeError):
    """The key itself is the problem, so every call will fail. The message says how to fix it."""


class YouTubeRefusal(YouTubeError):
    """The one thing we asked about is gone or private. Everything else still works."""


class YouTube:
    def __init__(self, key, quota, saved, get_json=web.get_json, wait=time.sleep):
        self.key = key
        self.quota = quota
        self.saved = saved
        self.get_json = get_json
        self.wait = wait

    def find_channel(self, address):
        """The channel at an address, or with an @handle, as {"id", "name"}. None if there is no such channel."""
        asks_for = _which_channel(address)
        if asks_for is None:
            return None
        try:
            answer = self._ask("channels", {
                "part": "snippet",
                **asks_for,
                "fields": "items(id,snippet/title)",
            })
        except YouTubeRefusal:
            return None
        channels = [{"id": item["id"], "name": item["snippet"]["title"]}
                    for item in answer.get("items", [])]
        return channels[0] if channels else None

    def search_channels(self, name):
        """YouTube's search for channels. Returns the first few, in YouTube's order, as [{"id", "name"}]."""
        answer = self._ask("search", {
            "part": "snippet",
            "type": "channel",
            "q": name,
            "maxResults": 5,
            "safeSearch": "strict",
            "fields": "items(id/channelId,snippet/title)",
        })
        return [{"id": item["id"]["channelId"], "name": item["snippet"]["title"]}
                for item in answer.get("items", [])]

    def search(self, words, language, length="any", channel_id=None):
        """YouTube's search for videos, in one channel or everywhere. Returns ids, in YouTube's order.

        length is one of YouTube's groups: short (under 4 minutes), medium (4 to 20),
        long (over 20) or any.
        """
        parameters = {
            "part": "snippet",
            "type": "video",
            "q": words,
            "maxResults": PAGE_SIZE,
            "relevanceLanguage": language,
            "regionCode": COUNTRY,
            "videoDuration": length,
            "videoEmbeddable": "true",
            "safeSearch": "strict",  # some of our learners are at school
            "fields": "items/id/videoId",
        }
        if channel_id:
            parameters["channelId"] = channel_id
        answer = self._ask("search", parameters)
        return [item["id"]["videoId"] for item in answer.get("items", [])]

    def search_playlists(self, words, language):
        """YouTube's search for playlists. Returns playlist ids, in YouTube's order."""
        answer = self._ask("search", {
            "part": "snippet",
            "type": "playlist",
            "q": words,
            "maxResults": PAGE_SIZE,
            "relevanceLanguage": language,
            "regionCode": COUNTRY,
            "safeSearch": "strict",
            "fields": "items/id/playlistId",
        })
        return [item["id"]["playlistId"] for item in answer.get("items", [])]

    def playlist_page(self, playlist_id, page=None):
        """Up to 50 videos of a playlist, with the playlist's full size and the next page, if any.

        None if the playlist was deleted or made private.
        """
        parameters = {
            "part": "snippet",
            "playlistId": playlist_id,
            "maxResults": PAGE_SIZE,
            "fields": "items/snippet(title,resourceId/videoId),nextPageToken,pageInfo/totalResults",
        }
        if page:
            parameters["pageToken"] = page
        try:
            answer = self._ask("playlistItems", parameters)
        except YouTubeRefusal:
            return None
        return {
            "videos": [
                {"video_id": item["snippet"]["resourceId"]["videoId"], "title": item["snippet"]["title"]}
                for item in answer.get("items", [])
            ],
            "size": answer.get("pageInfo", {}).get("totalResults", 0),
            "next_page": answer.get("nextPageToken"),
        }

    def details(self, video_ids):
        """Facts about many videos, as {video_id: facts}. The facts are None if a video is gone."""
        answers = {v: self.saved.get(_question_about(v)) for v in video_ids}
        unknown = [v for v, answer in answers.items() if answer is None]
        for start in range(0, len(unknown), PAGE_SIZE):
            batch = unknown[start:start + PAGE_SIZE]
            reply = self._ask("videos", {
                "part": "snippet,contentDetails,status",
                "id": ",".join(batch),
                "fields": VIDEO_FIELDS,
            }, remember=False)
            found = {item["id"]: item for item in reply.get("items", [])}
            fresh = {v: found.get(v, {}) for v in batch}  # YouTube leaves out videos that are gone
            self.saved.put_many({_question_about(v): answer for v, answer in fresh.items()})
            answers.update(fresh)
        return {v: _simplify(answer) if answer else None for v, answer in answers.items()}

    def _ask(self, method, parameters, remember=True):
        """Make one call, or reuse the saved answer if we asked the same thing recently."""
        purse = "search" if method == "search" else "other"  # only searching has a purse of its own
        question = method + " " + " ".join(f"{k}={v}" for k, v in sorted(parameters.items()))
        saved = self.saved.get(question) if remember else None
        if saved is not None:
            return saved
        for attempt in (1, 2, 3):
            self.quota.spend(purse, method)
            try:
                answer = self.get_json(ADDRESS + method, parameters, {"X-Goog-Api-Key": self.key})
                break
            except web.WebError as problem:
                if _allowance_is_gone(problem):
                    raise QuotaError(f"YouTube says today's allowance is used up. It refills {NEW_DAY}.") from None
                if attempt == 3 or not _may_work_in_a_moment(problem):
                    raise _in_plain_words(problem) from None
                self.wait(2 ** attempt)  # 2 seconds, then 4
        if remember:
            self.saved.put(question, answer)
        return answer


def _which_channel(address):
    """How to ask YouTube for a channel. Its address can have the channel's id, an old user name or a @handle in it."""
    address = urllib.parse.unquote(address).strip()
    for ask_for, pattern in (
        ("id", r"(?:^|/)(UC[\w-]{22})(?![\w-])"),
        ("forUsername", r"youtube\.com/user/([\w.-]+)"),
        ("forHandle", r"(?:^|/)(@[^\s/?#]+)"),
        ("forHandle", r"youtube\.com/(?:c/)?([^\s/?#]+)/?$"),  # old short addresses. The handle is mostly the same
    ):
        found = re.search(pattern, address)
        if found:
            return {ask_for: "@" + found[1].lstrip("@") if ask_for == "forHandle" else found[1]}
    return None


def _question_about(video_id):
    """What we save a video's facts under. If VIDEO_FIELDS changes, we ask YouTube afresh."""
    return f"video {video_id} {VIDEO_FIELDS}"


def seconds_long(duration):
    """Turn YouTube's way of writing a length, like "PT1H2M10S", into seconds: 3730."""
    total = 0
    for number, unit in re.findall(r"(\d+)([DHMS])", duration or ""):  # missing for streams still to come
        total += int(number) * SECONDS_IN[unit]
    return total


def _simplify(item):
    """Keep only the facts our yes/no checks need, under plain names."""
    snippet = item.get("snippet", {})
    content = item.get("contentDetails", {})
    status = item.get("status", {})
    region = content.get("regionRestriction", {})
    allowed = region.get("allowed")  # missing means "everywhere"
    return {
        "title": snippet.get("title", ""),
        "channel_id": snippet.get("channelId", ""),
        "channel": snippet.get("channelTitle", ""),
        "language": (snippet.get("defaultAudioLanguage") or "").split("-")[0].lower(),  # "" = not said
        "seconds": seconds_long(content.get("duration")),
        "live": snippet.get("liveBroadcastContent", "none") != "none",
        "public": status.get("privacyStatus") == "public"
                  and status.get("uploadStatus") == "processed",
        "embeddable": status.get("embeddable") is True,
        "made_for_kids": status.get("madeForKids") is True,
        "age_restricted": content.get("contentRating", {}).get("ytRating") == "ytAgeRestricted",
        "plays_here": (allowed is None or COUNTRY in allowed)
                      and COUNTRY not in region.get("blocked", []),
    }


def _allowance_is_gone(problem):
    """YouTube says this in two ways: a "quotaExceeded" code, or error 429 with "... per day"."""
    codes, message = _what_google_said(problem)
    return "quotaExceeded" in codes or (problem.status == 429 and "per day" in message)


def _may_work_in_a_moment(problem):
    """After a hiccup, or when YouTube says that we are asking too fast."""
    return problem.temporary or "rateLimitExceeded" in _what_google_said(problem)[0]


def _in_plain_words(problem):
    codes, message = _what_google_said(problem)
    for code in codes:
        if code in KEY_PROBLEMS:
            return YouTubeKeyError(KEY_PROBLEMS[code])
    kind = YouTubeError
    if (problem.status in (403, 404) or "invalidChannelId" in codes) and not _may_work_in_a_moment(problem):
        kind = YouTubeRefusal
    return kind(f"{problem}. {message}".strip())


def _what_google_said(problem):
    """The reason codes and the message inside Google's error. The codes are in two lists."""
    error = problem.body.get("error", {})
    entries = error.get("errors", []) + error.get("details", [])
    return {entry.get("reason") for entry in entries}, error.get("message", "")
