"""web.py against a tiny web server on this computer, so the real network code runs."""

import io
import json
import threading
import time
import unittest
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

import web


class FakeSite(BaseHTTPRequestHandler):
    """Answers a few addresses in the ways that real sites go wrong."""

    seen = []

    def do_POST(self):
        self.sent = self.rfile.read(int(self.headers["Content-Length"]))
        self.do_GET()

    def do_GET(self):
        FakeSite.seen.append((self.command, self.path, dict(self.headers)))
        path = self.path.split("?")[0]
        if path == "/ok":
            self.reply(200, b'{"answer": 42}')
        elif path == "/echo":
            self.reply(200, self.sent)
        elif path == "/half":  # promises more than it sends, like a connection that drops
            self.reply(200, b'{"answer": 4', {"Content-Length": "999"})
        elif path == "/half-in-pieces":  # the same, for an answer that is sent piece by piece
            self.reply(200, b'999\r\n{"answer": 4', {"Transfer-Encoding": "chunked"})
        elif path == "/half-refused":
            self.reply(403, b'999\r\n{"error": ', {"Transfer-Encoding": "chunked"})
        elif path == "/nothing":
            self.close_connection = True
        elif path == "/redirect":
            self.reply(302, b"", {"Location": "/ok"})
        elif path == "/refused":
            self.reply(403, json.dumps({"error": {"message": "no"}}).encode())
        elif path == "/refused-in-a-list":  # Google does this now and then
            self.reply(400, json.dumps([{"error": {"message": "no"}}]).encode())
        elif path == "/refused-with-our-key":
            self.reply(403, json.dumps({"error": {"message": "Consumer 'api_key:AIza\"123' has been suspended"}}).encode())
        elif path == "/refused-with-nothing":
            self.reply(400, b"[]")
        elif path == "/broken":
            self.reply(503, b"<h1>Down</h1>")
        elif path == "/page":
            self.reply(200, b"<h1>Not JSON</h1>")
        elif path == "/huge":
            self.reply(200, b'"' + b"x" * 5000 + b'"')

    def reply(self, status, body, headers=None):
        self.send_response(status)
        for name, value in {"Content-Length": str(len(body)), **(headers or {})}.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # keep the test output quiet


class GoingOnline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), FakeSite)
        cls.home = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        # The test server is not https and not on the list, so let it past that one check.
        for change in (mock.patch.object(web, "_check_address", return_value="test"),
                       mock.patch.dict(web.ALLOWED_SITES, test=20)):
            change.start()
            cls.addClassCleanup(change.stop)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def fails_with(self, path, status, temporary):
        with self.assertRaises(web.WebError) as caught:
            web.get_json(self.home + path)
        self.assertEqual((caught.exception.status, caught.exception.temporary), (status, temporary))
        return caught.exception

    def test_reads_an_answer(self):
        self.assertEqual(web.get_json(self.home + "/ok"), {"answer": 42})

    def test_sends_parameters_and_headers(self):
        web.get_json(self.home + "/ok", {"q": "chain rule & more"}, {"X-Test": "yes"})
        method, path, headers = FakeSite.seen[-1]
        self.assertEqual((method, path), ("GET", "/ok?q=chain+rule+%26+more"))
        self.assertEqual(headers["X-Test"], "yes")

    def test_sends_data(self):
        data = {"words": "शृंखला नियम", "list": [1, None]}
        self.assertEqual(web.post_json(self.home + "/echo", data, {"X-Test": "yes"}), data)
        method, _, headers = FakeSite.seen[-1]
        self.assertEqual((method, headers["Content-Type"], headers["X-Test"]), ("POST", "application/json", "yes"))

    def test_an_error_never_contains_our_key(self):
        for headers in ({"x-goog-api-key": 'AIza"123'}, {"Authorization": 'Bearer AIza"123'}):
            with self.assertRaises(web.WebError) as caught:
                web.post_json(self.home + "/refused-with-our-key", {}, headers)
            self.assertEqual(caught.exception.body["error"]["message"], "Consumer 'api_key:(our key)' has been suspended")

    def test_never_follows_a_redirect(self):
        FakeSite.seen.clear()
        self.fails_with("/redirect", 302, temporary=False)
        self.assertEqual([path for _, path, _ in FakeSite.seen], ["/redirect"])
        with self.assertRaises(web.WebError):
            web.post_json(self.home + "/redirect", {})
        self.assertEqual(len(FakeSite.seen), 2)

    def test_says_whether_trying_again_may_help(self):
        self.assertEqual(self.fails_with("/refused", 403, temporary=False).body,
                         {"error": {"message": "no"}})
        self.assertEqual(self.fails_with("/refused-in-a-list", 400, temporary=False).body, {"error": {"message": "no"}})
        self.assertEqual(self.fails_with("/refused-with-nothing", 400, temporary=False).body, {})
        self.assertEqual(self.fails_with("/broken", 503, temporary=True).body, {})

    def test_an_answer_that_is_not_json(self):
        self.fails_with("/page", 502, temporary=True)

    def test_stops_at_the_size_limit(self):
        with mock.patch.object(web, "BIGGEST_ANSWER", 1000):
            self.fails_with("/huge", 413, temporary=False)

    def test_an_answer_that_breaks_off_half_way(self):
        self.fails_with("/half", 502, temporary=True)
        self.fails_with("/half-in-pieces", 0, temporary=True)
        self.fails_with("/nothing", 0, temporary=True)
        self.assertEqual(self.fails_with("/half-refused", 403, temporary=False).body, {})

    def test_no_answer_at_all(self):
        with mock.patch.object(web._opener, "open", side_effect=TimeoutError("timed out")) as opened:
            self.assertTrue(self.fails_with("/ok", 408, temporary=True).too_slow)
        self.assertEqual(opened.call_args.kwargs, {"timeout": 20})  # or we'd wait forever
        with mock.patch.object(web._opener, "open", side_effect=urllib.error.URLError("no internet")):
            self.assertFalse(self.fails_with("/ok", 0, temporary=True).too_slow)

    def test_which_problems_may_go_away(self):
        many = (0, 400, 401, 403, 404, 408, 413, 429, 432, 500, 502, 503, 504)
        self.assertEqual([status for status in many if web.WebError("", status).temporary], [0, 408, 429, 500, 502, 503, 504])
        self.assertEqual([status for status in many if web.WebError("", status).too_slow], [408, 504])


class RobotsTxt(unittest.TestCase):
    """The only thing we fetch from sites that aren't on our list."""

    def answers(self, status, body=b"", headers=None):
        """What get_robots_txt says when a site answers like this. No real site is asked."""
        headers = {"Content-Length": str(len(body)), **(headers or {})}
        if status == 200:
            answer = {"return_value": io.BytesIO(body)}
        else:
            answer = {"side_effect": urllib.error.HTTPError("https://a.org/robots.txt", status, "", headers, io.BytesIO(body))}
        with mock.patch.object(web._opener, "open", **answer) as opened:
            said = web.get_robots_txt("a.org")
        self.assertEqual(opened.call_args.args[0].full_url, "https://a.org/robots.txt")
        self.assertEqual(opened.call_args.kwargs, {"timeout": 10})
        return said

    def test_what_sites_answer(self):
        self.assertEqual(self.answers(200, "User-agent: *\nDisallow: /घर".encode()), "User-agent: *\nDisallow: /घर")
        self.assertEqual(self.answers(200, b"\xff\xfe"), "\ufffd\ufffd")
        self.assertEqual(self.answers(200, "\ufeffDisallow: /".encode()), "Disallow: /")  # without the mark that nobody sees
        self.assertEqual([self.answers(status) for status in (404, 410)], ["", ""])          # it has no such file
        self.assertEqual([self.answers(status) for status in (401, 403, 429, 503)], [None] * 4)  # it won't tell us
        with mock.patch.object(web._opener, "open", side_effect=TimeoutError):
            self.assertIsNone(web.get_robots_txt("a.org"))

    def test_a_file_that_is_too_big_is_cut(self):
        with mock.patch.object(web, "BIGGEST_ANSWER", 3):
            self.assertEqual(self.answers(200, b"Allow: /"), "All")

    def test_a_site_that_never_gets_to_the_end(self):
        test_is_over = threading.Event()
        self.addCleanup(test_is_over.set)

        def send_slowly(*args, **more):
            test_is_over.wait(5)
            return io.BytesIO(b"Allow: /")

        start = time.monotonic()
        with mock.patch.object(web, "SECONDS_FOR_ROBOTS_TXT", 0.01), mock.patch.object(web._opener, "open", send_slowly):
            self.assertIsNone(web.get_robots_txt("a.org"))
        self.assertLess(time.monotonic() - start, 3)

    def test_it_may_be_sent_on_to_the_same_site_with_or_without_www(self):
        def ask(site, *answers):
            with mock.patch.object(web._opener, "open", side_effect=answers) as opened:
                said = web.get_robots_txt(site)
            return said, [call.args[0].full_url for call in opened.call_args_list]

        moved = urllib.error.HTTPError("", 301, "", {}, io.BytesIO())
        a, www = "https://a.org/robots.txt", "https://www.a.org/robots.txt"
        self.assertEqual(ask("a.org", moved, io.BytesIO(b"Disallow: /x")), ("Disallow: /x", [a, www]))
        self.assertEqual(ask("www.a.org", moved, io.BytesIO(b"Disallow: /x")), ("Disallow: /x", [www, a]))
        self.assertEqual(ask("a.org", moved, moved), (None, [a, www]))  # and no further
        self.assertEqual(ask("www.router", moved), (None, ["https://www.router/robots.txt"]))  # "router" is at home

    def test_a_name_or_a_redirect_that_makes_no_sense(self):
        for problem in (ValueError("Invalid IPv6 URL"), UnicodeError("label too long")):
            with (self.subTest(problem), mock.patch.object(web._opener, "open", side_effect=problem),
                  mock.patch.object(threading, "excepthook") as complaint):
                self.assertIsNone(web.get_robots_txt("a.org"))
                complaint.assert_not_called()

    def test_only_real_websites_are_asked(self):
        for site in ("localhost", "127.0.0.1", "192.168.0.1", "router", "a.org:8080", "a.org/x", "user@a.org", "", "::1"):
            with self.subTest(site), mock.patch.object(web._opener, "open", return_value=io.BytesIO()) as opened:
                self.assertIsNone(web.get_robots_txt(site))
                opened.assert_not_called()


class AllowedSites(unittest.TestCase):
    def test_refuses_everything_not_on_the_list(self):
        for address in (
            "http://youtube.googleapis.com/x",              # not https
            "https://example.com/x",
            "https://youtube.googleapis.com.example.com/x",  # looks right, isn't
            "https://youtube.googleapis.com@example.com/x",
            "https://127.0.0.1/x",
            "file:///C:/Windows/win.ini",
            "http://api.tavily.com/search",
            "https://api.tavily.com:443@example.com/search",
        ):
            with self.subTest(address):
                with self.assertRaises(ValueError):
                    web.get_json(address)
                with self.assertRaises(ValueError):
                    web.post_json(address, {})
