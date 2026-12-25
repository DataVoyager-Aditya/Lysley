"""The only file that talks to Tavily, a search engine for programs. 1,000 searches a month are free.

It works like the search you know, but it sends the text of the pages along. So we don't have to open
them ourselves.

Before we use a page, we look at the robots.txt of its website. That is a small file in which a site
says which programs may read it. If it says no to AI, or doesn't want to tell us, we leave its pages alone.
"""

import re
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import unquote, urlsplit

import web
from settings import why_missing

KEY = "TAVILY_API_KEY"
ADDRESS = "https://api.tavily.com/search"
MOST_PAGES = 20    # per search. That is the most Tavily gives, and it costs the same as one
WAITS = (5, 60)    # seconds, when Tavily is too busy, or when we ask too fast

# Nobody knows our small program by name. So we ask what a site says to programs in general, to the AI of Google, because
# sites that want to say no to AI usually name that one, and to three AIs that open single pages, as we do.
NAMES = ("*", "google-extended", "chatgpt-user", "claude-user", "perplexity-user")
NO_TO_AI = re.compile(r"\bai-(train|input)\s*=\s*no\b", re.IGNORECASE)  # a newer way to say it

# We never read these. The rules of most of them say that programs may not, or not for something people pay for. Others
# refuse programs in another way, and a few we leave out to be safe (docs/research has the details of December 2026).
# YouTube is here because we may only use its official door, and Feedspot because it copies numbers from YouTube.
# Reddit, Hacker News and Stack Exchange are here because we never read their pages. Only opinions.py uses a few lines.
OFF_LIMITS = (
    "youtube.com", "youtu.be", "reddit.com", "redd.it", "quora.com", "stackexchange.com", "stackoverflow.com",
    "mathoverflow.net", "superuser.com", "serverfault.com", "askubuntu.com", "medium.com", "substack.com", "dev.to",
    "freecodecamp.org", "fast.ai", "leetcode.com", "codeforces.com", "news.ycombinator.com", "tildes.net",
    "thestudentroom.co.uk", "collegeconfidential.com", "careers360.com", "shiksha.com", "clearias.com",
    "studentdoctor.net", "gmatclub.com", "artofproblemsolving.com", "metafilter.com", "classcentral.com",
    "goodreads.com", "librarything.com", "apps.apple.com", "itunes.apple.com", "podcasts.apple.com", "play.google.com",
    "facebook.com", "instagram.com", "linkedin.com", "x.com", "twitter.com", "tiktok.com", "pinterest.com", "t.me",
    "hn.algolia.com", "feedspot.com",
)


class SearchError(Exception):
    """Tavily didn't answer this search."""


class SearchStops(SearchError):
    """Every other search would fail as well: a wrong key, no searches left this month, or no answer from Tavily."""


class WebSearch:
    def __init__(self, key, post_json=web.post_json, get_robots_txt=web.get_robots_txt, wait=time.sleep):
        self.key = key
        self.post_json = post_json
        self.get_robots_txt = get_robots_txt
        self.wait = wait
        self.robots = {}  # website -> its robots.txt

    def pages(self, words):
        """The pages for one search, best first, as {address: text}."""
        return self._search(words, include_raw_content="markdown", exclude_domains=list(OFF_LIMITS))

    def threads(self, words, sites):
        """What Tavily knows about threads on these sites, best first, as {address: title and a few lines}.

        We ask for the short text on purpose, never for the whole thread. opinions.py explains what we do with it.
        """
        return self._search(words, include_raw_content=False, include_domains=sites)

    def _search(self, words, **more):
        if not self.key:
            raise SearchStops(f"To search the web we need a Tavily key. {why_missing(KEY)}")
        for wait in (*WAITS, None):
            try:
                answer = self.post_json(ADDRESS, {
                    "query": words,
                    "search_depth": "basic",  # the other kind costs two searches
                    "max_results": MOST_PAGES,
                    "safe_search": True,
                    **more,
                }, {"Authorization": f"Bearer {self.key}"})
                break
            except web.WebError as problem:
                if wait is None or not problem.temporary:
                    raise _in_plain_words(problem) from None
                self.wait(wait)
        try:
            if more["include_raw_content"]:
                return {one["url"]: str(one.get("raw_content") or one.get("content") or "")
                        for one in answer["results"] if isinstance(one["url"], str)}
            return {one["url"]: f"{one.get('title') or ''}\n{one.get('content') or ''}"
                    for one in answer["results"] if isinstance(one["url"], str)}
        except (KeyError, TypeError):
            raise SearchError("Tavily's answer had a shape that we don't know.") from None

    def may_read(self, addresses):
        """The addresses that an AI may read, as their websites say."""
        addresses = [address for address in addresses if not _off_limits(address)]  # Tavily should have left them out
        new = {_site(address) for address in addresses} - set(self.robots)
        with ThreadPoolExecutor(10) as ten_at_a_time:
            self.robots.update(zip(new, ten_at_a_time.map(self.get_robots_txt, new)))
        return [address for address in addresses if _says_yes(self.robots[_site(address)], address)]


def _says_yes(robots_txt, address):
    if robots_txt is None or NO_TO_AI.search(robots_txt):
        return False
    parts = urlsplit(address)
    path = unquote((parts.path or "/") + (f"?{parts.query}" if parts.query else ""))
    return all(_allows(rules, path) for rules in _rules(robots_txt).values())


def _rules(robots_txt):
    """What a robots.txt says to the programs in NAMES, as {name: [(path, True if it may read there)]}.

    Python has a reader for these files too. But it doesn't know the "*" inside a path, loses rules after an empty line,
    and breaks at some odd lines.
    """
    rules = {name: [] for name in NAMES}
    names, names_go_on = set(), False
    for line in robots_txt.splitlines():
        field, _, value = (part.strip() for part in line.partition("#")[0].partition(":"))
        field = field.lower()
        if field == "user-agent":  # several of these in a row share the rules that follow
            if not names_go_on:
                names = set()
            names_go_on = True
            if value.lower() in NAMES:
                names.add(value.lower())
        elif field in ("allow", "disallow"):
            names_go_on = False
            for name in names:
                if value:  # "Disallow:" without a path forbids nothing
                    rules[name].append((unquote(value), field == "allow"))
    return rules


def _allows(rules, path):
    """The longest rule that fits counts. If two are equally long, the friendlier one does. Without any, we may read it."""
    return max(((len(rule), allowed) for rule, allowed in rules if _fits(rule, path)), default=(0, True))[1]


def _fits(rule, path):
    """If a rule is about this path. It counts for everything that begins like it. "*" stands for anything, "$" for the end."""
    first, *others = rule.removesuffix("$").split("*")
    if not path.startswith(first):
        return False
    at = len(first)
    for piece in others:
        found = path.find(piece, at)
        if found < 0:
            return False
        at = found + len(piece)
    if rule.endswith("$"):
        return path.endswith(others[-1]) if others else path == first
    return True


def _site(address):
    try:
        return urlsplit(address).hostname or ""
    except ValueError:  # an address that makes no sense
        return ""


def _off_limits(address):
    return any(f".{_site(address)}".endswith(f".{site}") for site in OFF_LIMITS)


def _in_plain_words(problem):
    if problem.status == 401:
        return SearchStops("Tavily says the key in search/.env is not valid. Copy it again: all of it, no spaces.")
    if problem.status in (432, 433):
        return SearchStops("This month's free web searches are used up. There are 1,000 new ones next month.")
    if problem.temporary:
        return SearchStops(f"Tavily doesn't answer right now. Try again in a few minutes. ({problem})")
    detail = problem.body.get("detail")
    said = detail.get("error", "") if isinstance(detail, dict) else ""
    return SearchError(f"{problem}. {said}".strip())
