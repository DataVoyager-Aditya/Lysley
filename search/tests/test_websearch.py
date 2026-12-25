import unittest

from tests.fakes import FakeWeb, tavily_error
from web import WebError, get_robots_txt
from websearch import NAMES, OFF_LIMITS, SearchError, SearchStops, WebSearch


class WebTest(unittest.TestCase):
    def setUp(self):
        self.web = FakeWeb()
        self.waits = []
        self.search = WebSearch("tavily key", self.web.post_json, self.web.get_robots_txt, self.waits.append)


class SearchingTheWeb(WebTest):
    def test_a_search_brings_the_text_of_the_pages(self):
        pages = {"https://a.org/x": "I learned a lot.", "https://b.org/y": "So did I."}
        self.web.pages["calculus forum"] = {**pages, "https://old.reddit.com/r/calculus": "We don't go there."}
        self.assertEqual(self.search.pages("calculus forum"), pages)

    def test_a_page_whose_text_is_missing(self):
        self.web.post_json = lambda *question: {"results": [
            {"url": "https://a.org", "content": "The short text.", "raw_content": None},
            {"url": "https://b.org", "content": "The short text."}]}
        search = WebSearch("tavily key", self.web.post_json, self.web.get_robots_txt)
        self.assertEqual(set(search.pages("calculus").values()), {"The short text."})

    def test_a_result_without_an_address_is_left_out(self):
        search = WebSearch("tavily key", lambda *question: {"results": [
            {"url": None, "title": "x", "content": "y"}, {"url": "https://a.org", "title": None, "content": "Text"}]}, None)
        self.assertEqual(search.pages("calculus"), {"https://a.org": "Text"})
        self.assertEqual(search.threads("calculus", ["a.org"]), {"https://a.org": "\nText"})

    def test_an_answer_in_a_shape_we_do_not_know(self):
        for answer in ({}, {"results": None}, {"results": ["https://a.org"]}, {"results": [{"content": "No address"}]}):
            with self.subTest(answer), self.assertRaisesRegex(SearchError, "a shape that we don't know"):
                WebSearch("tavily key", lambda *question: answer, None).pages("calculus")

    def test_a_hiccup(self):
        self.web.problems = [tavily_error(500), tavily_error(429)]
        self.web.pages["calculus"] = {"https://a.org": "Text"}
        self.assertEqual(len(self.search.pages("calculus")), 1)
        self.assertEqual(self.waits, [5, 60])

    def test_problems(self):
        for problems, kind, words in (
            ([tavily_error(401, "Unauthorized")], SearchStops, "key in search/.env is not valid"),
            ([tavily_error(432, "plan limit")], SearchStops, "free web searches are used up"),
            ([tavily_error(433, "limit")], SearchStops, "free web searches are used up"),
            ([WebError("No answer from api.tavily.com")] * 3, SearchStops, "Try again in a few minutes. .No answer"),
            ([tavily_error(400, "Query is empty")], SearchError, "Query is empty"),
            ([WebError("Error 422", 422, {"detail": [{"msg": "Input should be a string"}]})], SearchError, "Error 422"),
        ):
            with self.subTest(words), self.assertRaisesRegex(SearchError, words) as caught:
                self.web.problems = list(problems)
                self.search.pages("calculus")
            self.assertIs(type(caught.exception), kind)

    def test_without_a_key_it_asks_nothing(self):
        with self.assertRaisesRegex(SearchStops, "we need a Tavily key"):
            WebSearch(None, self.web.post_json, self.web.get_robots_txt).pages("calculus")
        self.assertEqual(self.web.searches, [])


class RobotsTxt(WebTest):
    def may_read(self, robots_txt, address="https://a.org/blog/x?page=2"):
        self.setUp()
        self.web.robots["a.org"] = robots_txt
        return self.search.may_read([address]) == [address]

    def test_what_a_site_says(self):
        for robots_txt, answer in (
            ("", True),                                               # it has no such file
            (None, False),                                            # it refuses to tell us
            ("<html>Not found</html>", True),
            ("User-agent: *\nDisallow: /admin/", True),
            ("User-agent: *\nDisallow: /", False),
            ("User-agent: *\nDisallow: /blog/", False),
            ("User-agent: *\nDisallow: /*", False),
            ("User-agent: *\r\nDisallow: /blog/** # keep out\r\nAllow: /", False),
            ("User-agent: *\nDisallow: /*/x", False),
            ("User-agent: *\nDisallow: /*/y", True),
            ("User-agent: *\nDisallow: /*x*blog", True),              # they stand there, but the other way round
            ("User-agent: *\nDisallow: /*x*x", True),                 # there is only one "x"
            ("User-agent: *\nDisallow: /b*x*page=", False),
            ("User-agent: *\nDisallow: /*?page=2$", False),
            ("User-agent: *\nDisallow: /blog/x$", True),              # this is only the page without a "?"
            ("User-agent: *\nDisallow: /blog/x?page=2$", False),
            ("User-agent: *\nDisallow: /%62log/", False),             # "%62" is another way to write "b"
            ("User-agent: *\nDisallow: /\nAllow: /blog/", True),      # the longer rule wins
            ("User-agent: *\nAllow: /blog/\nDisallow: /blog/x", False),
            ("User-agent: *\nDisallow: /blog/\nAllow: /blog/", True),  # equally long, so the friendlier one does
            ("User-agent: *\nDisallow:", True),
            ("Disallow: /\nUser-agent: *\nAllow: /", True),          # a rule for nobody
            ("User-agent: *\nCrawl-delay: 5\nDisallow: /", False),
            ("User-agent: *\nDisallow: /blog/\nUser-agent: *\nDisallow: /admin/", False),  # both parts count
            ("User-agent: *\nDisallow: /search/*\nAllow: /", True),
            ("User-agent: *\n\nDisallow: /", False),
            ("User-agent: *\nDisallow: /admin/\n \nDisallow: /blog/", False),
            ("User-agent: Google-Extended\nDisallow: /", False),
            ("User-agent: GPTBot\nUser-agent: Google-Extended\nDisallow: /\n\nUser-agent: *\nAllow: /", False),
            ("User-agent: Google-Extended\nUser-agent: GPTBot\nDisallow: /\n\nUser-agent: *\nAllow: /", False),
            ("User-agent: Google-Extended\nAllow: /\n\nUser-agent: *\nDisallow: /", False),  # we aren't Google
            ("User-agent: GPTBot\nDisallow: /\n\nUser-agent: *\nAllow: /", True),  # it only means somebody else
            ("User-agent: *\nContent-Signal: search=yes, ai-train=no\nAllow: /", False),
            ("User-Agent: *\nContent-signal: ai-input = no", False),
            ("User-agent: *\nContent-Signal: AI-Train=No", False),
            ("User-agent: *\nContent-Signal: search=yes, ai-train=yes, ai-input=yes\nAllow: /", True),
        ):
            with self.subTest(robots_txt):
                self.assertEqual(self.may_read(robots_txt), answer)
        self.assertFalse(self.may_read("User-agent: *\nDisallow: /blog/", "https://a.org/%62log/x"))
        self.assertTrue(self.may_read("User-agent: *\nDisallow: /a$", "https://a.org/a/a"))

    def test_a_no_to_the_ai_of_google_or_to_an_ai_that_opens_single_pages_is_a_no_to_us(self):
        for name in ("Google-Extended", "ChatGPT-User", "Claude-User", "Perplexity-User"):
            self.assertIn(name.lower(), NAMES)
            self.assertFalse(self.may_read(f"User-agent: {name}\nDisallow: /\n\nUser-agent: *\nAllow: /"))

    def test_we_ask_every_site_only_once_and_keep_the_order(self):
        addresses = [f"https://site{number % 15}.org/{number}" for number in range(40)]
        self.web.robots["site3.org"] = None
        allowed = [address for address in addresses if "//site3." not in address]
        self.assertEqual(self.search.may_read(addresses), allowed)
        self.assertEqual(self.search.may_read(addresses[:5]), allowed[:4])
        self.assertEqual(len(self.web.visits), 15)


class OffLimits(WebTest):
    def test_if_tavily_sends_such_a_page_anyway_nobody_reads_it(self):
        addresses = ["https://old.reddit.com/r/calculus", "https://a.org/x", "https://quora.com/y", "https://notquora.com"]
        self.assertEqual(self.search.may_read(addresses), ["https://a.org/x", "https://notquora.com"])
        self.assertEqual(set(self.web.visits), {"a.org", "notquora.com"})

    def test_an_address_that_makes_no_sense(self):
        search = WebSearch("tavily key", self.web.post_json, get_robots_txt)  # the real one. Without a name, it asks nobody
        self.assertEqual(search.may_read(["https://[a/x", "nonsense", ""]), [])

    def test_sites_whose_rules_forbid_it_are_never_searched(self):
        for site in ("youtube.com", "reddit.com", "quora.com", "stackexchange.com", "instagram.com"):
            self.assertIn(site, OFF_LIMITS)
