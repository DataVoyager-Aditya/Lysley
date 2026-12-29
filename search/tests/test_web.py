"""web.py against a tiny web server on this computer, so the real network code runs."""

import json
import threading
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

    do_PUT = do_POST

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
        for header in ("api-subscription-key", "X-Goog-Api-Key"):
            with self.subTest(header), self.assertRaises(web.WebError) as caught:
                web.post_json(self.home + "/refused-with-our-key", {}, {header: 'AIza"123'})
            self.assertEqual(caught.exception.body["error"]["message"], "Consumer 'api_key:(our key)' has been suspended")

    def test_leaving_a_file(self):
        with mock.patch.object(web, "_is_store", return_value=True):
            web.put_file(self.home + "/echo", b"sound", "audio/aac")
        method, _, headers = FakeSite.seen[-1]
        headers = {name.lower(): value for name, value in headers.items()}
        self.assertEqual((method, headers["content-type"], headers["x-ms-blob-type"]), ("PUT", "audio/aac", "BlockBlob"))
        self.assertNotIn("api-subscription-key", headers)

    def test_never_follows_a_redirect(self):
        FakeSite.seen.clear()
        self.fails_with("/redirect", 302, temporary=False)
        self.assertEqual([path for _, path, _ in FakeSite.seen], ["/redirect"])
        with self.assertRaises(web.WebError):
            web.post_json(self.home + "/redirect", {})
        self.assertEqual(len(FakeSite.seen), 2)

    def test_only_public_publisher_redirects_within_the_same_https_host(self):
        handler = web._PublisherRedirects()
        start = urllib.request.Request("https://learn.microsoft.com/azure/architecture/old")
        new = "https://learn.microsoft.com/en-us/azure/architecture/new"
        self.assertEqual(handler.redirect_request(start, None, 301, "Moved", {}, new).full_url, new)
        for address in ("http://learn.microsoft.com/new", "https://docs.python.org/new",
                        "https://user@learn.microsoft.com/new", "https://learn.microsoft.com:444/new"):
            self.assertIsNone(handler.redirect_request(start, None, 301, "Moved", {}, address))

    def test_says_whether_trying_again_may_help(self):
        self.assertEqual(self.fails_with("/refused", 403, temporary=False).body,
                         {"error": {"message": "no"}})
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


class AllowedSites(unittest.TestCase):
    def test_refuses_everything_not_on_the_list(self):
        for address in (
            "http://api.sarvam.ai/x",              # not https
            "https://www.youtube.com/watch?v=x",    # programs may only use YouTube's API
            "https://example.com/x",
            "https://api.sarvam.ai.example.com/x",  # looks right, isn't
            "https://api.sarvam.ai@example.com/x",
            "https://api.sarvam.ai:443@example.com/x",
            "https://x.blob.core.windows.net.example.com/x",
            "https://blob.core.windows.net@example.com/x",
            "http://files.blob.core.windows.net/x",
            "https://127.0.0.1/x",
            "file:///C:/Windows/win.ini",
        ):
            with self.subTest(address):
                with self.assertRaises(ValueError):
                    web.get_json(address)
                with self.assertRaises(ValueError):
                    web.post_json(address, {})
                with self.assertRaises(ValueError):
                    web.put_file(address, b"", "audio/aac")

    def test_files_only_go_to_stores(self):
        for address, allowed in (("https://api.sarvam.ai/x", False), ("https://youtube.googleapis.com/x", False),
                                 ("https://files.blob.core.windows.net/x?sig=1", True)):
            with self.subTest(address), mock.patch.object(web._opener, "open", side_effect=TimeoutError):
                with self.assertRaises(web.WebError if allowed else ValueError):
                    web.put_file(address, b"", "audio/aac")


if __name__ == "__main__":
    unittest.main()
