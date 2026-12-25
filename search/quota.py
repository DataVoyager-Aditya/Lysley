"""Counts what we spend at Google, so we never run out by surprise: calls to YouTube's API, and hours that Gemini watches.

YouTube gives our project a free allowance every day, in two separate purses:

  search   100 search calls. Every extra page of results is another call.
  other    10,000 units for everything else. Each call we make costs 1 unit,
           and one call can cover 50 videos.

So searching is precious and everything else is nearly free. Both purses refill when a new day
starts for Google.

The counter only sees calls made from this computer, but all founders spend from the same purses.
Google's own page shows the true total: console.cloud.google.com -> IAM & Admin -> Quotas.
"""

from datetime import datetime, timedelta, timezone

DAILY_ALLOWANCE = {"search": 100, "other": 10_000}
WATCHING_A_DAY = 8 * 60 * 60  # seconds of YouTube video that Gemini watches for free
NEW_DAY = "at midnight in California. In India that is 1:30 pm, or 12:30 pm from mid-March to early November"


class QuotaError(Exception):
    """Today's allowance is used up."""


class Quota:
    def __init__(self, db, clock=lambda: datetime.now(timezone.utc)):
        self.db = db
        self.clock = clock

    def spend(self, purse, what):
        """Take 1 from a purse, or stop with a QuotaError if it is empty.

        We write the cost down before the call goes out. If the program crashes half way, we
        have counted too much, never too little. Failed calls cost quota too.
        """
        if self.used_today(purse) >= DAILY_ALLOWANCE[purse]:
            raise QuotaError(
                f"Today's YouTube allowance for '{purse}' is used up "
                f"({DAILY_ALLOWANCE[purse]} calls). It refills {NEW_DAY}."
            )
        now = self.clock()
        with self.db:
            self.db.execute("insert into quota_log values (?, ?, ?, ?)",
                            (pacific_day(now), purse, what, now.isoformat()))

    def used_today(self, purse):
        row = self.db.execute(
            "select count(*) from quota_log where day = ? and purse = ?",
            (pacific_day(self.clock()), purse),
        ).fetchone()
        return row[0]


class WatchTime:
    """The hours that Gemini has watched today. Its day starts at midnight in California too.

    Google doesn't say if it counts the minutes we ask for or the whole video. We count the minutes. If Google counts more, it
    refuses earlier than we expect, and then we stop as well (eyes.py).
    """

    def __init__(self, db, clock=lambda: datetime.now(timezone.utc)):
        self.db = db
        self.clock = clock

    def check(self, seconds):
        """Stop with a QuotaError if there isn't enough left for this."""
        if self.used_today() + seconds > WATCHING_A_DAY:
            raise QuotaError(f"Gemini may watch {WATCHING_A_DAY // 3600} hours of video a day for free, and today's are used up. "
                             f"There are new ones {NEW_DAY}.")

    def note(self, seconds):
        """Write down that Gemini has watched something. A video that it couldn't open doesn't count."""
        now = self.clock()
        with self.db:
            self.db.execute("insert into watch_log values (?, ?, ?)", (pacific_day(now), seconds, now.isoformat()))

    def used_today(self):
        return self.db.execute("select total(seconds) from watch_log where day = ?", (pacific_day(self.clock()),)).fetchone()[0]


def pacific_day(now):
    """The date in California at this moment, like "2026-12-22".

    California is 8 hours behind UTC in winter and 7 in summer. Summer time runs from the second
    Sunday of March to the first Sunday of November, changing at 2 am local time. Python on
    Windows has no table of time zones, so we work it out here.
    """
    summer_starts = _nth_sunday(now.year, month=3, n=2) + timedelta(hours=10)  # 2 am = 10:00 UTC
    summer_ends = _nth_sunday(now.year, month=11, n=1) + timedelta(hours=9)    # 2 am = 09:00 UTC
    hours_behind = 7 if summer_starts <= now < summer_ends else 8
    return (now - timedelta(hours=hours_behind)).date().isoformat()


def _nth_sunday(year, month, n):
    first = datetime(year, month, 1, tzinfo=timezone.utc)
    days_to_sunday = (6 - first.weekday()) % 7  # Monday is 0, Sunday is 6
    return first + timedelta(days=days_to_sunday + 7 * (n - 1))
