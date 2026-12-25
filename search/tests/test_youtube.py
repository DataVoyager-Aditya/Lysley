import unittest

import store
import web
from quota import Quota, QuotaError
from tests.fakes import FakeYouTube, refusal, video
from youtube import YouTube, YouTubeError, YouTubeKeyError, seconds_long

KEY = "not-a-real-key"


def video_id(number):
    return f"video{number:06}"  # every YouTube video id has 11 characters


class YouTubeTest(unittest.TestCase):
    def setUp(self):
        self.db = store.open_database(":memory:")
        self.quota = Quota(self.db)
        self.site = FakeYouTube()
        self.waits = []
        self.youtube = YouTube(KEY, self.quota, store.SavedAnswers(self.db),
                               self.site.get_json, self.waits.append)

    def tearDown(self):
        self.db.close()

    def spent(self):
        return self.quota.used_today("search"), self.quota.used_today("other")


class Rules(YouTubeTest):
    def test_we_never_ask_for_likes_views_or_comments(self):
        self.site.playlists["PL1"] = []
        self.youtube.find_channel("@teacher")
        self.youtube.search_channels("A Teacher")
        self.youtube.playlist_page("PL1")
        self.youtube.search_playlists("calculus", "en")
        self.youtube.search("chain rule", "en")
        self.youtube.details([video_id(1)])

        self.assertEqual({method for method, _, _ in self.site.calls},
                         {"channels", "playlistItems", "search", "videos"})
        for method, parameters, _ in self.site.calls:
            asked = f"{parameters['part']} {parameters['fields']}".lower()  # both are always there
            for banned in ("statistics", "like", "view", "comment", "subscriber", "caption", "*"):
                self.assertNotIn(banned, asked, method)

    def test_the_key_travels_in_a_header_and_never_in_the_address(self):
        self.youtube.search("chain rule", "en")
        _, parameters, headers = self.site.calls[0]
        self.assertEqual(headers, {"X-Goog-Api-Key": KEY})
        self.assertNotIn(KEY, str(parameters))
        saved = self.db.execute("select question || answer from saved_answers").fetchone()[0]
        self.assertNotIn(KEY, saved)


class Costs(YouTubeTest):
    def test_the_same_question_twice_costs_once(self):
        self.site.searches["chain rule"] = [video_id(2), video_id(1)]
        for _ in range(2):
            self.assertEqual(self.youtube.search("chain rule", "en"), [video_id(2), video_id(1)])
        self.assertEqual(self.spent(), (1, 0))
        self.youtube.search("chain rule", "hi")  # another language is another question
        self.assertEqual(self.spent(), (2, 0))

    def test_one_unit_covers_50_videos(self):
        ids = [video_id(n) for n in range(120)]
        self.site.videos = {v: video() for v in ids}
        self.assertEqual(len(self.youtube.details(ids + ids)), 120)
        self.assertEqual(self.spent(), (0, 3))
        self.youtube.details(ids + [video_id(999)])  # only the new one is asked about
        self.assertEqual(self.spent(), (0, 4))
        self.assertEqual(self.site.calls[-1][1]["id"], video_id(999))


class Trouble(YouTubeTest):
    def test_tries_again_after_a_hiccup_and_counts_every_try(self):
        self.site.problems = [refusal(503), web.WebError("No answer")]
        self.youtube.search("chain rule", "en")
        self.assertEqual(self.waits, [2, 4])
        self.assertEqual(self.spent(), (3, 0))

    def test_waits_when_youtube_says_we_ask_too_fast(self):
        self.site.playlists["PL1"] = []
        self.site.problems = [refusal(403, "rateLimitExceeded"),
                              refusal(429, "RATE_LIMIT_EXCEEDED", "limit 'Queries per minute'")]
        self.assertIsNotNone(self.youtube.playlist_page("PL1"))
        self.assertEqual(self.waits, [2, 4])
        self.site.problems = [refusal(403, "rateLimitExceeded")] * 3
        with self.assertRaises(YouTubeError):  # must not look like a playlist that is gone
            self.youtube.playlist_page("PL2")

    def test_gives_up_after_three_tries(self):
        self.site.problems = [refusal(500)] * 3
        with self.assertRaises(YouTubeError):
            self.youtube.search("chain rule", "en")
        self.assertEqual(self.spent(), (3, 0))

    def test_stops_at_once_when_youtube_says_the_day_is_used_up(self):
        for problem in (
            refusal(403, "quotaExceeded"),
            refusal(429, "RATE_LIMIT_EXCEEDED", "Quota exceeded for quota metric 'Search Queries' "
                                                "and limit 'Search Queries per day'"),
        ):
            with self.subTest(problem.status), self.assertRaises(QuotaError):
                self.site.problems = [problem]
                self.youtube.search("chain rule", "en")
        self.assertEqual(self.waits, [])

    def test_a_bad_key_is_explained_in_plain_words(self):
        for code, words in (("API_KEY_INVALID", "not valid"), ("SERVICE_DISABLED", "Switch it on"),
                            ("API_KEY_SERVICE_BLOCKED", "allowed list"),
                            ("API_KEY_IP_ADDRESS_BLOCKED", "None")):
            with self.subTest(code), self.assertRaisesRegex(YouTubeKeyError, words):
                self.site.problems = [refusal(400, code)]
                self.youtube.search("chain rule", "en")

    def test_a_mistake_in_our_question_is_reported_in_youtubes_words(self):
        self.site.problems = [refusal(400, "", "Invalid field selection titel")] * 2
        with self.assertRaisesRegex(YouTubeError, "Invalid field selection titel"):
            self.youtube.search("chain rule", "en")
        with self.assertRaises(YouTubeError):
            self.youtube.playlist_page("PL1")  # must not look like a playlist that is gone
        self.assertEqual(self.spent(), (1, 1))  # asking again would not help


class Answers(YouTubeTest):
    def test_a_channel_by_any_kind_of_address(self):
        channel_id = "UCoHhuummRZaIVX7bD4t2czg"
        self.site.channels = {"@professorleonard": (channel_id, "Professor Leonard"), "patrickJMT": ("UC2", "patrickJMT"),
                              "@गणित": ("UC3", "गणित")}
        for address, name in (
            ("@professorleonard", "Professor Leonard"),
            ("https://www.youtube.com/@professorleonard/videos", "Professor Leonard"),
            ("youtube.com/c/professorleonard/", "Professor Leonard"),
            ("https://m.youtube.com/professorleonard", "Professor Leonard"),
            (f"https://www.youtube.com/channel/{channel_id}?view_as=x", "Professor Leonard"),
            ("https://www.youtube.com/user/patrickJMT", "patrickJMT"),
            ("https://www.youtube.com/@%E0%A4%97%E0%A4%A3%E0%A4%BF%E0%A4%A4", "गणित"),
        ):
            with self.subTest(address):
                self.assertEqual(self.youtube.find_channel(address)["name"], name)
        self.assertIsNone(self.youtube.find_channel("@nobody"))

    def test_an_address_without_a_channel_costs_nothing(self):
        for address in ("", "https://example.org/@", "https://youtube.com/watch?v=abc", "https://youtube.com/playlist?list=PL1",
                        "https://youtu.be/abcdefghijk"):
            with self.subTest(address):
                self.assertIsNone(self.youtube.find_channel(address))
        self.assertEqual(self.site.calls, [])

    def test_the_search_for_channels(self):
        self.site.channels = {"@a": ("UC1", "Professor Leonard"), "@b": ("UC2", "Leonard Cohen"), "@c": ("UC3", "Patrick")}
        self.assertEqual(self.youtube.search_channels("Professor Leonard"),
                         [{"id": "UC1", "name": "Professor Leonard"}, {"id": "UC2", "name": "Leonard Cohen"}])
        self.assertEqual(self.spent(), (1, 0))

    def test_a_search_asks_only_for_videos_we_could_use(self):
        self.youtube.search("chain rule", "hi", "long")
        asked = self.site.calls[0][1]
        self.assertEqual({name: asked[name] for name in (
            "videoDuration", "videoEmbeddable", "safeSearch", "regionCode", "relevanceLanguage",
        )}, {"videoDuration": "long", "videoEmbeddable": "true", "safeSearch": "strict",
             "regionCode": "IN", "relevanceLanguage": "hi"})

    def test_a_search_can_stay_inside_one_channel(self):
        self.site.searches = {"chain rule": [video_id(1)], ("chain rule", "UC1"): [video_id(2)]}
        self.assertEqual(self.youtube.search("chain rule", "en"), [video_id(1)])
        self.assertEqual(self.youtube.search("chain rule", "en", channel_id="UC1"), [video_id(2)])

    def test_playlists(self):
        ids = [video_id(n) for n in range(60)]
        self.site.videos = {v: video(f"Lesson {v}") for v in ids}
        self.site.searches["calculus course"] = ["PL1"]
        self.site.playlists["PL1"] = ids
        self.assertEqual(self.youtube.search_playlists("calculus course", "en"), ["PL1"])
        first = self.youtube.playlist_page("PL1")
        self.assertEqual((first["size"], len(first["videos"])), (60, 50))
        self.assertEqual(first["videos"][0], {"video_id": ids[0], "title": f"Lesson {ids[0]}"})
        last = self.youtube.playlist_page("PL1", first["next_page"])
        self.assertEqual((len(last["videos"]), last["next_page"]), (10, None))
        self.assertIsNone(self.youtube.playlist_page("PL-gone"))

    def facts(self, **changes):
        """What we make of one video that differs from a normal one in some way."""
        item = video()
        for part, values in changes.items():
            item[part].update(values)
            for name in [name for name, value in values.items() if value is None]:
                del item[part][name]
        self.site.videos = {video_id(1): item}
        self.db.execute("delete from saved_answers")
        return self.youtube.details([video_id(1)])[video_id(1)]

    def test_a_normal_video(self):
        self.assertEqual(self.facts(), {
            "title": "The chain rule", "channel_id": "UC-somebody", "channel": "UC-somebody channel",
            "language": "", "seconds": 600, "live": False, "public": True, "embeddable": True,
            "made_for_kids": False, "age_restricted": False, "plays_here": True,
        })

    def test_facts_that_rule_a_video_out(self):
        for fact, value, changes in (
            ("language", "hi", {"snippet": {"defaultAudioLanguage": "hi-IN"}}),
            ("live", True, {"snippet": {"liveBroadcastContent": "upcoming"}}),
            ("seconds", 0, {"contentDetails": {"duration": None}}),
            ("public", False, {"status": {"privacyStatus": "unlisted"}}),
            ("public", False, {"status": {"uploadStatus": "uploaded"}}),
            ("embeddable", False, {"status": {"embeddable": False}}),
            ("made_for_kids", True, {"status": {"madeForKids": True}}),
            ("made_for_kids", False, {"status": {"madeForKids": None}}),  # not said
            ("age_restricted", True, {"contentDetails": {"contentRating": {"ytRating": "ytAgeRestricted"}}}),
            ("plays_here", False, {"contentDetails": {"regionRestriction": {"blocked": ["DE", "IN"]}}}),
            ("plays_here", False, {"contentDetails": {"regionRestriction": {"allowed": ["US"]}}}),
            ("plays_here", False, {"contentDetails": {"regionRestriction": {"allowed": []}}}),
            ("plays_here", True, {"contentDetails": {"regionRestriction": {"allowed": ["IN"]}}}),
            ("plays_here", True, {"contentDetails": {"regionRestriction": {"blocked": ["DE"]}}}),
        ):
            with self.subTest(changes):
                self.assertEqual(self.facts(**changes)[fact], value)

    def test_a_deleted_video_is_none_and_we_remember_that(self):
        for _ in range(2):
            self.assertEqual(self.youtube.details([video_id(5)]), {video_id(5): None})
        self.assertEqual(self.spent(), (0, 1))

    def test_lengths(self):
        for text, seconds in (("PT45S", 45), ("PT12M", 720), ("PT1H2M10S", 3730),
                              ("P1DT2H", 93600), ("P0D", 0), (None, 0), ("nonsense", 0)):
            with self.subTest(text):
                self.assertEqual(seconds_long(text), seconds)
