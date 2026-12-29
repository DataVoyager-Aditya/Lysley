"""Goes online for us, carefully. Any file that needs something from the web asks this one.

"Carefully" means:
- https only, and only to the sites in ALLOWED_SITES. Text we read can never send us elsewhere.
- JSON and credentialed requests do not follow redirects. Public reading pages may move within their publisher's HTTPS host.
- Our keys travel in a header and never in an address. The places where Sarvam stores files get no key at all.
- It gives up when a site stays silent for too long, and refuses answers bigger than 10 MB.
"""

import http.client
import json
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager

# Who we may talk to, and how many seconds we wait for an answer. Sarvam thinks before it answers.
WIKIPEDIA = ("en", "hi", "bn", "gu", "kn", "ml", "mr", "or", "pa", "ta", "te")
READING_PUBLISHERS = {
    "en.wikipedia.org": ("Wikipedia", "reference"),
    "runestone.academy": ("Runestone Academy", "book"),
    "www.finra.org": ("FINRA Investor Education", "official"),
    "www.imf.org": ("International Monetary Fund", "official"),
    "fred.stlouisfed.org": ("Federal Reserve Bank of St. Louis", "official"),
    "www.msci.com": ("MSCI", "official"),
    "gymnasium.farama.org": ("Gymnasium documentation", "official"),
    "research.google": ("Google Research", "official"),
    "en-v2.d2l.ai": ("Dive into Deep Learning", "book"),
    "www.mathsisfun.com": ("Math Is Fun", "reference"),
    "openstax.org": ("OpenStax · Rice University", "book"),
    "www.britannica.com": ("Encyclopaedia Britannica", "reference"),
    "www.khanacademy.org": ("Khan Academy", "reference"),
    "www.nps.gov": ("National Park Service", "official"),
    "www.usgs.gov": ("U.S. Geological Survey", "official"),
    "ocw.mit.edu": ("MIT OpenCourseWare", "book"),
    "www.nist.gov": ("NIST", "official"),
    "www.w3.org": ("W3C", "official"),
    "pandas.pydata.org": ("pandas documentation", "official"),
    "matplotlib.org": ("Matplotlib documentation", "official"),
    "www.geeksforgeeks.org": ("GeeksforGeeks", "reference"),
    "docs.python.org": ("Python documentation", "official"),
    "developer.mozilla.org": ("MDN Web Docs", "official"),
    "scikit-learn.org": ("scikit-learn documentation", "official"),
    "docs.pytorch.org": ("PyTorch documentation", "official"),
    "developers.google.com": ("Google for Developers", "official"),
    "www.open.edu": ("The Open University", "book"),
    "extension.usu.edu": ("Utah State University Extension", "official"),
    "www.oneusefulthing.org": ("One Useful Thing · Ethan Mollick", "newsletter"),
    "oceanservice.noaa.gov": ("NOAA National Ocean Service", "official"),
    "science.nasa.gov": ("NASA Science", "official"),
    "medlineplus.gov": ("MedlinePlus · U.S. National Library of Medicine", "official"),
    "plato.stanford.edu": ("Stanford Encyclopedia of Philosophy", "reference"),
    "www.loc.gov": ("Library of Congress", "official"),
    "doc.rust-lang.org": ("The Rust Programming Language", "book"),
    "go.dev": ("Go documentation", "official"),
    "dev.java": ("Java documentation", "official"),
    "www.typescriptlang.org": ("TypeScript Handbook", "official"),
    "react.dev": ("React documentation", "official"),
    "nodejs.org": ("Node.js documentation", "official"),
    "www.postgresql.org": ("PostgreSQL documentation", "official"),
    "numpy.org": ("NumPy documentation", "official"),
    "tutorial.math.lamar.edu": ("Paul's Online Math Notes · Lamar University", "book"),
    "www.nano.gov": ("National Nanotechnology Coordination Office", "official"),
    "www.semiconductors.org": ("Semiconductor Industry Association", "official"),
    "www.investor.gov": ("U.S. Securities and Exchange Commission", "official"),
    "www.cmegroup.com": ("CME Group", "official"),
    "www.remer.it": ("Remer · steel wire rope manufacturer", "official"),
    "www.unirope.com": ("Unirope · wire rope technical guide", "official"),
    "learn.microsoft.com": ("Microsoft Learn · Azure Architecture Center", "official"),
    "www.monash.edu": ("Monash University · Student Academic Success", "official"),
}
ALLOWED_SITES = {
    "api.sarvam.ai": 300, "youtube.googleapis.com": 20,
    **{f"{code}.wikipedia.org": 8 for code in WIKIPEDIA}, "en.wikibooks.org": 8,
    "www.ebi.ac.uk": 8, "api.search.brave.com": 8, "api.crossref.org": 8, "wsearch.nlm.nih.gov": 8,
    **dict.fromkeys(READING_PUBLISHERS, 8),
}
STORES = (".blob.core.windows.net", ".storage.googleapis.com")  # where Sarvam takes files from us and leaves its answers
SECONDS_FOR_STORES = 300

BIGGEST_ANSWER = 10_000_000  # bytes
KEY_HEADERS = ("api-subscription-key", "x-goog-api-key", "x-subscription-token")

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


class _PublisherRedirects(urllib.request.HTTPRedirectHandler):
    max_redirections = 3

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = map(urllib.parse.urlsplit, (req.full_url, newurl))
        if new.scheme == "https" and old.hostname in READING_PUBLISHERS and new.netloc == old.hostname:
            return super().redirect_request(req, fp, code, msg, headers, newurl)
        return None


_publisher_opener = urllib.request.build_opener(_PublisherRedirects)


def get_json(address, parameters=None, headers=None):
    """Fetch one address and return its answer as Python data (a dict or a list).

    parameters  the part after the "?" in a web address, as a dict.
    headers     extra lines sent with the request. Our key travels here, not in the address,
                because addresses end up in logs and error messages.
    """
    if parameters:
        address += "?" + urllib.parse.urlencode(parameters)
    return _send(address, None, headers or {})


def post_json(address, data, headers=None):
    """Send data (a dict) to one address and return its answer as Python data."""
    return _send(address, json.dumps(data).encode(), {"Content-Type": "application/json", **(headers or {})})


def get_text(address, accept, limit=BIGGEST_ANSWER):
    """Fetch a bounded public HTML or XML document with the normal host and redirect checks."""
    opener = _publisher_opener if accept == "text/html" and urllib.parse.urlsplit(address).hostname in READING_PUBLISHERS else _opener
    with _open(address, None, {"Accept": accept}, opener=opener) as response:
        return _read_body(response, limit).decode("utf-8", errors="replace")


def put_file(address, data, kind):
    """Leave a file (bytes) at an address that Sarvam gave us for it. kind is such as "audio/aac"."""
    if not _is_store(address):
        raise ValueError("Not a place where Sarvam stores files")
    # The second line is for Microsoft's stores. Others don't look at it.
    with _open(address, data, {"Content-Type": kind, "x-ms-blob-type": "BlockBlob"}, "PUT"):
        pass


def _send(address, data, headers):
    with _open(address, data, {"Accept": "application/json", **headers}) as response:
        return _read_json(response)


@contextmanager
def _open(address, data, headers, method=None, opener=None):
    """The answer of a site. Everything that can go wrong, also while we read it, becomes a WebError."""
    site = _check_address(address)
    seconds = ALLOWED_SITES.get(site, SECONDS_FOR_STORES)
    request = urllib.request.Request(address, data, {"User-Agent": USER_AGENT, **headers}, method=method)
    try:
        with (opener or _opener).open(request, timeout=seconds) as response:
            yield response
    except urllib.error.HTTPError as problem:
        with problem:
            raise WebError(f"{site} answered with error {problem.code}",
                           problem.code, _without_keys(_read_error(problem), headers)) from None
    except TimeoutError:
        raise WebError(f"No answer from {site} after {seconds} seconds", status=408) from None
    except NO_ANSWER as problem:
        raise WebError(f"No answer from {site}. Are you online? ({problem})") from None


def _without_keys(body, headers):
    """What a site said about a problem, without our keys, in case it repeats one."""
    text = json.dumps(body)
    for name, value in headers.items():
        if name.lower() in KEY_HEADERS:
            text = text.replace(json.dumps(value)[1:-1], "(our key)")
    return json.loads(text)


def _check_address(address):
    parts = urllib.parse.urlsplit(address)
    if parts.scheme != "https" or not (parts.hostname in ALLOWED_SITES or _is_store(address)):
        raise ValueError(f"Not on the list of allowed sites: {parts.scheme}://{parts.hostname}")
    return parts.hostname


def _is_store(address):
    return (urllib.parse.urlsplit(address).hostname or "").endswith(STORES)


def _read_json(response):
    body = _read_body(response, BIGGEST_ANSWER)
    try:
        return json.loads(body)
    except ValueError:
        raise WebError("The answer was not JSON", status=502) from None


def _read_body(response, limit):
    body = response.read(limit + 1)
    if len(body) > limit:
        raise WebError("The answer was too big, so we stopped reading it", status=413)
    return body


def _read_error(problem):
    try:
        body = _read_json(problem)
    except (WebError, *NO_ANSWER):
        return {}
    return body if isinstance(body, dict) else {}
