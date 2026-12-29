import unittest

import web
from quota import Quota, QuotaError
from store import SavedAnswers, open_library
from tests.fakes import FakeYouTube, video, youtube_error
from youtube import YouTube, YouTubeError, seconds_long


def number(count):
    return f"video{count:06}"  # every id at YouTube has 11 characters


class YouTubeTest(unittest.TestCase):
    def setUp(self):
        self.db = open_library(":memory:")
        self.addCleanup(self.db.close)
        self.site, self.quota, self.waits = FakeYouTube(), Quota(self.db), []
        self.youtube = YouTube(self.site.KEY, self.quota, SavedAnswers(self.db), self.site, self.waits.append)

    def spent(self):
        return self.quota.used_today("search"), self.quota.used_today("other")

    def test_cached_candidates_reuse_only_relevant_videos_without_search_quota(self):
        self.site.videos = {number(1): video("Learn sewing"), number(2): video("Learn calculus")}
        self.youtube.details(list(self.site.videos))
        self.assertEqual(self.youtube.cached_candidates(["Sewing"]), [number(1)])
        self.assertEqual(self.spent(), (0, 1))

    def test_we_never_ask_for_likes_views_or_comments(self):
        self.youtube.search("sewing", "en")
        self.youtube.details([number(1)])
        self.assertEqual([method for method, _ in self.site.calls], ["search", "videos"])
        for method, parameters in self.site.calls:
            asked = f"{parameters['part']} {parameters['fields']}".lower()
            for banned in ("statistics", "like", "view", "comment", "subscriber", "caption", "*"):
                self.assertNotIn(banned, asked, method)

    def test_a_search(self):
        self.site.searches["sewing in odia"] = [number(2), number(1)]
        self.assertEqual(self.youtube.search("sewing in odia", "od", "medium"), [number(2), number(1)])
        asked = self.site.calls[0][1]
        self.assertEqual((asked["relevanceLanguage"], asked["videoDuration"], asked["regionCode"]), ("or", "medium", "IN"))
        self.assertEqual(self.youtube.search("nothing at all", "en"), [])

    def test_the_same_question_twice_costs_once(self):
        self.site.searches["sewing"] = [number(1)]
        for _ in range(2):
            self.youtube.search("sewing", "en")
        self.assertEqual(self.spent(), (1, 0))
        self.youtube.search("sewing", "hi")
        self.assertEqual(self.spent(), (2, 0))
        ids = [number(count) for count in range(120)]
        self.site.videos = {one: video() for one in ids}
        self.assertEqual(len(self.youtube.details(ids)), 120)
        self.assertEqual(self.spent(), (2, 3))  # one unit covers 50 videos
        for _ in range(2):
            self.assertEqual(self.youtube.details([*ids, number(999)])[number(999)], None)  # it is gone, and we remember that
        self.assertEqual(self.spent(), (2, 4))
        self.assertNotIn(self.site.KEY, "\n".join(self.db.iterdump()))

    def test_tries_again_after_a_hiccup_and_counts_every_try(self):
        self.site.problems = [youtube_error(503), web.WebError("No answer")]
        self.youtube.search("sewing", "en")
        self.assertEqual((self.waits, self.spent()), ([2, 4], (3, 0)))
        self.site.problems = [youtube_error(403, "rateLimitExceeded"), youtube_error(500), youtube_error(500)]
        with self.assertRaises(YouTubeError):
            self.youtube.search("cooking", "en")
        self.assertEqual(self.spent(), (6, 0))

    def test_expired_key_tries_backup_but_quota_failure_does_not(self):
        from unittest.mock import Mock
        online = Mock()
        online.get_json.side_effect = [youtube_error(400, "keyExpired"), {}, youtube_error(403, "quotaExceeded")]
        client = YouTube(("primary", "backup"), self.quota, SavedAnswers(self.db), online, self.waits.append)
        self.assertEqual(client.search("threading basics", "en"), [])
        with self.assertRaises(QuotaError):
            client.search("another topic", "en")
        self.assertEqual([entry.args[2]["X-Goog-Api-Key"] for entry in online.get_json.call_args_list], ["primary", "backup", "backup"])
        self.assertEqual(self.waits, [])
        online.reset_mock()
        online.get_json.side_effect = youtube_error(403, "quotaExceeded")
        fresh = YouTube(("primary", "backup"), self.quota, SavedAnswers(self.db), online, self.waits.append)
        with self.assertRaises(QuotaError):
            fresh.search("new topic", "en")
        online.get_json.assert_called_once()
        self.assertEqual(online.get_json.call_args.args[2]["X-Goog-Api-Key"], "primary")

    def test_stops_at_once_when_the_day_is_used_up(self):
        for problem in (youtube_error(403, "quotaExceeded"),
                        youtube_error(429, "RATE_LIMIT_EXCEEDED", "Quota exceeded for quota metric 'Search Queries' and limit 'Search Queries per day'")):
            with self.subTest(problem.status), self.assertRaisesRegex(QuotaError, "new one at midnight"):
                self.site.problems = [problem]
                self.youtube.search("sewing", "en")
        self.assertEqual(self.waits, [])

    def test_problems_in_plain_words(self):
        for problem, words in ((youtube_error(400, "API_KEY_INVALID"), "not valid"), (youtube_error(403, "SERVICE_DISABLED"), "Switch it on"),
                               (youtube_error(403, "API_KEY_SERVICE_BLOCKED"), "allowed list"), (youtube_error(403, "API_KEY_IP_ADDRESS_BLOCKED"), "None"),
                               (youtube_error(400, "", "Invalid field selection titel"), "Invalid field selection titel"),
                               (web.WebError("Strange", 404, {"error": "text"}), "Strange")):
            with self.subTest(words), self.assertRaisesRegex(YouTubeError, words):
                self.site.problems = [problem]
                self.youtube.search("sewing", "en")
        with self.assertRaisesRegex(YouTubeError, "need a key for YouTube"):
            YouTube(None, self.quota, SavedAnswers(self.db), self.site).search("sewing", "en")

    def facts(self, **changes):
        item = video()
        for part, values in changes.items():
            item[part].update(values)
        self.site.videos = {number(1): item}
        self.db.execute("delete from saved_answers")
        return self.youtube.details([number(1)])[number(1)]

    def test_facts(self):
        self.assertEqual(self.facts(snippet={"description": "0:00 Hello"}), {
            "title": "How to thread a sewing machine", "description": "0:00 Hello", "channel": "A Teacher", "language": "", "seconds": 600,
            "live": False, "public": True, "embeddable": True, "made_for_kids": False, "age_restricted": False, "plays_here": True})
        for fact, value, changes in (
            ("language", "hi", {"snippet": {"defaultAudioLanguage": "hi-IN"}}),
            ("language", "od", {"snippet": {"defaultAudioLanguage": "or"}}),
            ("live", True, {"snippet": {"liveBroadcastContent": "upcoming"}}),
            ("public", False, {"status": {"privacyStatus": "unlisted"}}),
            ("public", False, {"status": {"uploadStatus": "uploaded"}}),
            ("embeddable", False, {"status": {"embeddable": False}}),
            ("made_for_kids", True, {"status": {"madeForKids": True}}),
            ("age_restricted", True, {"contentDetails": {"contentRating": {"ytRating": "ytAgeRestricted"}}}),
            ("plays_here", False, {"contentDetails": {"regionRestriction": {"blocked": ["DE", "IN"]}}}),
            ("plays_here", False, {"contentDetails": {"regionRestriction": {"allowed": ["US"]}}}),
            ("plays_here", False, {"contentDetails": {"regionRestriction": {"allowed": []}}}),
            ("plays_here", True, {"contentDetails": {"regionRestriction": {"allowed": ["IN"]}}}),
        ):
            with self.subTest(changes):
                self.assertEqual(self.facts(**changes)[fact], value)

    def test_lengths(self):
        for text, seconds in (("PT45S", 45), ("PT12M", 720), ("PT1H2M10S", 3730), ("P1DT2H", 93600), ("P0D", 0), (None, 0), ("nonsense", 0)):
            with self.subTest(text):
                self.assertEqual(seconds_long(text), seconds)


if __name__ == "__main__":
    unittest.main()
