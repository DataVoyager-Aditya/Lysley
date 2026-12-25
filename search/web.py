"""Goes online for us, carefully. Any file that needs something from the web asks this one.

"Carefully" means:
- https only, and only to the sites in ALLOWED_SITES. Text we read can never send us elsewhere. The one
  thing we fetch from other sites is robots.txt, the file in which they say what programs may read.
- No redirects. A redirect could carry our keys to another site.
- It gives up when a site stays silent for too long, and refuses answers bigger than 10 MB.
"""

import http.client
import json
import re
import threading
import urllib.error
import urllib.parse
import urllib.request

# Who we may talk to, and how many seconds we wait for an answer: YouTube, the AI, Tavily and Gemini.
# The AI thinks before it answers, and Gemini has to watch a video first.
ALLOWED_SITES = {"youtube.googleapis.com": 20, "api.cloudflare.com": 300, "api.tavily.com": 60,
                 "generativelanguage.googleapis.com": 600}

BIGGEST_ANSWER = 10_000_000  # bytes
SECONDS_FOR_ROBOTS_TXT = 10

USER_AGENT = "course-search-script/1.0"

# No internet, a timeout, or an answer that breaks off half way.
NO_ANSWER = (OSError, http.client.HTTPException)


class WebError(Exception):
    """Something went wrong online.

    status     the number the site sent back, such as 404. It is 0 if no answer came at all. Some can also
               be ours: 408 if we got tired of waiting, 413 if an answer is too big, 502 if it isn't JSON.
    body       what the site said about the problem, if it said it in JSON.
    temporary  True when trying again in a moment may work.
    too_slow   True when the site was still working on it after a long time.
    """

    def __init__(self, message, status=0, body=None):
        super().__init__(message)
        self.status = status
        self.body = body or {}
        self.temporary = status in (0, 408, 429, 500, 502, 503, 504)
        self.too_slow = status in (408, 504)


class _NoRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # urllib then treats the redirect as an error, which is what we want


_opener = urllib.request.build_opener(_NoRedirects)


def get_json(address, parameters=None, headers=None):
    """Fetch one address and return its answer as Python data (a dict or a list).

    parameters  the part after the "?" in a web address, as a dict.
    headers     extra lines sent with the request. Our YouTube key travels here, not in the
                address, because addresses end up in logs and error messages.
    """
    if parameters:
        address += "?" + urllib.parse.urlencode(parameters)
    return _send(address, None, headers or {})


def post_json(address, data, headers=None):
    """Send data (a dict) to one address and return its answer as Python data."""
    return _send(address, json.dumps(data).encode(), {"Content-Type": "application/json", **(headers or {})})


def get_robots_txt(site):
    """What a website lets programs read, in its own words. "" if it has no such file, None if it won't tell us."""
    answers = []
    asking = threading.Thread(target=lambda: answers.append(_robots_txt(site)), daemon=True)
    asking.start()
    # We go on after this time, even if the site is still sending. One letter now and then could hold us up for years.
    asking.join(2 * SECONDS_FOR_ROBOTS_TXT)
    return answers[0] if answers else None


def _robots_txt(site):
    twin = site.removeprefix("www.") if site.startswith("www.") else f"www.{site}"
    for name in (site, twin):
        if not re.fullmatch(r"([a-z0-9-]+\.)+[a-z][a-z0-9-]+", name):  # "localhost" or "192.168.0.1" are no websites
            return None
        request = urllib.request.Request(f"https://{name}/robots.txt", headers={"User-Agent": USER_AGENT})
        try:
            with _opener.open(request, timeout=SECONDS_FOR_ROBOTS_TXT) as response:
                return response.read(BIGGEST_ANSWER).decode("utf-8-sig", errors="replace")  # some begin with a mark nobody sees
        except urllib.error.HTTPError as problem:
            problem.close()
            if 300 <= problem.code < 400:
                continue  # a redirect. Many sites only send us on from "a.org" to "www.a.org", or back
            return "" if problem.code in (404, 410) else None
        except (*NO_ANSWER, ValueError):  # ValueError: a name or a redirect that makes no sense
            return None
    return None


def _send(address, data, headers):
    site = _check_address(address)
    request = urllib.request.Request(address, data, {  # with data it is a POST, without data a GET
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        **headers,
    })
    try:
        with _opener.open(request, timeout=ALLOWED_SITES[site]) as response:
            return _read_json(response)
    except urllib.error.HTTPError as problem:
        with problem:
            raise WebError(f"{site} answered with error {problem.code}",
                           problem.code, _without_keys(_read_error(problem), headers)) from None
    except TimeoutError:
        raise WebError(f"No answer from {site} after {ALLOWED_SITES[site]} seconds", status=408) from None
    except NO_ANSWER as problem:
        raise WebError(f"No answer from {site}. Are you online? ({problem})") from None


def _without_keys(body, headers):
    """What a site said about a problem, without our key. Google repeats the whole key when it has blocked it."""
    text = json.dumps(body)
    for name, value in headers.items():
        if name.lower() in ("x-goog-api-key", "authorization"):
            text = text.replace(json.dumps(value.split()[-1])[1:-1], "(our key)")
    return json.loads(text)


def _check_address(address):
    parts = urllib.parse.urlsplit(address)
    if parts.scheme != "https" or parts.hostname not in ALLOWED_SITES:
        raise ValueError(f"Not on the list of allowed sites: {parts.scheme}://{parts.hostname}")
    return parts.hostname


def _read_json(response):
    body = response.read(BIGGEST_ANSWER + 1)
    if len(body) > BIGGEST_ANSWER:
        raise WebError("The answer was too big, so we stopped reading it", status=413)
    try:
        return json.loads(body)
    except ValueError:
        raise WebError("The answer was not JSON", status=502) from None


def _read_error(problem):
    try:
        body = _read_json(problem)
    except (WebError, *NO_ANSWER):
        return {}
    if isinstance(body, list) and body:  # Google sometimes packs its error in a list
        body = body[0]
    return body if isinstance(body, dict) else {}
