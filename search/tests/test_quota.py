import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from threading import Barrier

from quota import Quota, QuotaError, pacific_day
from store import open_library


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
    def test_two_connections_cannot_both_spend_the_last_search(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "library.db"
            clock = lambda: utc(2026, 12, 22, 12, 0)
            with closing(open_library(db)) as connection:
                quota = Quota(connection, clock)
                for _ in range(99):
                    quota.spend("search", "search")

            together = Barrier(2, timeout=5)

            def spend():
                with closing(open_library(db)) as connection:
                    together.wait()
                    try:
                        Quota(connection, clock).spend("search", "search")
                    except QuotaError:
                        return False
                    return True

            with ThreadPoolExecutor(2) as workers:
                calls = [workers.submit(spend) for _ in range(2)]
                self.assertEqual(sum(call.result() for call in calls), 1)

    def test_stops_at_the_limit_and_refills_the_next_day(self):
        db, self.now = open_library(":memory:"), utc(2026, 12, 22, 12, 0)
        self.addCleanup(db.close)
        quota = Quota(db, clock=lambda: self.now)
        for _ in range(100):
            quota.spend("search", "search")
        with self.assertRaisesRegex(QuotaError, "1:30 pm"):
            quota.spend("search", "search")
        self.assertEqual(quota.used_today("search"), 100)  # the refused call isn't counted
        quota.spend("other", "videos")  # the other purse is separate
        self.now = utc(2026, 12, 23, 8, 0)
        quota.spend("search", "search")
        self.assertEqual(quota.used_today("search"), 1)


if __name__ == "__main__":
    unittest.main()
