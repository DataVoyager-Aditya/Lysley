import unittest
from datetime import datetime, timezone

import store
from quota import Quota, QuotaError, WatchTime, pacific_day


def utc(*parts):
    return datetime(*parts, tzinfo=timezone.utc)


class PacificDay(unittest.TestCase):
    def test_midnight_in_california(self):
        for moment, day in (
            (utc(2026, 12, 22, 7, 59), "2026-12-21"),  # winter: midnight is 08:00 UTC
            (utc(2026, 12, 22, 8, 0), "2026-12-22"),
            (utc(2026, 7, 1, 6, 59), "2026-06-30"),    # summer: midnight is 07:00 UTC
            (utc(2026, 7, 1, 7, 0), "2026-07-01"),
            (utc(2026, 3, 8, 7, 59), "2026-03-07"),    # the day summer time starts
            (utc(2026, 3, 9, 7, 0), "2026-03-09"),
            (utc(2026, 11, 1, 7, 0), "2026-11-01"),    # the day it ends
            (utc(2026, 11, 2, 7, 59), "2026-11-01"),
        ):
            with self.subTest(moment=moment.isoformat()):
                self.assertEqual(pacific_day(moment), day)


class Purses(unittest.TestCase):
    def setUp(self):
        self.db = store.open_database(":memory:")
        self.now = utc(2026, 12, 22, 12, 0)
        self.quota = Quota(self.db, clock=lambda: self.now)

    def tearDown(self):
        self.db.close()

    def test_stops_at_the_limit_and_refills_the_next_day(self):
        for _ in range(100):
            self.quota.spend("search", "search")
        with self.assertRaises(QuotaError):
            self.quota.spend("search", "search")
        self.assertEqual(self.quota.used_today("search"), 100)  # the refused call isn't counted

        self.quota.spend("other", "videos")  # the other purse is separate
        self.now = utc(2026, 12, 23, 8, 0)
        self.quota.spend("search", "search")
        self.assertEqual(self.quota.used_today("search"), 1)

    def test_eight_hours_of_video_a_day(self):
        watch = WatchTime(self.db, clock=lambda: self.now)
        watch.check(8 * 3600)
        watch.note(7 * 3600)
        watch.check(3600)
        with self.assertRaisesRegex(QuotaError, "8 hours of video"):
            watch.check(3601)
        self.assertEqual(watch.used_today(), 7 * 3600)
        self.now = utc(2026, 12, 23, 8, 0)
        self.assertEqual(watch.used_today(), 0)
